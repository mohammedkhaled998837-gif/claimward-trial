"""Site data register (SPD GCC 14.1).

Hand figures: SD-1816 PCC borehole logs received 2027-01-03,
examined 2027-01-06. SD-1816B PCC topo survey received
2027-01-05, unexamined: awaiting 15 days at as-of
2027-01-20 and named PCC-unexamined. SD-1816C contractor
available utility records received 2027-01-08, examined
2027-01-09. SD-1816D other named source received
2027-01-12, unexamined. Totals standing 4, pcc_listed 2,
contractor_available 1, other 1, examined 2, awaiting 2,
pcc_unexamined 1.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class SiteData1816Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    def create(self, **over):
        form = {
            "reference": ["SD-1816"],
            "source": ["pcc_listed"],
            "source_name": [""],
            "title": ["Borehole logs BH1-BH6"],
            "received_date": ["2027-01-03"],
            "description": ["Geotechnical borehole logs listed in the PCC"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/site-data", form)

    def act(self, entry_id, action, **form):
        return self.post(f"/site-data/{entry_id}/{action}", {k: [v] for k, v in form.items()})

    def build(self):
        for over in (
            {},
            {
                "reference": ["SD-1816B"],
                "title": ["Topographic survey"],
                "received_date": ["2027-01-05"],
                "description": ["PCC topographic survey of the site"],
            },
            {
                "reference": ["SD-1816C"],
                "source": ["contractor_available"],
                "title": ["Utility records"],
                "received_date": ["2027-01-08"],
                "description": ["Utility records available to the contractor"],
            },
            {
                "reference": ["SD-1816D"],
                "source": ["other"],
                "source_name": ["Municipality letter 44"],
                "title": ["Drainage outfall levels"],
                "received_date": ["2027-01-12"],
                "description": ["Outfall levels given in the municipality letter"],
            },
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())
        rows = self.store.list_site_data(self.cid)
        self.assertEqual(len(rows), 4)
        by_ref = {r["reference"]: r for r in rows}
        status, _, payload, _ = self.act(
            by_ref["SD-1816"]["id"], "examine", examined_date="2027-01-06", examined_by="Site engineer"
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.act(
            by_ref["SD-1816C"]["id"], "examine", examined_date="2027-01-09", examined_by="Surveyor"
        )
        self.assertEqual(status, 303, payload.decode())
        return by_ref

    def test_hand_totals_and_page(self):
        self.build()
        totals = self.store.site_data_totals(self.cid, "2027-01-20")
        self.assertEqual(
            totals,
            {
                "standing": 4,
                "pcc_listed": 2,
                "contractor_available": 1,
                "other": 1,
                "examined": 2,
                "awaiting_examination": 2,
                "pcc_unexamined": 1,
            },
        )
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/site-data?as_of=2027-01-20")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("SD-1816B", text)
        self.assertIn("awaiting examination, 15 days", text)
        self.assertIn("PCC-listed and not yet examined", text)
        self.assertIn("GCC 14.1", text)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/site-data")
        self.assertEqual(status, 200)
        self.assertNotIn("awaiting examination, 15 days", payload.decode())

    def test_refusals_store_nothing(self):
        by_ref = self.build()
        bad = (
            {"reference": ["SD-1816\u2060B"]},
            {"reference": ["SD-X1"], "source": [""]},
            {"reference": ["SD-X2"], "source": ["other"], "source_name": [""]},
            {"reference": ["SD-X3"], "source_name": ["Named anyway"]},
            {"reference": ["SD-X4"], "title": [""]},
            {"reference": ["SD-X5"], "received_date": [""]},
            {"reference": ["SD-X6"], "description": [""]},
        )
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(len(self.store.list_site_data(self.cid)), 4)
        # Examination before receipt, twice, and without examiner.
        status, _, _, _ = self.act(
            by_ref["SD-1816B"]["id"], "examine", examined_date="2027-01-04", examined_by="Engineer"
        )
        self.assertEqual(status, 400)
        status, _, _, _ = self.act(
            by_ref["SD-1816"]["id"], "examine", examined_date="2027-01-07", examined_by="Engineer"
        )
        self.assertEqual(status, 400)
        status, _, _, _ = self.act(by_ref["SD-1816B"]["id"], "examine", examined_date="2027-01-07", examined_by="")
        self.assertEqual(status, 400)
        row = self.store.get_site_data(by_ref["SD-1816B"]["id"])
        self.assertIsNone(row["examined_date"])

    def test_withdraw_correct_cancel_restore(self):
        by_ref = self.build()
        entry = by_ref["SD-1816"]["id"]
        status, _, payload, _ = self.act(entry, "withdraw-examination", reason="Examined the wrong revision")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.site_data_totals(self.cid)
        self.assertEqual(totals["examined"], 1)
        self.assertEqual(totals["pcc_unexamined"], 2)
        status, _, payload, _ = self.act(entry, "examine", examined_date="2027-01-10", examined_by="Site engineer")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.site_data_totals(self.cid)["pcc_unexamined"], 1)
        status, _, payload, _ = self.act(
            entry, "correct", title="Borehole logs BH1-BH8", description="Revised logs", reason="PCC addendum"
        )
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_site_data(entry)
        self.assertEqual(row["title"], "Borehole logs BH1-BH8")
        self.assertIn("was Borehole logs BH1-BH6", row["history"])
        status, _, payload, _ = self.act(by_ref["SD-1816D"]["id"], "cancel", reason="Superseded letter")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.site_data_totals(self.cid)["standing"], 3)
        status, _, payload, _ = self.act(by_ref["SD-1816D"]["id"], "restore", reason="Letter reinstated")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.site_data_totals(self.cid)["standing"], 4)


if __name__ == "__main__":
    unittest.main()

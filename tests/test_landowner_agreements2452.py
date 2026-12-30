"""Landowner agreements register (SPD Appendix B(d)(ii)).

Hand figures: LA-1 borrow agreement made and submitted,
LA-2 spoil made not submitted, LA-3 camp not_yet, LA-4
borrow not_yet, LA-5 camp made and submitted. Standing 5,
made 3, not_yet 2, submitted 2. Cancel LA-5: 4/2/2/1,
restore back. Correct LA-3 to made: made 4, not_yet 1,
history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class LandownerAgreements2452Test(unittest.TestCase):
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
            "reference": ["LA-1"],
            "area": ["North borrow pit"],
            "area_kind": ["borrow area"],
            "agreement_state": ["agreement_made"],
            "agreement_date": ["2027-02-03"],
            "submitted_date": ["2027-02-05"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/landowner-agreements", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(reference="LA-2", area="South spoil heap", area_kind="spoil area", submitted_date="")[0],
            303,
        )
        for ref, area, kind in (
            ("LA-3", "Main camp", "camp site"),
            ("LA-4", "East borrow pit", "borrow area"),
        ):
            self.assertEqual(
                self.create(
                    reference=ref,
                    area=area,
                    area_kind=kind,
                    agreement_state="not_yet",
                    agreement_date="",
                    submitted_date="",
                )[0],
                303,
            )
        self.assertEqual(self.create(reference="LA-5", area="West camp", area_kind="camp site")[0], 303)

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/landowner-agreements")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        totals = self.store.landowner_agreement_totals(self.cid)
        self.assertEqual(
            (totals["standing"], totals["agreement_made"], totals["not_yet"], totals["submitted"]),
            (5, 3, 2, 2),
        )
        body = self.page()
        self.assertIn("Appendix B", body)
        self.assertIn("landowner", body)
        rows = {r["reference"]: r for r in self.store.list_landowner_agreements(self.cid)}
        status, *_ = self.post(f"/landowner-agreements/{rows['LA-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        totals = self.store.landowner_agreement_totals(self.cid)
        self.assertEqual(
            (totals["standing"], totals["agreement_made"], totals["not_yet"], totals["submitted"]),
            (4, 2, 2, 1),
        )
        status, *_ = self.post(f"/landowner-agreements/{rows['LA-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/landowner-agreements/{rows['LA-3']['id']}/correct",
            {
                "agreement_state": ["agreement_made"],
                "agreement_date": ["2027-02-10"],
                "submitted_date": [""],
                "reason": ["agreement signed"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.landowner_agreement_totals(self.cid)
        self.assertEqual((totals["agreement_made"], totals["not_yet"]), (4, 1))
        row = self.store.get_landowner_agreement(rows["LA-3"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "LA-9", "area": ""},
            {"reference": "LA-9", "area_kind": ""},
            {"reference": "LA-9", "agreement_state": ""},
            {"reference": "LA-9", "agreement_state": "assumed"},
            {"reference": "LA-9", "agreement_date": ""},
            {"reference": "LA-9", "agreement_date": "03/02/2027"},
            {"reference": "LA-9", "submitted_date": "2027-02-01"},
            {"reference": "LA-9", "submitted_date": "05/02/2027"},
            {"reference": "LA-9", "agreement_state": "not_yet"},
            {"reference": " la-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.landowner_agreement_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST", f"/contracts/{self.cid}/landowner-agreements", {"reference": ["LA-1"]}, None
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

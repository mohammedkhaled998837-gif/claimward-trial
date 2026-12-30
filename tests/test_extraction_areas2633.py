"""Extraction areas register (Appendix B(m)(iii)).

Hand figures: EA-1..EA-5, highlights EA-1,2,4,5 (4),
none_reported EA-3 (1), standing 5. Cancel EA-5: 4/3/1,
restore back. Correct EA-3 to highlights: 5/5/0, history
keeps none_reported.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class ExtractionAreas2633Test(unittest.TestCase):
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
            "reference": ["EA-1"],
            "reporting_period": ["2027-02"],
            "area_type": ["quarry"],
            "area_name": ["North Quarry"],
            "major_activities": ["bench 4 extraction, 12,000 t crushed"],
            "protection_state": ["highlights"],
            "protection_highlights": ["boundary pegs checked, topsoil stockpiled, haul-road traffic marshalled"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/extraction-areas", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(reference="EA-2", area_type="borrow_area", area_name="Borrow Pit B")[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="EA-3",
                area_type="spoil_area",
                area_name="Spoil Area 2",
                major_activities="spoil tipping on terrace 1",
                protection_state="none_reported",
                protection_highlights="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(reference="EA-4", area_type="asphalt_plant", area_name="Asphalt Plant 1")[0],
            303,
        )
        self.assertEqual(
            self.create(reference="EA-5", area_type="batch_plant", area_name="Batch Plant 1")[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/extraction-areas")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.extraction_areas_totals(self.cid)
        return (t["standing"], t["highlights"], t["none_reported"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 4, 1))
        body = self.page()
        self.assertIn("Appendix B(m)(iii)", body)
        self.assertIn("quarr", body.lower())
        rows = {r["reference"]: r for r in self.store.list_extraction_areas(self.cid)}
        status, *_ = self.post(f"/extraction-areas/{rows['EA-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 3, 1))
        status, *_ = self.post(f"/extraction-areas/{rows['EA-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/extraction-areas/{rows['EA-3']['id']}/correct",
            {
                "area_type": ["spoil_area"],
                "area_name": ["Spoil Area 2"],
                "major_activities": ["spoil tipping on terrace 1"],
                "protection_state": ["highlights"],
                "protection_highlights": ["decommissioning plan drafted, boundary marked"],
                "reason": ["protection work reported late"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 5, 0))
        row = self.store.get_extraction_area(rows["EA-3"]["id"])
        self.assertIn("none_reported", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "EA-9", "reporting_period": ""},
            {"reference": "EA-9", "area_type": ""},
            {"reference": "EA-9", "area_type": "mine"},
            {"reference": "EA-9", "area_name": ""},
            {"reference": "EA-9", "major_activities": ""},
            {"reference": "EA-9", "protection_state": ""},
            {"reference": "EA-9", "protection_state": "assumed"},
            {"reference": "EA-9", "protection_highlights": ""},
            {"reference": "EA-9", "protection_state": "none_reported"},
            {"reference": " ea-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.extraction_areas_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/extraction-areas",
            {"reference": ["EA-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

"""Accommodation inspection register (Appendix B(f)(ii)).

Hand figures: AI-1 inspected compliant, AI-2 inspected
issues_found, AI-3 not_yet, AI-4 inspected compliant,
AI-5 inspected issues_found. Standing 5, inspected 4,
not_yet 1, compliant 2, issues 2. Cancel AI-5:
4/3/1/2/1, restore back. Correct AI-3 to inspected
compliant: inspected 5, not_yet 0, compliant 3,
history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class AccommodationInspection2497Test(unittest.TestCase):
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
            "reference": ["AI-1"],
            "accommodation": ["North camp"],
            "reporting_period": ["2027-02"],
            "inspection_state": ["inspected"],
            "last_inspection_date": ["2027-02-10"],
            "highlights": ["sanitation and space compliant"],
            "compliance_state": ["compliant"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/accommodation-inspection", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="AI-2",
                accommodation="East camp",
                last_inspection_date="2027-02-12",
                highlights="two showers out of order",
                compliance_state="issues_found",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="AI-3",
                accommodation="South camp",
                inspection_state="not_yet",
                last_inspection_date="",
                highlights="",
                compliance_state="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(reference="AI-4", accommodation="West camp", last_inspection_date="2027-02-15")[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="AI-5",
                accommodation="Hill camp",
                last_inspection_date="2027-02-18",
                highlights="overcrowded rooms",
                compliance_state="issues_found",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/accommodation-inspection")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.accommodation_inspection_totals(self.cid)
        return (t["standing"], t["inspected"], t["not_yet"], t["compliant"], t["issues_found"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 4, 1, 2, 2))
        body = self.page()
        self.assertIn("Appendix B(f)(ii)", body)
        self.assertIn("accommodation", body.lower())
        rows = {r["reference"]: r for r in self.store.list_accommodation_inspection(self.cid)}
        status, *_ = self.post(
            f"/accommodation-inspection/{rows['AI-5']['id']}/cancel", {"reason": ["duplicate entry"]}
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 3, 1, 2, 1))
        status, *_ = self.post(f"/accommodation-inspection/{rows['AI-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/accommodation-inspection/{rows['AI-3']['id']}/correct",
            {
                "inspection_state": ["inspected"],
                "last_inspection_date": ["2027-02-20"],
                "highlights": ["inspected, sanitation compliant"],
                "compliance_state": ["compliant"],
                "reason": ["inspection done"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 5, 0, 3, 2))
        row = self.store.get_accommodation_inspection(rows["AI-3"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "AI-9", "accommodation": ""},
            {"reference": "AI-9", "reporting_period": ""},
            {"reference": "AI-9", "inspection_state": ""},
            {"reference": "AI-9", "inspection_state": "assumed"},
            {"reference": "AI-9", "last_inspection_date": ""},
            {"reference": "AI-9", "last_inspection_date": "2027-02-30"},
            {"reference": "AI-9", "highlights": ""},
            {"reference": "AI-9", "compliance_state": ""},
            {"reference": "AI-9", "compliance_state": "fine"},
            {
                "reference": "AI-9",
                "inspection_state": "not_yet",
                "last_inspection_date": "2027-02-10",
                "highlights": "",
                "compliance_state": "",
            },
            {
                "reference": "AI-9",
                "inspection_state": "not_yet",
                "last_inspection_date": "",
                "highlights": "looked fine",
                "compliance_state": "",
            },
            {"reference": " ai-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.accommodation_inspection_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/accommodation-inspection",
            {"reference": ["AI-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

"""Facilities for staff and labor register (SPD GCC 9.4.6).

Hand figures: F-1 accommodation for Contractor's Personnel,
provided, capacity 40; F-2 welfare awaiting, capacity 60;
F-3 needs service (physical, Specification) provided, 25;
F-4 accommodation for Employer's Personnel (Specification)
provided, 10; F-5 welfare (Specification) awaiting, 30,
cancelled then restored. Standing 5, provided 3, awaiting 2,
contractor 4, employer 1, accommodation 2, welfare 2, needs
service 1, provided capacity 40+25+10 = 75. Correcting F-2 to
provided: provided 4, awaiting 1, provided capacity 135.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class StaffFacilities2171Test(unittest.TestCase):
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
            "reference": ["F-1"],
            "facility_kind": ["accommodation"],
            "beneficiary": ["contractor_personnel"],
            "description": ["Workers accommodation block A"],
            "place": ["Site camp"],
            "capacity": ["40"],
            "basis": ["contractor_duty"],
            "spec_reference": [""],
            "needs_type": [""],
            "provided_date": ["2028-04-10"],
            "last_checked_date": ["2028-04-15"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/staff-facilities", form)

    def totals(self):
        return self.store.staff_facilities_totals(self.cid)

    def test_hand_figures(self):
        for over in (
            {},
            {
                "reference": "F-2",
                "facility_kind": "welfare",
                "description": "Canteen and rest shelter",
                "capacity": "60",
                "provided_date": "",
                "last_checked_date": "",
            },
            {
                "reference": "F-3",
                "facility_kind": "needs_service",
                "description": "Step-free access and washing facilities",
                "capacity": "25",
                "basis": "specification",
                "spec_reference": "Specification section W-2",
                "needs_type": "physical",
            },
            {
                "reference": "F-4",
                "beneficiary": "employer_personnel",
                "description": "Employer staff accommodation",
                "capacity": "10",
                "basis": "specification",
                "spec_reference": "Specification section W-3",
            },
            {
                "reference": "F-5",
                "facility_kind": "welfare",
                "description": "Prayer and quiet room",
                "capacity": "30",
                "basis": "specification",
                "spec_reference": "Specification section W-4",
                "provided_date": "",
                "last_checked_date": "",
            },
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())
        rows = self.store.list_staff_facilities(self.cid)
        f5 = [r for r in rows if r["reference"] == "F-5"][0]
        status, _, payload, _ = self.post(f"/staff-facilities/{f5['id']}/cancel", {"reason": ["entered twice"]})
        self.assertEqual(status, 303, payload.decode())
        t = self.totals()
        self.assertEqual((t["standing"], t["welfare"], t["awaiting"]), (4, 1, 1))
        status, _, payload, _ = self.post(f"/staff-facilities/{f5['id']}/restore", {"reason": ["not a duplicate"]})
        self.assertEqual(status, 303, payload.decode())
        t = self.totals()
        self.assertEqual(
            (
                t["standing"],
                t["provided"],
                t["awaiting"],
                t["contractor_personnel"],
                t["employer_personnel"],
                t["accommodation"],
                t["welfare"],
                t["needs_service"],
                t["provided_capacity"],
            ),
            (5, 3, 2, 4, 1, 2, 2, 1, 75),
        )
        f2 = [r for r in rows if r["reference"] == "F-2"][0]
        status, _, payload, _ = self.post(
            f"/staff-facilities/{f2['id']}/correct",
            {
                "provided_date": ["2028-04-20"],
                "last_checked_date": ["2028-04-20"],
                "reason": ["canteen opened"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        t = self.totals()
        self.assertEqual((t["provided"], t["awaiting"], t["provided_capacity"]), (4, 1, 135))
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/staff-facilities")
        self.assertEqual(status, 200)
        page = payload.decode()
        self.assertIn("GCC 9.4.6", page)
        self.assertIn("awaiting", page)

    def test_refusals_store_nothing(self):
        status, _, payload, _ = self.create()
        self.assertEqual(status, 303, payload.decode())
        bad = (
            {"reference": "F-9", "facility_kind": ""},
            {"reference": "F-9", "beneficiary": "employer_personnel"},
            {"reference": "F-9", "facility_kind": "needs_service", "needs_type": "physical"},
            {
                "reference": "F-9",
                "facility_kind": "needs_service",
                "basis": "specification",
                "spec_reference": "W-2",
                "needs_type": "",
            },
            {"reference": "F-9", "needs_type": "social"},
            {"reference": "F-9", "spec_reference": "W-2"},
            {"reference": "F-9", "basis": "specification", "spec_reference": ""},
            {"reference": "F-9", "capacity": "0"},
            {"reference": "F-9", "provided_date": "", "last_checked_date": "2028-04-15"},
            {"reference": "F-9", "last_checked_date": "2028-04-09"},
            {"reference": " f-1 "},
            {"reference": "F-9", "description": ""},
        )
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.totals()["standing"], 1)


if __name__ == "__main__":
    unittest.main()

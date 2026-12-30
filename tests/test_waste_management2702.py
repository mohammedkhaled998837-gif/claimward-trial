"""Waste management register (Appendix B(m)(vi)).

Hand figures: WM-1..WM-5, route taken_offsite WM-1,2 (2),
reused_on_site WM-3 (1), recycled_on_site WM-4 (1),
disposed_on_site WM-5 (1), standing 5. Cancel WM-5:
4/2/1/1/0, restore back. Correct WM-5 to recycled_on_site:
5/2/1/2/0, history keeps disposed_on_site.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class WasteManagement2702Test(unittest.TestCase):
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
            "reference": ["WM-1"],
            "reporting_period": ["2027-02"],
            "waste_type": ["excavated spoil"],
            "quantity_generated_managed": ["120 t generated and managed"],
            "route": ["taken_offsite"],
            "amount_taken_offsite": ["120 t"],
            "taken_offsite_by": ["named haulier"],
            "onsite_handling": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/waste-management", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.create(reference="WM-2", waste_type="scrap steel")[0], 303)
        self.assertEqual(
            self.create(
                reference="WM-3",
                waste_type="topsoil",
                route="reused_on_site",
                amount_taken_offsite="",
                taken_offsite_by="",
                onsite_handling="stockpiled and respread on verges",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="WM-4",
                waste_type="concrete rubble",
                route="recycled_on_site",
                amount_taken_offsite="",
                taken_offsite_by="",
                onsite_handling="crushed for temporary haul road",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="WM-5",
                waste_type="inert fill",
                route="disposed_on_site",
                amount_taken_offsite="",
                taken_offsite_by="",
                onsite_handling="placed in approved on-site disposal area",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/waste-management")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.waste_management_totals(self.cid)
        return (
            t["standing"],
            t["taken_offsite"],
            t["reused_on_site"],
            t["recycled_on_site"],
            t["disposed_on_site"],
        )

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 2, 1, 1, 1))
        body = self.page()
        self.assertIn("Appendix B(m)(vi)", body)
        self.assertIn("waste", body.lower())
        rows = {r["reference"]: r for r in self.store.list_waste_management(self.cid)}
        status, *_ = self.post(f"/waste-management/{rows['WM-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 2, 1, 1, 0))
        status, *_ = self.post(f"/waste-management/{rows['WM-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/waste-management/{rows['WM-5']['id']}/correct",
            {
                "waste_type": ["inert fill"],
                "quantity_generated_managed": ["80 m3 generated and managed"],
                "route": ["recycled_on_site"],
                "amount_taken_offsite": [""],
                "taken_offsite_by": [""],
                "onsite_handling": ["screened and reused as backfill"],
                "reason": ["material was recycled, not disposed"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 2, 1, 2, 0))
        row = self.store.get_waste_management(rows["WM-5"]["id"])
        self.assertIn("disposed_on_site", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "WM-9", "reporting_period": ""},
            {"reference": "WM-9", "waste_type": ""},
            {"reference": "WM-9", "quantity_generated_managed": ""},
            {"reference": "WM-9", "route": ""},
            {"reference": "WM-9", "route": "assumed"},
            {"reference": "WM-9", "amount_taken_offsite": ""},
            {"reference": "WM-9", "taken_offsite_by": ""},
            {"reference": "WM-9", "onsite_handling": "buried behind batching plant"},
            {
                "reference": "WM-9",
                "route": "reused_on_site",
                "onsite_handling": "",
                "amount_taken_offsite": "",
                "taken_offsite_by": "",
            },
            {
                "reference": "WM-9",
                "route": "recycled_on_site",
                "onsite_handling": "crushed on site",
            },
            {"reference": " wm-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.waste_management_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/waste-management",
            {"reference": ["WM-1"]},
            None,
        )
        self.assertEqual(status, 403)

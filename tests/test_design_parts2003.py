"""Contractor design parts register (SPD GCC 15.1-15.2).

Hand figures: DP-1 structural frame, contract specifies contractor
design (15.2), climate stated (Spec 3.2) + universal access stated
(Spec 3.3), hazards not stated -> 2 considerations. DP-2 entrance
ramp 15.2, access only -> 1. DP-3 pipework construct-only (15.1)
-> 0. Totals: standing 3, design parts 2, construct-only 1,
climate 1, access 2, hazards 0, with considerations 2.
Cancel DP-2: standing 2, access 1; restore: back to 3/2.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class DesignParts2003Test(unittest.TestCase):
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
            "reference": ["DP-1"],
            "part": ["structural frame"],
            "specification_reference": ["Spec section 03"],
            "drawings_reference": ["DWG S-101"],
            "design_basis": ["contractor_design"],
            "climate_stated": ["yes"],
            "climate_clause": ["Spec 3.2"],
            "access_stated": ["yes"],
            "access_clause": ["Spec 3.3"],
            "hazards_stated": ["no"],
            "hazards_clause": [""],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/design-parts", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/design-parts/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def build(self):
        for over in (
            {},
            {
                "reference": ["DP-2"],
                "part": ["entrance ramp"],
                "specification_reference": ["Spec section 04"],
                "drawings_reference": ["DWG A-201"],
                "climate_stated": ["no"],
                "climate_clause": [""],
                "access_clause": ["Spec 4.1"],
            },
            {
                "reference": ["DP-3"],
                "part": ["pipework"],
                "specification_reference": ["Spec section 05"],
                "drawings_reference": ["DWG M-301"],
                "design_basis": ["construct_only"],
                "climate_stated": [""],
                "climate_clause": [""],
                "access_stated": [""],
                "access_clause": [""],
                "hazards_stated": [""],
            },
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())

    def test_hand_figures(self):
        self.build()
        totals = self.store.design_part_totals(self.cid)
        self.assertEqual(
            totals,
            {
                "standing": 3,
                "design_parts": 2,
                "construct_only": 1,
                "climate": 1,
                "access": 2,
                "hazards": 0,
                "with_considerations": 2,
            },
        )
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/design-parts")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("GCC 15.2", text)
        self.assertIn("universal access", text)
        rows = self.store.list_design_parts(self.cid)
        dp2 = next(r for r in rows if r["reference"] == "DP-2")
        status, _, payload, _ = self.act(dp2["id"], "cancel", reason="ramp redesigned")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.design_part_totals(self.cid)
        self.assertEqual((totals["standing"], totals["access"]), (2, 1))
        status, _, payload, _ = self.act(dp2["id"], "restore", reason="ramp back in scope")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.design_part_totals(self.cid)
        self.assertEqual((totals["standing"], totals["access"]), (3, 2))

    def test_refusals_store_nothing(self):
        self.build()
        cases = (
            {"reference": ["dp-1\u2060"]},  # invisible duplicate
            {"reference": ["DP-9"], "part": [""]},
            {"reference": ["DP-9"], "design_basis": [""]},
            {"reference": ["DP-9"], "climate_stated": [""]},
            {"reference": ["DP-9"], "climate_clause": [""]},  # yes, no clause
            {"reference": ["DP-9"], "hazards_clause": ["Spec 9.9"]},  # clause for no
            {
                "reference": ["DP-9"],
                "design_basis": ["construct_only"],
            },  # considerations on 15.1
        )
        for over in cases:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
            self.assertEqual(self.store.design_part_totals(self.cid)["standing"], 3)


if __name__ == "__main__":
    unittest.main()

"""Cyber security measures register (SPD GCC 66.1).

Hand figures: CS-1 contractor technical access_controls
implemented vs unauthorized_access; CS-2 subcontractor
organizational oversight established vs breach; CS-3 supplier
technical encryption maintained vs loss; CS-4 manufacturer
organizational business_continuity_disaster_recovery complied_with
vs disablement. Totals: standing 4, each party kind 1, technical 2,
organizational 2, listed control areas covered 4 of 7.
Cancel CS-2: standing 3, subcontractor 0, areas 3; restore 4/1/4.
Correct CS-1 stage to maintained: history keeps implemented.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class CyberSecurity2074Test(unittest.TestCase):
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
            "reference": ["CS-1"],
            "party_kind": ["contractor"],
            "party_name": ["main contractor IT"],
            "system_or_data": ["claim database"],
            "measure_kind": ["technical"],
            "control_area": ["access_controls"],
            "other_area_name": [""],
            "stage": ["implemented"],
            "stage_date": ["2027-01-10"],
            "threat": ["unauthorized_access"],
            "pcc_reference": ["PCC 66.1"],
            "description": ["role-based access with named accounts"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/cyber-security", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/cyber-security/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def build(self):
        for over in (
            {},
            {
                "reference": ["CS-2"],
                "party_kind": ["subcontractor"],
                "party_name": ["steel subcontractor"],
                "system_or_data": ["shop drawings exchange"],
                "measure_kind": ["organizational"],
                "control_area": ["oversight"],
                "stage": ["established"],
                "stage_date": ["2027-01-12"],
                "threat": ["breach"],
                "description": ["monthly access review by named owner"],
            },
            {
                "reference": ["CS-3"],
                "party_kind": ["supplier"],
                "party_name": ["cement supplier"],
                "system_or_data": ["delivery notes archive"],
                "measure_kind": ["technical"],
                "control_area": ["encryption"],
                "stage": ["maintained"],
                "stage_date": ["2027-01-15"],
                "threat": ["loss"],
                "description": ["encrypted backups, keys held separately"],
            },
            {
                "reference": ["CS-4"],
                "party_kind": ["manufacturer"],
                "party_name": ["precast manufacturer"],
                "system_or_data": ["production scheduling system"],
                "measure_kind": ["organizational"],
                "control_area": ["business_continuity_disaster_recovery"],
                "stage": ["complied_with"],
                "stage_date": ["2027-01-20"],
                "threat": ["disablement"],
                "description": ["recovery plan tested with named fallback"],
            },
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())

    def test_hand_figures(self):
        self.build()
        self.assertEqual(
            self.store.cyber_security_totals(self.cid),
            {
                "standing": 4,
                "contractor": 1,
                "subcontractor": 1,
                "supplier": 1,
                "manufacturer": 1,
                "technical": 2,
                "organizational": 2,
                "areas_covered": 4,
                "areas_listed": 7,
            },
        )
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/cyber-security")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("GCC 66.1", text)
        self.assertIn("access controls", text)
        rows = self.store.list_cyber_security(self.cid)
        cs1 = next(r for r in rows if r["reference"] == "CS-1")
        cs2 = next(r for r in rows if r["reference"] == "CS-2")
        status, _, payload, _ = self.act(
            cs1["id"],
            "correct",
            stage="maintained",
            stage_date="2027-02-01",
            description="role-based access, quarterly review added",
            reason="review cycle added",
        )
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_cyber_security(cs1["id"])
        self.assertEqual(row["stage"], "maintained")
        self.assertIn("implemented", row["history"])
        status, _, payload, _ = self.act(cs2["id"], "cancel", reason="subcontract ended")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.cyber_security_totals(self.cid)
        self.assertEqual(
            (totals["standing"], totals["subcontractor"], totals["areas_covered"]),
            (3, 0, 3),
        )
        status, _, payload, _ = self.act(cs2["id"], "restore", reason="subcontract renewed")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.cyber_security_totals(self.cid)
        self.assertEqual(
            (totals["standing"], totals["subcontractor"], totals["areas_covered"]),
            (4, 1, 4),
        )

    def test_refusals_store_nothing(self):
        self.build()
        cases = (
            {"reference": ["cs-1\u2060"]},  # invisible duplicate
            {"reference": ["CS-9"], "party_name": [""]},
            {"reference": ["CS-9"], "system_or_data": [""]},
            {"reference": ["CS-9"], "party_kind": [""]},
            {"reference": ["CS-9"], "party_kind": ["consultant"]},
            {"reference": ["CS-9"], "measure_kind": [""]},
            {"reference": ["CS-9"], "control_area": [""]},
            {"reference": ["CS-9"], "control_area": ["other"], "other_area_name": [""]},
            {"reference": ["CS-9"], "other_area_name": ["named anyway"]},
            {"reference": ["CS-9"], "stage": [""]},
            {"reference": ["CS-9"], "stage_date": ["10/01/2027"]},
            {"reference": ["CS-9"], "threat": [""]},
            {"reference": ["CS-9"], "pcc_reference": [""]},
        )
        for over in cases:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
            self.assertEqual(self.store.cyber_security_totals(self.cid)["standing"], 4)


if __name__ == "__main__":
    unittest.main()

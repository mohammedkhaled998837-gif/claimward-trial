"""Water/swamp protection register (SPD Appendix B(m)(viii)).

Hand figures: WS-1..WS-5, undertaken WS-1,2,4,5 (4),
none_undertaken WS-3 (1). Standing 5, undertaken 4, none 1.
Cancel WS-5: standing 4, undertaken 3, none 1; restore back.
Correct WS-3 to undertaken: undertaken 5, none 0, history
keeps none_undertaken.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class WaterSwampProtection2661Test(unittest.TestCase):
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
            "reference": ["WS-1"],
            "reporting_period": ["2027-02"],
            "area": ["north swamp edge"],
            "required_mitigation": ["silt fence along swamp boundary"],
            "undertaken_state": ["undertaken"],
            "undertaken_details": ["installed 240 m silt fence, inspected 2027-02-10"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/water-swamp-protection", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="WS-2",
                area="stream crossing km 3+400",
                required_mitigation="temporary diversion channel",
                undertaken_details="diversion dug and lined, flow maintained",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="WS-3",
                area="south wetland buffer",
                required_mitigation="buffer zone fencing",
                undertaken_state="none_undertaken",
                undertaken_details="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="WS-4",
                area="batch plant drainage",
                required_mitigation="settlement pond before discharge",
                undertaken_details="pond excavated, discharge through pond only",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="WS-5",
                area="borrow pit dewatering",
                required_mitigation="filter bags on pump discharge",
                undertaken_details="filter bags fitted and replaced weekly",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/water-swamp-protection")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.water_swamp_protection_totals(self.cid)
        return (t["standing"], t["undertaken"], t["none_undertaken"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 4, 1))
        body = self.page()
        self.assertIn("Appendix B(m)(viii)", body)
        self.assertIn(
            "no water/swamp protection mitigation undertaken against Appendix B(m)(viii)",
            body,
        )
        rows = {r["reference"]: r for r in self.store.list_water_swamp_protection(self.cid)}
        status, *_ = self.post(
            f"/water-swamp-protection/{rows['WS-5']['id']}/cancel",
            {"reason": ["duplicate entry"]},
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 3, 1))
        status, *_ = self.post(
            f"/water-swamp-protection/{rows['WS-5']['id']}/restore",
            {"reason": ["entry stands"]},
        )
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/water-swamp-protection/{rows['WS-3']['id']}/correct",
            {
                "area": ["south wetland buffer"],
                "required_mitigation": ["buffer zone fencing"],
                "undertaken_state": ["undertaken"],
                "undertaken_details": ["fencing erected 2027-02-20 along buffer edge"],
                "reason": ["fencing completed late in period"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 5, 0))
        row = self.store.get_water_swamp_protection(rows["WS-3"]["id"])
        self.assertIn("none_undertaken", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "WS-9", "reporting_period": ""},
            {"reference": "WS-9", "area": ""},
            {"reference": "WS-9", "required_mitigation": ""},
            {"reference": "WS-9", "undertaken_state": ""},
            {"reference": "WS-9", "undertaken_state": "assumed"},
            {"reference": "WS-9", "undertaken_details": ""},
            {"reference": "WS-9", "undertaken_state": "none_undertaken"},
            {"reference": " ws-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.water_swamp_protection_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/water-swamp-protection",
            {"reference": ["WS-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

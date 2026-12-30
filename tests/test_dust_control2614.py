"""Dust control register (SPD Appendix B(m)(i)).

Hand figures: DC-1..DC-5 bowsers 2+3+1+2+2=10,
waterings/day 3+4+2+3+3=15, complaints 1+0+2+0+1=4,
warnings 1+0+1+0+0=2, standing 5. Cancel DC-5:
standing 4, bowsers 8, waterings 12, complaints 3,
warnings 2; restore back. Correct DC-3 complaints 2->3:
complaints 5, history keeps the old count.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class DustControl2614Test(unittest.TestCase):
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
            "reference": ["DC-1"],
            "reporting_period": ["2027-02"],
            "environmentalist": ["Mona Adel"],
            "working_bowsers": ["2"],
            "waterings_per_day": ["3"],
            "complaints": ["1"],
            "warnings_given": ["1"],
            "actions_state": ["taken"],
            "actions_taken": ["extra watering at the gate"],
            "quarry_highlights": ["covers and sprays working"],
            "covers_percent": ["90"],
            "uncovered_state": ["taken"],
            "uncovered_actions": ["two lorries sent back for covers"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/dust-control", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="DC-2",
                working_bowsers="3",
                waterings_per_day="4",
                complaints="0",
                warnings_given="0",
                actions_state="none_needed",
                actions_taken="",
                quarry_highlights="sprays operational, covers in use",
                covers_percent="100",
                uncovered_state="none_needed",
                uncovered_actions="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="DC-3",
                working_bowsers="1",
                waterings_per_day="2",
                complaints="2",
                warnings_given="1",
                actions_taken="bowser repaired and route doubled",
                covers_percent="75",
                uncovered_actions="uncovered lorries held at gate",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="DC-4",
                waterings_per_day="3",
                complaints="0",
                warnings_given="0",
                actions_state="none_needed",
                actions_taken="",
                covers_percent="80",
                uncovered_state="not_yet",
                uncovered_actions="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="DC-5",
                complaints="1",
                warnings_given="0",
                covers_percent="95",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/dust-control")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.dust_control_totals(self.cid)
        return (t["standing"], t["working_bowsers"], t["waterings_per_day"], t["complaints"], t["warnings_given"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 10, 15, 4, 2))
        body = self.page()
        self.assertIn("Appendix B(m)(i)", body)
        self.assertIn("90% of rock/spoil lorries with covers", body)
        self.assertIn("uncovered vehicle actions not yet recorded", body)
        rows = {r["reference"]: r for r in self.store.list_dust_control(self.cid)}
        status, *_ = self.post(f"/dust-control/{rows['DC-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 8, 12, 3, 2))
        status, *_ = self.post(f"/dust-control/{rows['DC-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/dust-control/{rows['DC-3']['id']}/correct",
            {
                "environmentalist": ["Mona Adel"],
                "working_bowsers": ["1"],
                "waterings_per_day": ["2"],
                "complaints": ["3"],
                "warnings_given": ["1"],
                "actions_state": ["taken"],
                "actions_taken": ["bowser repaired and route doubled"],
                "quarry_highlights": ["covers and sprays working"],
                "covers_percent": ["75"],
                "uncovered_state": ["taken"],
                "uncovered_actions": ["uncovered lorries held at gate"],
                "reason": ["third complaint logged late"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 10, 15, 5, 2))
        row = self.store.get_dust_control(rows["DC-3"]["id"])
        self.assertIn("complaints 2->3", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "DC-9", "reporting_period": ""},
            {"reference": "DC-9", "environmentalist": ""},
            {"reference": "DC-9", "working_bowsers": ""},
            {"reference": "DC-9", "working_bowsers": "-1"},
            {"reference": "DC-9", "waterings_per_day": "2.5"},
            {"reference": "DC-9", "complaints": "many"},
            {"reference": "DC-9", "warnings_given": ""},
            {"reference": "DC-9", "actions_state": ""},
            {"reference": "DC-9", "actions_state": "assumed"},
            {"reference": "DC-9", "actions_taken": ""},
            {"reference": "DC-9", "actions_state": "none_needed", "actions_taken": ""},
            {
                "reference": "DC-9",
                "complaints": "0",
                "warnings_given": "0",
                "actions_state": "not_yet",
                "actions_taken": "",
            },
            {"reference": "DC-9", "actions_state": "not_yet"},
            {"reference": "DC-9", "quarry_highlights": ""},
            {"reference": "DC-9", "covers_percent": ""},
            {"reference": "DC-9", "covers_percent": "101"},
            {"reference": "DC-9", "covers_percent": "90.5"},
            {"reference": "DC-9", "uncovered_state": ""},
            {"reference": "DC-9", "uncovered_actions": ""},
            {"reference": "DC-9", "uncovered_state": "none_needed", "uncovered_actions": ""},
            {"reference": "DC-9", "covers_percent": "100"},
            {"reference": "DC-9", "uncovered_state": "not_yet"},
            {"reference": " dc-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.dust_control_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/dust-control",
            {"reference": ["DC-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

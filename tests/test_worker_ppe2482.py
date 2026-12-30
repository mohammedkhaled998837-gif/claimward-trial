"""Worker PPE and violations metric register (SPD Appendix B(e)(ii)).

Hand figures: WS-1 120 workers 19200h full80 partial15
observed warnings6 repeat2 taken; WS-2 90/13500 75.5/20
observed 4/1 taken; WS-3 60/8400 90/10 none 0/0 none;
WS-4 45/6300 70/25 observed 3/3 not_yet; WS-5 30/4200
85/10 observed 2/0 taken. Standing 5, workers 345, hours
51600, observed 4, none 1, warnings 15, repeat 6, taken 3,
not_yet 1, follow-none 1. Neither-PPE WS-1 = 5, WS-2 = 4.5.
Cancel WS-5: 4/315/47400 warnings 13, restore back.
Correct WS-4 warnings 3->5 follow-up taken: warnings 17,
taken 4, not_yet 0, history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class WorkerPpe2482Test(unittest.TestCase):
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
            "number_workers": ["120"],
            "work_hours": ["19200"],
            "ppe_full_percent": ["80"],
            "ppe_partial_percent": ["15"],
            "violations_state": ["observed"],
            "violations_by_type": ["PPE: 4 no helmet; other: 2 no harness"],
            "warnings_given": ["6"],
            "repeat_warnings": ["2"],
            "follow_up_state": ["taken"],
            "follow_up_actions": ["toolbox talk and helmet issue"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/worker-ppe", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="WS-2",
                number_workers="90",
                work_hours="13500",
                ppe_full_percent="75.5",
                ppe_partial_percent="20",
                violations_by_type="PPE: 3 no gloves; other: 1 smoking",
                warnings_given="4",
                repeat_warnings="1",
                follow_up_actions="gloves issued at gate",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="WS-3",
                number_workers="60",
                work_hours="8400",
                ppe_full_percent="90",
                ppe_partial_percent="10",
                violations_state="none",
                violations_by_type="",
                warnings_given="0",
                repeat_warnings="0",
                follow_up_state="none",
                follow_up_actions="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="WS-4",
                number_workers="45",
                work_hours="6300",
                ppe_full_percent="70",
                ppe_partial_percent="25",
                violations_by_type="PPE: 3 no vest",
                warnings_given="3",
                repeat_warnings="3",
                follow_up_state="not_yet",
                follow_up_actions="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="WS-5",
                number_workers="30",
                work_hours="4200",
                ppe_full_percent="85",
                ppe_partial_percent="10",
                violations_by_type="other: 2 ladder misuse",
                warnings_given="2",
                repeat_warnings="0",
                follow_up_actions="ladder training repeated",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/worker-ppe")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.worker_ppe_totals(self.cid)
        return (
            t["standing"],
            t["workers"],
            t["work_hours"],
            t["observed"],
            t["none"],
            t["warnings"],
            t["repeat_warnings"],
            t["taken"],
            t["not_yet"],
            t["follow_none"],
        )

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 345, 51600, 4, 1, 15, 6, 3, 1, 1))
        body = self.page()
        self.assertIn("Appendix B(e)(ii)", body)
        self.assertIn("percentage of workers with full", body)
        self.assertIn("neither full nor partial PPE 5%", body)
        self.assertIn("neither full nor partial PPE 4.5%", body)
        rows = {r["reference"]: r for r in self.store.list_worker_ppe(self.cid)}
        status, *_ = self.post(f"/worker-ppe/{rows['WS-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals()[:3], (4, 315, 47400))
        self.assertEqual(self.totals()[5], 13)
        status, *_ = self.post(f"/worker-ppe/{rows['WS-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/worker-ppe/{rows['WS-4']['id']}/correct",
            {
                "number_workers": ["45"],
                "work_hours": ["6300"],
                "ppe_full_percent": ["70"],
                "ppe_partial_percent": ["25"],
                "violations_state": ["observed"],
                "violations_by_type": ["PPE: 3 no vest; other: 2 no boots"],
                "warnings_given": ["5"],
                "repeat_warnings": ["3"],
                "follow_up_state": ["taken"],
                "follow_up_actions": ["vests and boots issued"],
                "reason": ["two more warnings found in log"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 345, 51600, 4, 1, 17, 6, 4, 0, 1))
        row = self.store.get_worker_ppe(rows["WS-4"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "WS-9", "reporting_period": ""},
            {"reference": "WS-9", "number_workers": ""},
            {"reference": "WS-9", "number_workers": "0"},
            {"reference": "WS-9", "number_workers": "-3"},
            {"reference": "WS-9", "number_workers": "4.5"},
            {"reference": "WS-9", "work_hours": ""},
            {"reference": "WS-9", "work_hours": "-1"},
            {"reference": "WS-9", "ppe_full_percent": ""},
            {"reference": "WS-9", "ppe_full_percent": "-1"},
            {"reference": "WS-9", "ppe_full_percent": "101"},
            {"reference": "WS-9", "ppe_full_percent": "abc"},
            {"reference": "WS-9", "ppe_full_percent": "90", "ppe_partial_percent": "15"},
            {"reference": "WS-9", "violations_state": ""},
            {"reference": "WS-9", "violations_state": "assumed"},
            {"reference": "WS-9", "violations_by_type": ""},
            {
                "reference": "WS-9",
                "violations_state": "none",
            },
            {"reference": "WS-9", "warnings_given": ""},
            {"reference": "WS-9", "warnings_given": "-1"},
            {"reference": "WS-9", "repeat_warnings": "7"},
            {"reference": "WS-9", "follow_up_state": ""},
            {"reference": "WS-9", "follow_up_state": "assumed"},
            {"reference": "WS-9", "follow_up_actions": ""},
            {
                "reference": "WS-9",
                "follow_up_state": "not_yet",
            },
            {
                "reference": "WS-9",
                "follow_up_state": "none",
                "follow_up_actions": "",
            },
            {
                "reference": "WS-9",
                "warnings_given": "0",
                "repeat_warnings": "0",
            },
            {"reference": " ws-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.worker_ppe_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/worker-ppe",
            {"reference": ["WS-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

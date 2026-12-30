"""Work permits metric register (SPD Appendix B(d)(i)).

Hand figures: WP-1 40/40 all_received, WP-2 25/20 actions,
WP-3 10/4 not_yet, WP-4 8/8 all_received, WP-5 12/9 actions.
Standing 5, required 95, received 81, outstanding 14,
all_received 2, actions_taken 2, not_yet 1. Cancel WP-5:
4/83/72/11, restore back. Correct WP-3 to 10/10
all_received: required 95, received 87, outstanding 8,
all_received 3, not_yet 0, history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class WorkPermits2439Test(unittest.TestCase):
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
            "reference": ["WP-1"],
            "reporting_period": ["2027-02"],
            "number_required": ["40"],
            "number_received": ["40"],
            "actions_state": ["all_received"],
            "actions_taken": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/work-permits", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="WP-2",
                number_required="25",
                number_received="20",
                actions_state="actions_taken",
                actions_taken="chased ministry desk twice",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="WP-3",
                number_required="10",
                number_received="4",
                actions_state="not_yet",
            )[0],
            303,
        )
        self.assertEqual(self.create(reference="WP-4", number_required="8", number_received="8")[0], 303)
        self.assertEqual(
            self.create(
                reference="WP-5",
                number_required="12",
                number_received="9",
                actions_state="actions_taken",
                actions_taken="agent appointed for three files",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/work-permits")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.work_permit_totals(self.cid)
        return (
            t["standing"],
            t["required"],
            t["received"],
            t["outstanding"],
            t["all_received"],
            t["actions_taken"],
            t["not_yet"],
        )

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 95, 81, 14, 2, 2, 1))
        body = self.page()
        self.assertIn("Appendix B(d)(i)", body)
        self.assertIn("number required, number received", body)
        rows = {r["reference"]: r for r in self.store.list_work_permits(self.cid)}
        status, *_ = self.post(f"/work-permits/{rows['WP-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals()[:4], (4, 83, 72, 11))
        status, *_ = self.post(f"/work-permits/{rows['WP-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/work-permits/{rows['WP-3']['id']}/correct",
            {
                "number_received": ["10"],
                "actions_state": ["all_received"],
                "actions_taken": [""],
                "reason": ["remaining six issued"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 95, 87, 8, 3, 2, 0))
        row = self.store.get_work_permit(rows["WP-3"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "WP-9", "reporting_period": ""},
            {"reference": "WP-9", "number_required": ""},
            {"reference": "WP-9", "number_required": "0"},
            {"reference": "WP-9", "number_required": "-3"},
            {"reference": "WP-9", "number_required": "4.5"},
            {"reference": "WP-9", "number_received": ""},
            {"reference": "WP-9", "number_received": "-1"},
            {"reference": "WP-9", "number_received": "41"},
            {"reference": "WP-9", "actions_state": ""},
            {"reference": "WP-9", "actions_state": "assumed"},
            {"reference": "WP-9", "actions_taken": "chased"},
            {
                "reference": "WP-9",
                "number_received": "39",
                "actions_state": "all_received",
            },
            {
                "reference": "WP-9",
                "number_received": "39",
                "actions_state": "actions_taken",
                "actions_taken": "",
            },
            {
                "reference": "WP-9",
                "number_received": "39",
                "actions_state": "not_yet",
                "actions_taken": "chased",
            },
            {"reference": " wp-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.work_permit_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/work-permits",
            {"reference": ["WP-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

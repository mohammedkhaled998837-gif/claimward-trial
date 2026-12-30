"""Toolbox talks register (Appendix B(i)(ii)).

Hand figures: TB-1 talks 8 workers 60 held, TB-2 6/45
held, TB-3 0/0 not_yet, TB-4 10/72 held, TB-5 4/30 held.
Standing 5, talks 28, workers 207, held 4, not_yet 1.
Cancel TB-5: 4, talks 24, workers 177, held 3, not_yet 1.
Correct TB-3 to talks 2 workers 18 held: talks 30,
workers 225, held 5, not_yet 0, history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class ToolboxTalks2537Test(unittest.TestCase):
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
            "reference": ["TB-1"],
            "reporting_period": ["2027-03"],
            "talks": ["8"],
            "workers_trained": ["60"],
            "talks_state": ["held"],
            "talk_dates": ["2027-03-02, 2027-03-09"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/toolbox-talks", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(reference="TB-2", talks="6", workers_trained="45", talk_dates="2027-03-03")[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="TB-3",
                talks="0",
                workers_trained="0",
                talks_state="not_yet",
                talk_dates="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(reference="TB-4", talks="10", workers_trained="72", talk_dates="2027-03-16")[0],
            303,
        )
        self.assertEqual(
            self.create(reference="TB-5", talks="4", workers_trained="30", talk_dates="2027-03-23")[0],
            303,
        )

    def totals(self):
        return self.store.toolbox_talk_totals(self.cid)

    def test_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(
            self.totals(),
            {"standing": 5, "talks": 28, "workers_trained": 207, "held": 4, "not_yet": 1},
        )
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/toolbox-talks")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("Appendix B(i)(ii)", text)
        self.assertIn("toolbox talks not yet held", text)
        rows = {r["reference"]: r for r in self.store.list_toolbox_talks(self.cid)}
        status, _, payload, _ = self.post(
            f"/toolbox-talks/{rows['TB-5']['id']}/cancel", {"reason": ["duplicate period"]}
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(
            self.totals(),
            {"standing": 4, "talks": 24, "workers_trained": 177, "held": 3, "not_yet": 1},
        )
        status, _, payload, _ = self.post(f"/toolbox-talks/{rows['TB-5']['id']}/restore", {"reason": ["was standing"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals()["standing"], 5)
        status, _, payload, _ = self.post(
            f"/toolbox-talks/{rows['TB-3']['id']}/correct",
            {
                "talks": ["2"],
                "workers_trained": ["18"],
                "talks_state": ["held"],
                "talk_dates": ["2027-03-30"],
                "reason": ["talks held late March"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(
            self.totals(),
            {"standing": 5, "talks": 30, "workers_trained": 225, "held": 5, "not_yet": 0},
        )
        row = self.store.get_toolbox_talk(rows["TB-3"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "tb-1"},
            {"reference": "TB-9", "talks": "-1"},
            {"reference": "TB-9", "workers_trained": "2.5"},
            {"reference": "TB-9", "talks_state": ""},
            {"reference": "TB-9", "talks_state": "held", "talk_dates": ""},
            {"reference": "TB-9", "talks_state": "held", "talks": "0"},
            {"reference": "TB-9", "talks_state": "held", "talk_dates": "2027-02-30"},
            {"reference": "TB-9", "talks_state": "not_yet", "talks": "3", "talk_dates": ""},
            {"reference": "TB-9", "talks_state": "not_yet", "talks": "0", "talk_dates": "2027-03-02"},
            {"reference": "TB-9", "reporting_period": ""},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.totals()["standing"], 1)

    def test_no_token_refused(self):
        status, _, _, _ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/toolbox-talks",
            {"reference": ["TB-1"]},
            None,
        )
        self.assertEqual(status, 403)
        self.assertEqual(self.totals()["standing"], 0)


if __name__ == "__main__":
    unittest.main()

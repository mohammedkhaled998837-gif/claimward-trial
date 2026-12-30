"""Sensitization training register (Appendix B(i)(iii)).

Hand figures: ST-1 communicable events 2 workers-in-period
45 past 120 held, ST-2 gender 1/30/80 held, ST-3 flag
person 0/0/15 not_yet, ST-4 communicable 3/50/170 held,
ST-5 gender 1/20/100 held. Standing 5, held 4, not_yet 1,
events 7, workers in period 145. Cancel ST-5: 4/3/1
events 6 workers 125, restore back. Correct ST-3 to held
events 1 workers 12 past 27: held 5, not_yet 0, events 8,
workers 157, history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class SensitizationTrainingTest(unittest.TestCase):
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
            "reference": ["ST-1"],
            "reporting_period": ["2027-03"],
            "topic": ["communicable_diseases"],
            "events": ["2"],
            "event_dates": ["2027-03-03, 2027-03-10"],
            "workers_in_period": ["45"],
            "workers_in_past": ["120"],
            "training_state": ["held"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/sensitization-training", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="ST-2",
                topic="gender",
                events="1",
                event_dates="2027-03-12",
                workers_in_period="30",
                workers_in_past="80",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="ST-3",
                topic="flag_person",
                events="0",
                event_dates="",
                workers_in_period="0",
                workers_in_past="15",
                training_state="not_yet",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="ST-4",
                events="3",
                event_dates="2027-03-05, 2027-03-15, 2027-03-22",
                workers_in_period="50",
                workers_in_past="170",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="ST-5",
                topic="gender",
                events="1",
                event_dates="2027-03-25",
                workers_in_period="20",
                workers_in_past="100",
            )[0],
            303,
        )

    def totals(self):
        return self.store.sensitization_training_totals(self.cid)

    def test_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(
            self.totals(),
            {"standing": 5, "held": 4, "not_yet": 1, "events": 7, "workers_in_period": 145},
        )
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/sensitization-training")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("Appendix B(i)(iii)", text)
        self.assertIn("communicable", text)
        self.assertIn("flag person", text)
        rows = {r["reference"]: r for r in self.store.list_sensitization_training(self.cid)}
        status, _, payload, _ = self.post(
            f"/sensitization-training/{rows['ST-5']['id']}/cancel", {"reason": ["duplicate period"]}
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(
            self.totals(),
            {"standing": 4, "held": 3, "not_yet": 1, "events": 6, "workers_in_period": 125},
        )
        status, _, payload, _ = self.post(
            f"/sensitization-training/{rows['ST-5']['id']}/restore", {"reason": ["was standing"]}
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals()["standing"], 5)
        status, _, payload, _ = self.post(
            f"/sensitization-training/{rows['ST-3']['id']}/correct",
            {
                "events": ["1"],
                "event_dates": ["2027-03-20"],
                "workers_in_period": ["12"],
                "workers_in_past": ["27"],
                "training_state": ["held"],
                "reason": ["session held late in period"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(
            self.totals(),
            {"standing": 5, "held": 5, "not_yet": 0, "events": 8, "workers_in_period": 157},
        )
        row = self.store.get_sensitization_training(rows["ST-3"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "st-1"},
            {"reference": "ST-9", "topic": ""},
            {"reference": "ST-9", "topic": "safety"},
            {"reference": "ST-9", "events": "-1"},
            {"reference": "ST-9", "workers_in_period": "2.5"},
            {"reference": "ST-9", "workers_in_past": "-3"},
            {"reference": "ST-9", "training_state": ""},
            {"reference": "ST-9", "events": "0"},
            {"reference": "ST-9", "event_dates": ""},
            {"reference": "ST-9", "event_dates": "2027-02-30"},
            {
                "reference": "ST-9",
                "training_state": "not_yet",
                "events": "1",
                "event_dates": "",
                "workers_in_period": "0",
            },
            {
                "reference": "ST-9",
                "training_state": "not_yet",
                "events": "0",
                "event_dates": "2027-03-01",
                "workers_in_period": "0",
            },
            {
                "reference": "ST-9",
                "training_state": "not_yet",
                "events": "0",
                "event_dates": "",
                "workers_in_period": "5",
            },
            {"reference": "ST-9", "reporting_period": ""},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.totals()["standing"], 1)

    def test_no_token_refused(self):
        status, _, _, _ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/sensitization-training",
            {"reference": ["ST-1"]},
            None,
        )
        self.assertEqual(status, 403)
        self.assertEqual(self.totals()["standing"], 0)


if __name__ == "__main__":
    unittest.main()

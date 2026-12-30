"""Induction training register (Appendix B(i)(i)).

Hand figures: IT-1 new 40 receiving 38 held, IT-2 new
25 receiving 25 held, IT-3 new 12 receiving 0 not_yet,
IT-4 new 30 receiving 28 held, IT-5 new 10 receiving
9 held. Standing 5, new 117, receiving 100, held 4,
not_yet 1. Cancel IT-5: 4/107/91/3/1, restore back.
Correct IT-3 to receiving 12 held: receiving 112,
held 5, not_yet 0, history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class InductionTraining2527Test(unittest.TestCase):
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
            "reference": ["IT-1"],
            "reporting_period": ["2027-02"],
            "new_workers": ["40"],
            "receiving_workers": ["38"],
            "training_state": ["held"],
            "training_dates": ["2027-02-03, 2027-02-04"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/induction-training", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(reference="IT-2", new_workers="25", receiving_workers="25", training_dates="2027-02-10")[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="IT-3",
                new_workers="12",
                receiving_workers="0",
                training_state="not_yet",
                training_dates="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(reference="IT-4", new_workers="30", receiving_workers="28", training_dates="2027-02-17")[0],
            303,
        )
        self.assertEqual(
            self.create(reference="IT-5", new_workers="10", receiving_workers="9", training_dates="2027-02-24")[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/induction-training")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.induction_training_totals(self.cid)
        return (t["standing"], t["new_workers"], t["receiving_workers"], t["held"], t["not_yet"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 117, 100, 4, 1))
        body = self.page()
        self.assertIn("Appendix B(i)(i)", body)
        self.assertIn("induction", body.lower())
        rows = {r["reference"]: r for r in self.store.list_induction_training(self.cid)}
        status, *_ = self.post(f"/induction-training/{rows['IT-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 107, 91, 3, 1))
        status, *_ = self.post(f"/induction-training/{rows['IT-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/induction-training/{rows['IT-3']['id']}/correct",
            {
                "new_workers": ["12"],
                "receiving_workers": ["12"],
                "training_state": ["held"],
                "training_dates": ["2027-02-27"],
                "reason": ["training held"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 117, 112, 5, 0))
        row = self.store.get_induction_training(rows["IT-3"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "IT-9", "reporting_period": ""},
            {"reference": "IT-9", "new_workers": ""},
            {"reference": "IT-9", "new_workers": "-1"},
            {"reference": "IT-9", "new_workers": "4.5"},
            {"reference": "IT-9", "receiving_workers": "-2"},
            {"reference": "IT-9", "receiving_workers": "x"},
            {"reference": "IT-9", "training_state": ""},
            {"reference": "IT-9", "training_state": "assumed"},
            {"reference": "IT-9", "receiving_workers": "0"},
            {"reference": "IT-9", "training_dates": ""},
            {"reference": "IT-9", "training_dates": "2027-02-30"},
            {"reference": "IT-9", "training_dates": "2027-02-10, soon"},
            {
                "reference": "IT-9",
                "training_state": "not_yet",
                "receiving_workers": "3",
                "training_dates": "",
            },
            {
                "reference": "IT-9",
                "training_state": "not_yet",
                "receiving_workers": "0",
                "training_dates": "2027-02-10",
            },
            {"reference": " it-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.induction_training_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/induction-training",
            {"reference": ["IT-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

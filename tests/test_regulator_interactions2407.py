"""Regulator interactions register (SPD Appendix B(c)).

Hand figures: RI-1 interaction outcome recorded, RI-2
interaction outcome recorded, RI-3 interaction outcome
not_yet, RI-4 negative, RI-5 negative. Standing 5,
interactions 3, negative 2, outcome recorded 2, awaiting
outcome 1. Cancel RI-5: 4/3/1, restore back. Correct RI-3
to outcome recorded: recorded 3, awaiting 0, history keeps
not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class RegulatorInteractions2407Test(unittest.TestCase):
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
            "reference": ["RI-1"],
            "reporting_period": ["2027-02"],
            "interaction_state": ["interaction"],
            "agency": ["Environment Agency"],
            "interaction_date": ["2027-02-03"],
            "subject": ["dust permit"],
            "outcome_state": ["recorded"],
            "outcome": ["permit confirmed"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/regulator-interactions", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.create(reference="RI-2", agency="Water Authority")[0], 303)
        self.assertEqual(
            self.create(reference="RI-3", outcome_state="not_yet", outcome="")[0],
            303,
        )
        for ref in ("RI-4", "RI-5"):
            self.assertEqual(
                self.create(
                    reference=ref,
                    interaction_state="negative",
                    agency="",
                    interaction_date="",
                    subject="",
                    outcome_state="",
                    outcome="",
                )[0],
                303,
            )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/regulator-interactions")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        totals = self.store.regulator_interaction_totals(self.cid)
        self.assertEqual(
            (
                totals["standing"],
                totals["interactions"],
                totals["negative"],
                totals["outcome_recorded"],
                totals["awaiting_outcome"],
            ),
            (5, 3, 2, 2, 1),
        )
        body = self.page()
        self.assertIn("Appendix B", body)
        self.assertIn("report the negative", body)
        rows = {r["reference"]: r for r in self.store.list_regulator_interactions(self.cid)}
        status, *_ = self.post(
            f"/regulator-interactions/{rows['RI-5']['id']}/cancel",
            {"reason": ["duplicate entry"]},
        )
        self.assertEqual(status, 303)
        totals = self.store.regulator_interaction_totals(self.cid)
        self.assertEqual((totals["standing"], totals["interactions"], totals["negative"]), (4, 3, 1))
        status, *_ = self.post(
            f"/regulator-interactions/{rows['RI-5']['id']}/restore",
            {"reason": ["entry stands"]},
        )
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/regulator-interactions/{rows['RI-3']['id']}/correct",
            {
                "outcome_state": ["recorded"],
                "outcome": ["no objection"],
                "reason": ["outcome received"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.regulator_interaction_totals(self.cid)
        self.assertEqual((totals["outcome_recorded"], totals["awaiting_outcome"]), (3, 0))
        row = self.store.get_regulator_interaction(rows["RI-3"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "RI-9", "reporting_period": ""},
            {"reference": "RI-9", "interaction_state": ""},
            {"reference": "RI-9", "interaction_state": "assumed"},
            {"reference": "RI-9", "agency": ""},
            {"reference": "RI-9", "interaction_date": "03/02/2027"},
            {"reference": "RI-9", "subject": ""},
            {"reference": "RI-9", "outcome_state": ""},
            {"reference": "RI-9", "outcome": ""},
            {"reference": "RI-9", "outcome_state": "not_yet"},
            {
                "reference": "RI-9",
                "interaction_state": "negative",
                "outcome_state": "",
                "outcome": "",
            },
            {
                "reference": "RI-9",
                "interaction_state": "negative",
                "agency": "",
                "interaction_date": "",
                "subject": "",
            },
            {"reference": " ri-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.regulator_interaction_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/regulator-interactions",
            {"reference": ["RI-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

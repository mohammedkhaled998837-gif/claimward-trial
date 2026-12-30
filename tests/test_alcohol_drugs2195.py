"""Alcoholic liquor or drugs register (SPD GCC 9.4.11).

Hand figures: AD-1 alcohol import reviewed no incident; AD-2
drugs sell not yet reviewed, incident occurred; AD-3 alcohol
give reviewed none; AD-4 drugs barter not yet none; AD-5
alcohol dispose reviewed occurred. Standing 5, alcohol 3,
drugs 2, reviewed 3, not yet 2, no incident 3, occurred 2.
Cancel AD-4: standing 4, drugs 1, not yet 1, no incident 2;
restore back. Correct AD-2 to reviewed: reviewed 4, not yet
1, history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class AlcoholDrugs2195Test(unittest.TestCase):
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
            "reference": ["AD-1"],
            "substance_type": ["alcoholic_liquor"],
            "act": ["import"],
            "actor_group": ["contractor"],
            "place": ["Site gate and stores"],
            "control_measure": ["Gate inspection of deliveries; no liquor admitted"],
            "law_reference": ["Laws of the Country as typed by the engineer"],
            "effective_date": ["2027-01-05"],
            "review_state": ["reviewed"],
            "review_date": ["2027-02-01"],
            "review_outcome": ["Gate log checked; nothing admitted"],
            "incident_state": ["none"],
            "incident_date": [""],
            "incident_description": [""],
            "incident_action": [""],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/alcohol-drugs", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/alcohol-drugs/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def seed(self):
        rows = [
            {},
            {
                "reference": ["AD-2"],
                "substance_type": ["drugs"],
                "act": ["sell"],
                "actor_group": ["personnel"],
                "place": ["Labor camp"],
                "control_measure": ["Camp rules briefing and random locker checks"],
                "review_state": ["not_yet"],
                "review_date": [""],
                "review_outcome": [""],
                "incident_state": ["occurred"],
                "incident_date": ["2027-01-20"],
                "incident_description": ["Sale by a worker reported"],
                "incident_action": ["Worker removed; reported to Project Manager"],
            },
            {
                "reference": ["AD-3"],
                "act": ["give"],
                "actor_group": ["personnel"],
            },
            {
                "reference": ["AD-4"],
                "substance_type": ["drugs"],
                "act": ["barter"],
                "review_state": ["not_yet"],
                "review_date": [""],
                "review_outcome": [""],
            },
            {
                "reference": ["AD-5"],
                "act": ["dispose"],
                "incident_state": ["occurred"],
                "incident_date": ["2027-01-25"],
                "incident_description": ["Liquor found in a delivery"],
                "incident_action": ["Delivery refused and returned"],
            },
        ]
        for row in rows:
            status, _, payload, _ = self.create(**row)
            self.assertEqual(status, 303, payload.decode())

    def totals(self):
        return self.store.alcohol_drugs_totals(self.cid)

    def test_hand_calc_cancel_restore_correct(self):
        self.seed()
        totals = self.totals()
        self.assertEqual(totals["standing"], 5)
        self.assertEqual(totals["alcoholic_liquor"], 3)
        self.assertEqual(totals["drugs"], 2)
        self.assertEqual(totals["reviewed"], 3)
        self.assertEqual(totals["not_yet_reviewed"], 2)
        self.assertEqual(totals["no_incident"], 3)
        self.assertEqual(totals["incident_occurred"], 2)
        rows = self.store.list_alcohol_drugs(self.cid)
        by_ref = {r["reference"]: r for r in rows}
        status, _, payload, _ = self.act(by_ref["AD-4"]["id"], "cancel", reason="duplicate control")
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual(
            (totals["standing"], totals["drugs"], totals["not_yet_reviewed"], totals["no_incident"]),
            (4, 1, 1, 2),
        )
        status, _, payload, _ = self.act(by_ref["AD-4"]["id"], "restore", reason="control reinstated")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals()["standing"], 5)
        status, _, payload, _ = self.act(
            by_ref["AD-2"]["id"],
            "correct",
            review_state="reviewed",
            review_date="2027-03-01",
            review_outcome="Camp checks reviewed with camp boss",
            reason="review done",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual((totals["reviewed"], totals["not_yet_reviewed"]), (4, 1))
        row = self.store.get_alcohol_drugs(by_ref["AD-2"]["id"])
        self.assertIn("not_yet", row["history"])
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/alcohol-drugs")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("GCC 9.4.11", text)
        self.assertIn("AD-2", text)

    def test_refusals_store_nothing(self):
        self.seed()
        cases = [
            {"reference": [" ad-1 "]},
            {"reference": ["AD-9"], "substance_type": [""]},
            {"reference": ["AD-9"], "substance_type": ["tobacco"]},
            {"reference": ["AD-9"], "act": [""]},
            {"reference": ["AD-9"], "act": ["drink"]},
            {"reference": ["AD-9"], "actor_group": [""]},
            {"reference": ["AD-9"], "place": [""]},
            {"reference": ["AD-9"], "control_measure": [""]},
            {"reference": ["AD-9"], "law_reference": [""]},
            {"reference": ["AD-9"], "review_date": [""]},
            {"reference": ["AD-9"], "review_outcome": [""]},
            {"reference": ["AD-9"], "review_state": ["not_yet"]},
            {"reference": ["AD-9"], "review_date": ["2027-01-01"]},
            {
                "reference": ["AD-9"],
                "incident_state": ["occurred"],
                "incident_date": [""],
                "incident_description": ["x"],
                "incident_action": ["y"],
            },
            {
                "reference": ["AD-9"],
                "incident_state": ["occurred"],
                "incident_date": ["2027-01-01"],
                "incident_description": ["x"],
                "incident_action": ["y"],
            },
            {"reference": ["AD-9"], "incident_description": ["carried"]},
        ]
        for case in cases:
            status, _, payload, _ = self.create(**case)
            self.assertEqual(status, 400, (case, payload.decode()))
        self.assertEqual(self.totals()["standing"], 5)

    def test_no_token_refused(self):
        status, _, _, _ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/alcohol-drugs",
            {"reference": ["AD-1"]},
            None,
        )
        self.assertEqual(status, 403)

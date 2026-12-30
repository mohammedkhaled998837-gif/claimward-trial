"""Misprocurement declaration register (Appendix A 2.2(c)).

Hand figures: MP-1..MP-5, declared MP-1,2,3,5 (4),
not_declared MP-4 (1), standing 5. Cancel MP-5: 4/3/1,
restore back. Correct MP-3 to not_declared: 5/3/2,
history keeps declared.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Misprocurement2771Test(unittest.TestCase):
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
            "reference": ["MP-1"],
            "determined_on": ["2027-03-04"],
            "representative": ["procurement officer of the Borrower"],
            "representative_of": ["borrower"],
            "practice": ["collusive"],
            "phase": ["procurement"],
            "borrower_action": ["not_taken"],
            "action_details": [""],
            "failure_details": ["Borrower knew in January and did not inform the Bank"],
            "outcome": ["declared"],
            "bank_action": ["misprocurement declared for the contract"],
            "basis": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/misprocurement", form)

    def not_declared(self, reference):
        return self.create(
            reference=reference,
            borrower_action="timely_appropriate",
            action_details="officer suspended and Bank informed within a week",
            failure_details="",
            outcome="not_declared",
            bank_action="",
            basis="timely and appropriate action satisfactory to the Bank",
        )

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.create(reference="MP-2", practice="fraudulent")[0], 303)
        self.assertEqual(self.create(reference="MP-3", phase="execution")[0], 303)
        self.assertEqual(self.not_declared("MP-4")[0], 303)
        self.assertEqual(
            self.create(
                reference="MP-5",
                representative_of="proceeds_recipient",
                practice="obstructive",
                phase="selection",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/misprocurement")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.misprocurement_totals(self.cid)
        return (t["standing"], t["declared"], t["not_declared"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 4, 1))
        body = self.page()
        self.assertIn("Appendix A 2.2(c)", body)
        self.assertIn("misprocurement", body)
        rows = {r["reference"]: r for r in self.store.list_misprocurement(self.cid)}
        status, *_ = self.post(f"/misprocurement/{rows['MP-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 3, 1))
        status, *_ = self.post(f"/misprocurement/{rows['MP-5']['id']}/restore", {"reason": ["not a duplicate"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (5, 4, 1))
        status, *_ = self.post(
            f"/misprocurement/{rows['MP-3']['id']}/correct",
            {
                "determined_on": ["2027-03-04"],
                "representative": ["procurement officer of the Borrower"],
                "representative_of": ["borrower"],
                "practice": ["collusive"],
                "phase": ["execution"],
                "borrower_action": ["timely_appropriate"],
                "action_details": ["contract manager removed, Bank informed at once"],
                "failure_details": [""],
                "outcome": ["not_declared"],
                "bank_action": [""],
                "basis": ["action satisfactory to the Bank"],
                "reason": ["Bank letter received"],
            },
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (5, 3, 2))
        row = self.store.get_misprocurement(rows["MP-3"]["id"])
        self.assertIn("declared", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "mp-1"},  # duplicate identity
            {"reference": "MP-9", "representative_of": ""},
            {"reference": "MP-9", "representative_of": "contractor"},
            {"reference": "MP-9", "practice": ""},
            {"reference": "MP-9", "practice": "rude"},
            {"reference": "MP-9", "phase": ""},
            {"reference": "MP-9", "borrower_action": ""},
            {"reference": "MP-9", "action_details": "did something"},  # crossed
            {"reference": "MP-9", "failure_details": ""},
            {"reference": "MP-9", "outcome": ""},
            {"reference": "MP-9", "bank_action": ""},
            {"reference": "MP-9", "basis": "some basis"},  # crossed
            {  # declared although timely action taken
                "reference": "MP-9",
                "borrower_action": "timely_appropriate",
                "action_details": "acted at once",
                "failure_details": "",
            },
            {"reference": "MP-9", "determined_on": ""},
            {"reference": "MP-9", "representative": ""},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.totals(), (1, 1, 0))
        # no token
        status, *_ = self.app.handle("POST", f"/contracts/{self.cid}/misprocurement", {"reference": ["MP-8"]}, None)
        self.assertEqual(status, 403)
        self.assertEqual(self.totals(), (1, 1, 0))

    def test_archived_contract_refuses(self):
        self.seed()
        rows = {r["reference"]: r for r in self.store.list_misprocurement(self.cid)}
        status, *_ = self.post(
            f"/contracts/{self.cid}/archive",
            {"archived": ["1"], "reason": ["works complete"]},
        )
        self.assertEqual(status, 303)
        status, *_ = self.create(reference="MP-7")
        self.assertEqual(status, 400)
        status, *_ = self.post(f"/misprocurement/{rows['MP-1']['id']}/cancel", {"reason": ["x"]})
        self.assertEqual(status, 400)
        self.assertEqual(self.totals(), (5, 4, 1))


if __name__ == "__main__":
    unittest.main()

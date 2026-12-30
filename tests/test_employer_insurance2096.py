"""Employer-effected insurance premium recovery (SPD GCC 13.2).

Hand figures: EI-1 policy not provided, works, EGP 45000.50,
recover from payments due; EI-2 certificate not provided,
equipment, EGP 12000, debt due; EI-3 both not provided, injury,
USD 3000.25, recovered; EI-4 policy not provided, property,
EGP 7500, recovered. Totals standing 4, policy 2, certificate 1,
both 1, from payments 1, debt 1, recovered 2; EGP outstanding
57000.50, EGP recovered 7500, USD recovered 3000.25. Cancel
EI-2: standing 3, debt 0, EGP outstanding 45000.50; restore.
Correct EI-1 to recovered: EGP outstanding 12000, EGP recovered
52500.50, history keeps from_payments_due.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class EmployerInsuranceTest(unittest.TestCase):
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
            "reference": ["EI-1"],
            "missing_kind": ["policy"],
            "event_kind": ["works"],
            "other_event": [""],
            "description": ["works cover policy not delivered"],
            "insurer": ["Delta Insurance"],
            "policy_reference": ["EMP-POL-1"],
            "effected_date": ["2027-01-10"],
            "premium": ["45000.50"],
            "currency": ["EGP"],
            "premium_paid_date": ["2027-01-12"],
            "recovery_state": ["from_payments_due"],
            "recovery_reference": [""],
            "recovery_date": [""],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/employer-insurance", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/employer-insurance/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def seed(self):
        rows = [
            {},
            {
                "reference": ["EI-2"],
                "missing_kind": ["certificate"],
                "event_kind": ["equipment"],
                "description": ["equipment certificate not delivered"],
                "policy_reference": ["EMP-POL-2"],
                "premium": ["12000"],
                "recovery_state": ["debt_due"],
            },
            {
                "reference": ["EI-3"],
                "missing_kind": ["both"],
                "event_kind": ["injury"],
                "description": ["injury policy and certificate missing"],
                "policy_reference": ["EMP-POL-3"],
                "premium": ["3000.25"],
                "currency": ["USD"],
                "recovery_state": ["recovered"],
                "recovery_reference": ["DED-3"],
                "recovery_date": ["2027-02-01"],
            },
            {
                "reference": ["EI-4"],
                "event_kind": ["property"],
                "description": ["property cover policy not delivered"],
                "policy_reference": ["EMP-POL-4"],
                "premium": ["7500"],
                "recovery_state": ["recovered"],
                "recovery_reference": ["DED-4"],
                "recovery_date": ["2027-02-05"],
            },
        ]
        for row in rows:
            status, _, payload, _ = self.create(**row)
            self.assertEqual(status, 303, payload.decode())

    def test_hand_figures(self):
        self.seed()
        totals = self.store.employer_insurance_totals(self.cid)
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(
            (totals["policy"], totals["certificate"], totals["both"]),
            (2, 1, 1),
        )
        self.assertEqual(
            (
                totals["from_payments_due"],
                totals["debt_due"],
                totals["recovered"],
            ),
            (1, 1, 2),
        )
        self.assertEqual(totals["outstanding"]["EGP"], Decimal("57000.50"))
        self.assertEqual(totals["recovered_money"]["EGP"], Decimal("7500"))
        self.assertEqual(totals["recovered_money"]["USD"], Decimal("3000.25"))
        self.assertNotIn("USD", totals["outstanding"])
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/employer-insurance")
        self.assertEqual(status, 200)
        body = payload.decode()
        self.assertIn("GCC 13.2", body)
        self.assertIn("debt due", body)
        self.assertIn("57000.50", body)

    def test_cancel_restore_and_correct(self):
        self.seed()
        rows = self.store.list_employer_insurance(self.cid)
        ei2 = next(r for r in rows if r["reference"] == "EI-2")
        status, _, payload, _ = self.act(ei2["id"], "cancel", reason="recorded twice")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.employer_insurance_totals(self.cid)
        self.assertEqual((totals["standing"], totals["debt_due"]), (3, 0))
        self.assertEqual(totals["outstanding"]["EGP"], Decimal("45000.50"))
        status, _, payload, _ = self.act(ei2["id"], "restore", reason="record was right")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.employer_insurance_totals(self.cid)
        self.assertEqual((totals["standing"], totals["debt_due"]), (4, 1))
        ei1 = next(r for r in rows if r["reference"] == "EI-1")
        status, _, payload, _ = self.act(
            ei1["id"],
            "correct",
            recovery_state="recovered",
            recovery_reference="DED-1",
            recovery_date="2027-03-01",
            reason="deducted from March payment",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.employer_insurance_totals(self.cid)
        self.assertEqual(totals["outstanding"]["EGP"], Decimal("12000"))
        self.assertEqual(totals["recovered_money"]["EGP"], Decimal("52500.50"))
        history = self.store.get_employer_insurance(ei1["id"])["history"]
        self.assertIn("from_payments_due", history)

    def test_refusals_store_nothing(self):
        self.seed()
        bad = [
            {"reference": ["EI-1\u2060"]},
            {"reference": ["EI-5"], "missing_kind": [""]},
            {"reference": ["EI-5"], "missing_kind": ["letter"]},
            {"reference": ["EI-5"], "event_kind": [""]},
            {"reference": ["EI-5"], "event_kind": ["other"]},
            {"reference": ["EI-5"], "other_event": ["fire"]},
            {"reference": ["EI-5"], "recovery_state": [""]},
            {"reference": ["EI-5"], "recovery_state": ["waived"]},
            {"reference": ["EI-5"], "insurer": [""]},
            {"reference": ["EI-5"], "policy_reference": [""]},
            {"reference": ["EI-5"], "currency": [""]},
            {"reference": ["EI-5"], "description": [""]},
            {"reference": ["EI-5"], "premium": [""]},
            {"reference": ["EI-5"], "premium": ["0"]},
            {"reference": ["EI-5"], "premium": ["-10"]},
            {"reference": ["EI-5"], "effected_date": ["2027-13-40"]},
            {"reference": ["EI-5"], "premium_paid_date": ["2027-01-09"]},
            {"reference": ["EI-5"], "recovery_state": ["recovered"]},
            {
                "reference": ["EI-5"],
                "recovery_state": ["recovered"],
                "recovery_reference": ["DED-5"],
                "recovery_date": ["2027-01-11"],
            },
            {"reference": ["EI-5"], "recovery_reference": ["DED-5"]},
            {"reference": ["EI-5"], "recovery_date": ["2027-02-01"]},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.employer_insurance_totals(self.cid)["standing"], 4)


if __name__ == "__main__":
    unittest.main()

"""Written reasons on payments and archiving past the text limit.

Month step (paid/overdue): reversing a payment and correcting its
allocation each record a written reason, and archiving a contract
records one too.  The other written reasons (consultant deduction,
price adjustment, returned claim, variation order withdrawal) refuse
past 50,000 characters naming the actual length; these three were
stored at any length, so one paste accident lands in the money
record and the audit trail.  Each must refuse by name with nothing
changed; a reason at the limit is a real written reason and records.
"""

import json
import unittest
from decimal import Decimal

from claimward.domain import to_jsonable
from claimward.store import Store
from claimward.web import App

D = Decimal
LIMIT = 50000


class PaymentReasonCapsTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        self.cid = self.store.create_contract(
            {
                "name": "Reason caps",
                "currency": "EGP",
                "country": "مصر",
                "rule_set": "spd-small-works",
                "contract_amount": "100000",
                "retention_pct": "10",
                "retention_release_mode": "half_at_completion",
                "advance_kind": "percent",
                "advance_value": "0",
                "advance_recovery_method": "percent_of_gross",
                "advance_recovery_value": "0",
                "ld_rate_kind": "none",
                "ld_rate_value": "0",
                "ld_cap_kind": "none",
                "ld_cap_value": "0",
                "ld_cap_basis": "original",
                "rounding_rule": "line_half_up_2",
                "fiscal_year_start_month": 7,
            }
        )
        summary = {
            "gross_cum": D("70000"),
            "gross_current": D("70000"),
            "retention_held_cum": D("7000"),
            "retention_released_cum": D(0),
            "advance_recovered_cum": D(0),
            "advance_balance": D(0),
            "ld_deducted_cum": D(0),
            "net_current": D("63000"),
            "net_paid_cum": D("63000"),
        }
        cur = self.store.conn.execute(
            "INSERT INTO claims (contract_id, number, period_from,"
            " period_to, status, certified_snapshot_json, certificate_date)"
            " VALUES (?, 1, '2027-01-01', '2027-01-31', 'certified', ?,"
            " '2027-01-10')",
            (self.cid, json.dumps(to_jsonable({"lines": [], "summary": summary}))),
        )
        self.store.conn.commit()
        self.claim_id = cur.lastrowid
        self.pid = self.store.record_payment(self.cid, "PAY-1", "2027-03-01", D("50000"), [(self.claim_id, D("50000"))])

    def tearDown(self):
        self.store.close()

    def post(self, path, form):
        form = {k: [v] for k, v in form.items()}
        form["csrf_token"] = [self.app.csrf_token]
        status, _, payload, _ = self.app.handle("POST", path, form)
        return status, payload.decode("utf-8")

    def payment(self):
        return self.store.list_payments(self.cid)[0]

    def test_over_limit_reverse_reason_refused_named_nothing_changes(self):
        status, text = self.post(
            f"/contracts/{self.cid}/payments/{self.pid}/reverse",
            {"reason": "X" * (LIMIT + 1)},
        )
        self.assertEqual(status, 400, text)
        self.assertIn("reverse reason", text)
        self.assertIn(str(LIMIT + 1), text)
        self.assertIn(str(LIMIT), text)
        self.assertFalse(self.payment()["reversed"])
        self.assertEqual(self.payment()["reverse_reason"], "")

    def test_over_limit_correction_reason_refused_named_nothing_changes(self):
        with self.assertRaises(ValueError) as ctx:
            self.store.correct_allocation(self.pid, [(self.claim_id, D("50000"))], "Y" * (LIMIT + 1))
        msg = str(ctx.exception)
        self.assertIn("correction reason", msg)
        self.assertIn(str(LIMIT + 1), msg)
        self.assertIn(str(LIMIT), msg)
        self.assertEqual(
            self.payment()["allocations"],
            [{"claim_id": self.claim_id, "amount": D("50000")}],
        )

    def test_over_limit_archive_reason_refused_named_nothing_changes(self):
        with self.assertRaises(ValueError) as ctx:
            self.store.set_archived(self.cid, True, "Z" * (LIMIT + 1))
        msg = str(ctx.exception)
        self.assertIn("archive reason", msg)
        self.assertIn(str(LIMIT + 1), msg)
        self.assertIn(str(LIMIT), msg)
        contract = self.store.get_contract(self.cid)
        self.assertFalse(contract["archived"])
        self.assertEqual(contract["archive_reason"], "")

    def test_at_limit_reasons_record(self):
        self.store.correct_allocation(self.pid, [(self.claim_id, D("50000"))], "Y" * LIMIT)
        self.store.reverse_payment(self.pid, "X" * LIMIT, "2027-03-02")
        self.assertTrue(self.payment()["reversed"])
        self.assertEqual(self.payment()["reverse_reason"], "X" * LIMIT)
        self.store.set_archived(self.cid, True, "Z" * LIMIT)
        contract = self.store.get_contract(self.cid)
        self.assertTrue(contract["archived"])
        self.assertEqual(contract["archive_reason"], "Z" * LIMIT)


if __name__ == "__main__":
    unittest.main()

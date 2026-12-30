"""Net certified is not paid, and a quantity deduction has a visible value.

Hand calculation (retention 0, no advance, no delay damages):
claim A40x1000 + B100x500 = 90,000 claimed gross. Quantity deduction
B 10 x 500 = 5,000 (amount recorded 0) plus amount-only deduction
1,200 together: certified gross 85,000, net certified cumulative
85,000 - 1,200 = 83,800 (78,800 would mean the quantity value was
deducted twice). No payments: paid 0, remaining 83,800. After a
30,000 partial payment: paid 30,000, remaining 53,800.
"""

import unittest
from decimal import Decimal

from tests.review_blockers_base import ReviewBlockerBase

D = Decimal


class NetCertifiedQtyDeduction3741Test(ReviewBlockerBase):
    def build_certified(self):
        contract_id = self.setup_contract(
            retention_pct=["0"],
            advance_kind=["none"],
            advance_value=[""],
            advance_recovery_method=["manual"],
            advance_recovery_value=[""],
            ld_rate_kind=["none"],
            ld_rate_value=[""],
            ld_cap_kind=["none"],
            ld_cap_value=[""],
        )
        claim = self.create_claim(
            contract_id,
            {"A": 40, "B": 100},
            ("2027-01-01", "2027-01-31"),
            is_final=["yes"],
            completion_certificate_date=["2027-01-20"],
        )
        status, _, payload, _ = self.submit(claim)
        self.assertEqual(status, 303, payload.decode())
        ids = self.ids(contract_id)
        # Quantity deduction: 10 x 500 = 5,000, amount recorded as 0.
        status, _, payload, _ = self.post(
            f"/claims/{claim}/deductions",
            {"item_id": [str(ids["B"])], "qty_deducted": ["10"], "amount_deducted": ["0"], "reason": ["rejected"]},
        )
        self.assertEqual(status, 303, payload.decode())
        # Amount-only deduction together with it: 1,200.
        status, _, payload, _ = self.post(
            f"/claims/{claim}/deductions",
            {"item_id": [""], "qty_deducted": ["0"], "amount_deducted": ["1200"], "reason": ["penalty"]},
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/claims/{claim}/certify")
        self.assertEqual(status, 303, payload.decode())
        return contract_id, claim

    def test_net_certified_paid_remaining_and_qty_value(self):
        contract_id, claim = self.build_certified()
        _, snapshot = self.store.last_certified(contract_id)
        summary = snapshot["summary"]
        self.assertEqual(summary["gross_cum"], D("85000"))
        self.assertEqual(summary["other_deductions"], D("1200"))
        self.assertEqual(summary["net_current"], D("83800"))
        self.assertEqual(summary["net_paid_cum"], D("83800"))

        # No payments yet: paid is 0, remaining is the whole certified net.
        for path in (f"/contracts/{contract_id}", f"/claims/{claim}", f"/claims/{claim}/print"):
            text = self.text(self.app.handle("GET", path))
            self.assertNotIn("صافي المدفوع", text, path)
            self.assertNotIn("Total net paid", text, path)
            self.assertIn("صافي المعتمد — Net certified", text, path)
            self.assertIn("83,800.00", text, path)
            self.assertIn("المدفوع فعلًا", text, path)
            self.assertIn("الباقي", text, path)
        contract_text = self.text(self.app.handle("GET", f"/contracts/{contract_id}"))
        self.assertIn("المدفوع فعلًا — Actually paid: <span class='num'>0.00</span>", contract_text)
        self.assertIn("الباقي — Remaining: <span class='num'>83,800.00</span>", contract_text)
        # Position total counts both deduction kinds once: 5,000 + 1,200.
        self.assertIn("خصومات الاستشاري المسجلة: <span class='num'>6,200.00</span>", contract_text)

        claim_text = self.text(self.app.handle("GET", f"/claims/{claim}"))
        # Amount deduction line and the quantity value on its own line,
        # labelled already removed from the total, not deducted again.
        self.assertIn("خصومات الاستشاري — Consultant deductions</td><td class='num'>-1,200.00</td>", claim_text)
        self.assertIn("خصم كمية الاستشاري", claim_text)
        self.assertIn("اتخصم خلاص من الإجمالي", claim_text)
        self.assertIn("already removed from the total", claim_text)
        self.assertIn("<td class='num'>5,000.00</td>", claim_text)
        self.assertNotIn("78,800", claim_text)

        csv_text = self.text(self.app.handle("GET", f"/claims/{claim}/certified.csv"))
        self.assertNotIn("total_net_paid", csv_text)
        self.assertIn("net_certified_cum,83800", csv_text)
        self.assertIn("paid_actually,0", csv_text)
        self.assertIn("remaining,83800", csv_text)
        self.assertIn("qty_deduction_value_already_removed,5000", csv_text)
        self.assertIn("total_net_certified,83800", csv_text)

        # Partial payment of 30,000: remaining 83,800 - 30,000 = 53,800.
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/payments",
            {
                "reference": ["PAY-3741"],
                "date_paid": ["2027-02-10"],
                "amount": ["30000"],
                f"alloc_{claim}": ["30000"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        contract_text = self.text(self.app.handle("GET", f"/contracts/{contract_id}"))
        self.assertIn("المدفوع فعلًا — Actually paid: <span class='num'>30,000.00</span>", contract_text)
        self.assertIn("الباقي — Remaining: <span class='num'>53,800.00</span>", contract_text)
        claim_text = self.text(self.app.handle("GET", f"/claims/{claim}"))
        self.assertIn("المدفوع فعلًا — Actually paid: <span class='num'>30,000.00</span>", claim_text)
        self.assertIn("الباقي — Remaining: <span class='num'>53,800.00</span>", claim_text)
        csv_text = self.text(self.app.handle("GET", f"/claims/{claim}/certified.csv"))
        self.assertIn("paid_actually,30000", csv_text)
        self.assertIn("remaining,53800", csv_text)


if __name__ == "__main__":
    unittest.main()

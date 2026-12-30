"""Quantity-deduction value shown on the claim page, in the CSV and in
the contract position is the cumulative movement certifying removes,
not qty x rate.

Hand calculation: legacy chain 10.01@1.25=12.51 then 20.02@1.25=25.03
certified; claim 3 claimed cum 30.03 at today's rate 1.40, parts
20.02@1.25 (25.03) + 10.01@1.40 (14.01) = 39.04.  A quantity-only
deduction of 20.02 (amount recorded 0) leaves 10.01@1.25 = 12.51, so
the deduction is worth 39.04 - 12.51 = 26.53.  Qty x rate would show
20.02 x 1.40 = 28.03, money certifying never removed.
"""

import unittest
from decimal import Decimal

from tests.review_blockers_base import ReviewBlockerBase
from tests.test_item6_legacy3860 import LegacyParts3860Test

D = Decimal


class QtyDeductionDisplay3914Test(ReviewBlockerBase):
    def test_qty_only_deduction_shows_cumulative_movement(self):
        contract_id = LegacyParts3860Test.setup_legacy(self, [("10.01", "1.25", "12.51"), ("20.02", "1.25", "25.03")])
        claim3 = self.create_claim(contract_id, {"X": "10.01"}, ("2027-03-01", "2027-03-31"))
        status, _, payload, _ = self.submit(claim3)
        self.assertEqual(status, 303, payload.decode())
        item_id = self.ids(contract_id)["X"]
        status, _, payload, _ = self.post(
            f"/claims/{claim3}/deductions",
            {
                "item_id": [str(item_id)],
                "qty_deducted": ["20.02"],
                "amount_deducted": ["0"],
                "reason": ["consultant deduction"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/claims/{claim3}/certify", {"confirm_negative_net": ["1"]})
        self.assertEqual(status, 303, payload.decode())
        _, certified = self.store.last_certified(contract_id)
        self.assertEqual(certified["lines"][0]["cum_amount"], D("12.51"))

        claim_text = self.text(self.app.handle("GET", f"/claims/{claim3}"))
        self.assertIn("Consultant quantity deduction", claim_text)
        self.assertIn("<td class='num'>26.53</td>", claim_text)
        self.assertNotIn("28.03", claim_text)

        csv_text = self.text(self.app.handle("GET", f"/claims/{claim3}/certified.csv"))
        self.assertIn("qty_deduction_value_already_removed,26.53", csv_text)
        self.assertNotIn("28.03", csv_text)

        contract_text = self.text(self.app.handle("GET", f"/contracts/{contract_id}"))
        self.assertIn("Recorded consultant deductions: <span class='num'>26.53</span>", contract_text)
        self.assertNotIn("28.03", contract_text)


if __name__ == "__main__":
    unittest.main()

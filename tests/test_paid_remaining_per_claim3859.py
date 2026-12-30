"""Paid/remaining on a claim page count allocations up to that claim only.

Hand calculation (retention 0, no advance, no delay damages):
claim 1: B 9 x 500 = 4,500 net. A 1,000 payment allocated to claim 1
is reversed (cancelled), then 4,500 is paid allocated to claim 1.
claim 2: B 4.5 x 500 = 2,250 net, cumulative net 6,750, paid 2,250
allocated to claim 2.
Contract page: paid 4,500 + 2,250 = 6,750, remaining 0 (reversed
1,000 excluded).
Claim 1 page/print/CSV: allocations on claims up to number 1 only =
4,500 paid, remaining 4,500 - 4,500 = 0 (not 6,750 / -2,250).
Claim 2 page/CSV: allocations up to number 2 = 6,750 paid,
remaining 6,750 - 6,750 = 0.
"""

import unittest
from decimal import Decimal

from tests.review_blockers_base import ReviewBlockerBase

D = Decimal


class PaidRemainingPerClaim3859Test(ReviewBlockerBase):
    def pay(self, contract_id, reference, amount, claim, date_paid):
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/payments",
            {
                "reference": [reference],
                "date_paid": [date_paid],
                "amount": [str(amount)],
                f"alloc_{claim}": [str(amount)],
            },
        )
        self.assertEqual(status, 303, payload.decode())

    def test_paid_remaining_scoped_to_claim_number(self):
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
        claim1 = self.create_claim(contract_id, {"B": 9}, ("2027-01-01", "2027-01-31"))
        self.certify(claim1)
        # Cancelled payment: 1,000 allocated to claim 1, then reversed.
        self.pay(contract_id, "PAY-3859-CANCELLED", 1000, claim1, "2027-02-05")
        cancelled = self.store.list_payments(contract_id)[-1]
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/payments/{cancelled['id']}/reverse",
            {"reason": ["wrong account"]},
        )
        self.assertEqual(status, 303, payload.decode())
        self.pay(contract_id, "PAY-3859-ONE", 4500, claim1, "2027-02-10")

        claim2 = self.create_claim(contract_id, {"B": "4.5"}, ("2027-02-01", "2027-02-28"))
        self.certify(claim2)
        self.pay(contract_id, "PAY-3859-TWO", 2250, claim2, "2027-03-10")

        _, snapshot = self.store.last_certified(contract_id)
        self.assertEqual(snapshot["summary"]["net_paid_cum"], D("6750"))

        # Contract page unchanged: whole-contract paid and remaining.
        contract_text = self.text(self.app.handle("GET", f"/contracts/{contract_id}"))
        self.assertIn("المدفوع فعلًا — Actually paid: <span class='num'>6,750.00</span>", contract_text)
        self.assertIn("الباقي — Remaining: <span class='num'>0.00</span>", contract_text)

        # Claim 1 page and print: only allocations up to claim 1.
        for path in (f"/claims/{claim1}", f"/claims/{claim1}/print", f"/claims/{claim1}/certified"):
            text = self.text(self.app.handle("GET", path))
            self.assertIn("المدفوع فعلًا — Actually paid: <span class='num'>4,500.00</span>", text, path)
            self.assertIn("الباقي — Remaining: <span class='num'>0.00</span>", text, path)
            self.assertNotIn("-2,250.00", text, path)
        csv1 = self.text(self.app.handle("GET", f"/claims/{claim1}/certified.csv"))
        self.assertIn("net_certified_cum,4500", csv1)
        self.assertIn("paid_actually,4500", csv1)
        self.assertIn("remaining,0", csv1)
        self.assertNotIn("paid_actually,6750", csv1)

        # Claim 2 page and CSV: allocations up to claim 2.
        claim2_text = self.text(self.app.handle("GET", f"/claims/{claim2}"))
        self.assertIn("المدفوع فعلًا — Actually paid: <span class='num'>6,750.00</span>", claim2_text)
        self.assertIn("الباقي — Remaining: <span class='num'>0.00</span>", claim2_text)
        csv2 = self.text(self.app.handle("GET", f"/claims/{claim2}/certified.csv"))
        self.assertIn("net_certified_cum,6750", csv2)
        self.assertIn("paid_actually,6750", csv2)
        self.assertIn("remaining,0", csv2)


if __name__ == "__main__":
    unittest.main()

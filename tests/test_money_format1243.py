"""Canonical Decimal scale for retention release and withholding money.

Opening/manual values can arrive as bare integer-scale Decimals
(``Decimal("7500")``).  The claim summary is frozen into snapshots and
exports as text, so every retention/withholding money figure must carry
the contract rounding rule's scale (``7500.00`` under a 2-decimal rule),
exactly like retention_held_cum already does.
"""

import unittest
from decimal import Decimal

from claimward.domain import ZERO_PREVIOUS, compute_claim

D = Decimal

CONTRACT = {
    "contract_amount": "300000",
    "retention_pct": "5",
    "retention_release_mode": "half_at_completion",
    "advance_kind": "none",
    "advance_value": "0",
    "advance_recovery_method": "manual",
    "advance_recovery_value": "0",
    "ld_rate_kind": "none",
    "ld_rate_value": "0",
    "ld_cap_kind": "none",
    "ld_cap_value": "0",
    "ld_cap_basis": "original",
    "rounding_rule": "line_half_up_2",
}

LINE = {
    "code": "A",
    "description": "A",
    "unit": "m",
    "rate": D("1000"),
    "boq_qty": D("100"),
    "prev_cum_qty": D("0"),
    "prev_amount": D("0"),
    "cum_qty": D("0"),
}


class MoneyFormat1243Test(unittest.TestCase):
    def test_zero_release_and_withholding_are_canonical(self):
        summary = compute_claim(
            CONTRACT,
            [dict(LINE)],
            dict(ZERO_PREVIOUS),
            withholding_withheld=D("3000"),
        )["summary"]
        self.assertEqual(str(summary["retention_released"]), "0.00")
        self.assertEqual(str(summary["retention_released_cum"]), "0.00")
        self.assertEqual(str(summary["withholding_withheld"]), "3000.00")
        self.assertEqual(str(summary["withholding_released"]), "0.00")
        self.assertEqual(str(summary["withholding_held_cum"]), "3000.00")

    def test_release_of_bare_opening_balance_is_canonical(self):
        previous = dict(
            ZERO_PREVIOUS,
            retention_held_cum=D("7500"),
            withholding_held_cum=D("3000"),
        )
        summary = compute_claim(
            CONTRACT,
            [dict(LINE)],
            previous,
            is_final="retention_release",
            withholding_released=D("3000"),
        )["summary"]
        self.assertEqual(str(summary["retention_released"]), "7500.00")
        self.assertEqual(str(summary["retention_released_cum"]), "7500.00")
        self.assertEqual(str(summary["retention_held_cum"]), "0.00")
        self.assertEqual(str(summary["withholding_withheld"]), "0.00")
        self.assertEqual(str(summary["withholding_released"]), "3000.00")
        self.assertEqual(str(summary["withholding_held_cum"]), "0.00")


if __name__ == "__main__":
    unittest.main()

"""Hand-computed project: three claims and a final claim.

Contract (entered by the user, as in real use): amount 300,000,
retention 5%, advance 10% (=30,000) recovered at 10% of cumulative
gross, delay damages 1,000/day capped at 10% of contract amount,
rounding: each line half-up to 2 decimals, retention released in full
at the final claim.

Items: A 100×1,000, B 200×500, C 50×2,000.  BOQ total 300,000.

Claim 1 cum A40 B100 C10 → gross 110,000; retention 5,500;
  advance recovery 11,000; net 93,500.
Claim 2 claimed cum A70 B160 C30 → gross 210,000.  Consultant deducts
  20 of B (rejected) → certified gross 200,000, current 90,000,
  retention withheld 4,500, advance recovery 9,000, net 76,500.
Claim 3 starts from certified (B140), cum A110 (over BOQ) B200 C50 →
  gross 310,000, current 110,000, retention withheld 5,500,
  advance recovery 10,000 (advance now fully recovered),
  delay damages 5 days × 1,000 = 5,000, net 89,500.
Final claim, same quantities → retention released 15,500, net 15,500.
Total net paid 275,000 = 310,000 − 30,000 advance − 5,000 damages.
"""

import unittest
from decimal import Decimal

from claimward.domain import ZERO_PREVIOUS, compute_claim
from claimward.money import Rounding, parse_decimal

D = Decimal

CONTRACT = {
    "contract_amount": "300000",
    "retention_pct": "5",
    "retention_release_mode": "full_at_final",
    "advance_kind": "percent",
    "advance_value": "10",
    "advance_recovery_method": "percent_of_gross",
    "advance_recovery_value": "10",
    "ld_rate_kind": "amount_per_day",
    "ld_rate_value": "1000",
    "ld_cap_kind": "percent",
    "ld_cap_value": "10",
    "ld_cap_basis": "original",
    "rounding_rule": "line_half_up_2",
}

ITEMS = [
    ("A", "100", "1000"),
    ("B", "200", "500"),
    ("C", "50", "2000"),
]


def lines(cum, prev):
    out = []
    for code, boq, rate in ITEMS:
        prev_qty, prev_amount = prev.get(code, (D(0), D(0)))
        out.append(
            {
                "code": code,
                "description": code,
                "unit": "m",
                "rate": D(rate),
                "boq_qty": D(boq),
                "prev_cum_qty": prev_qty,
                "prev_amount": prev_amount,
                "cum_qty": D(cum[code]),
            }
        )
    return out


def previous_from(result):
    summary = result["summary"]
    prev = {key: summary[key] for key in ZERO_PREVIOUS}
    per_item = {line["code"]: (line["cum_qty"], line["cum_amount"]) for line in result["lines"]}
    return prev, per_item


class HandComputedProjectTest(unittest.TestCase):
    def test_three_claims_and_final(self):
        # Claim 1
        r1 = compute_claim(CONTRACT, lines({"A": 40, "B": 100, "C": 10}, {}), dict(ZERO_PREVIOUS), claim_index=1)
        s = r1["summary"]
        self.assertEqual(s["gross_cum"], D("110000.00"))
        self.assertEqual(s["gross_current"], D("110000.00"))
        self.assertEqual(s["retention_withheld"], D("5500.00"))
        self.assertEqual(s["retention_held_cum"], D("5500.00"))
        self.assertEqual(s["advance_total"], D("30000.00"))
        self.assertEqual(s["advance_recovery"], D("11000.00"))
        self.assertEqual(s["advance_balance"], D("19000.00"))
        self.assertEqual(s["net_current"], D("93500.00"))

        prev, per_item = previous_from(r1)

        # Claim 2 claimed, then certified after deducting 20 of B.
        r2_claimed = compute_claim(CONTRACT, lines({"A": 70, "B": 160, "C": 30}, per_item), prev, claim_index=2)
        self.assertEqual(r2_claimed["summary"]["gross_cum"], D("210000.00"))
        self.assertEqual(r2_claimed["summary"]["net_current"], D("85000.00"))

        r2 = compute_claim(CONTRACT, lines({"A": 70, "B": 140, "C": 30}, per_item), prev, claim_index=2)
        s = r2["summary"]
        self.assertEqual(s["gross_cum"], D("200000.00"))
        self.assertEqual(s["gross_current"], D("90000.00"))
        self.assertEqual(s["retention_withheld"], D("4500.00"))
        self.assertEqual(s["retention_held_cum"], D("10000.00"))
        self.assertEqual(s["advance_recovery"], D("9000.00"))
        self.assertEqual(s["net_current"], D("76500.00"))
        self.assertEqual(s["net_paid_cum"], D("170000.00"))

        prev, per_item = previous_from(r2)
        # Previous is certified: B starts at 140, not the claimed 160.
        self.assertEqual(per_item["B"][0], D("140"))

        # Claim 3: A exceeds its BOQ quantity; 5 delay days.
        r3 = compute_claim(
            CONTRACT, lines({"A": 110, "B": 200, "C": 50}, per_item), prev, delay_days_cumulative=D(5), claim_index=3
        )
        s = r3["summary"]
        line_a = [line for line in r3["lines"] if line["code"] == "A"][0]
        self.assertEqual(line_a["over_boq_qty"], D("10"))
        self.assertEqual(line_a["over_boq_pct"], D("10"))
        self.assertEqual(s["gross_cum"], D("310000.00"))
        self.assertEqual(s["gross_current"], D("110000.00"))
        self.assertEqual(s["retention_withheld"], D("5500.00"))
        self.assertEqual(s["advance_recovery"], D("10000.00"))
        self.assertEqual(s["advance_balance"], D("0.00"))
        self.assertEqual(s["ld_this"], D("5000.00"))
        self.assertEqual(s["net_current"], D("89500.00"))

        prev, per_item = previous_from(r3)

        # Final claim: retention released in full, nothing else moves.
        r4 = compute_claim(
            CONTRACT,
            lines({"A": 110, "B": 200, "C": 50}, per_item),
            prev,
            delay_days_cumulative=D(5),
            is_final=True,
            claim_index=4,
        )
        s = r4["summary"]
        self.assertEqual(s["gross_current"], D("0.00"))
        self.assertEqual(s["retention_withheld"], D("0.00"))
        self.assertEqual(s["retention_released"], D("15500.00"))
        self.assertEqual(s["retention_held_cum"], D("0.00"))
        self.assertEqual(s["advance_recovery"], D("0.00"))
        self.assertEqual(s["ld_this"], D("0.00"))
        self.assertEqual(s["net_current"], D("15500.00"))
        self.assertEqual(s["net_paid_cum"], D("275000.00"))

    def test_delay_damages_capped_and_never_double_deducted(self):
        r = compute_claim(
            CONTRACT,
            lines({"A": 100, "B": 200, "C": 50}, {}),
            dict(ZERO_PREVIOUS),
            delay_days_cumulative=D(100),
            claim_index=1,
        )
        # 100 days × 1,000 = 100,000, capped at 10% of 300,000.
        self.assertEqual(r["summary"]["ld_deducted_cum"], D("30000.00"))
        prev, per_item = previous_from(r)
        r2 = compute_claim(
            CONTRACT, lines({"A": 100, "B": 200, "C": 50}, per_item), prev, delay_days_cumulative=D(100), claim_index=2
        )
        self.assertEqual(r2["summary"]["ld_this"], D("0.00"))

    def test_final_claim_recovers_exact_advance_balance(self):
        contract = dict(CONTRACT, advance_recovery_method="manual")
        r1 = compute_claim(contract, lines({"A": 10, "B": 0, "C": 0}, {}), dict(ZERO_PREVIOUS), claim_index=1)
        self.assertEqual(r1["summary"]["advance_recovery"], D("0.00"))
        prev, per_item = previous_from(r1)
        r2 = compute_claim(contract, lines({"A": 10, "B": 0, "C": 0}, per_item), prev, is_final=True, claim_index=2)
        self.assertEqual(r2["summary"]["advance_recovery"], D("30000.00"))
        self.assertEqual(r2["summary"]["advance_balance"], D("0.00"))


class RoundingTest(unittest.TestCase):
    def test_line_vs_total_rounding_differ(self):
        contract = dict(CONTRACT, retention_pct="0", advance_kind="none", ld_rate_kind="none", ld_cap_kind="none")
        odd_lines = [
            {
                "code": code,
                "description": code,
                "unit": "m",
                "rate": D("0.335"),
                "boq_qty": D(10),
                "prev_cum_qty": D(0),
                "prev_amount": D(0),
                "cum_qty": D(1),
            }
            for code in ("X", "Y", "Z")
        ]
        per_line = compute_claim(contract, odd_lines, dict(ZERO_PREVIOUS))
        # Each 0.335 rounds half-up to 0.34; total is the sum of lines.
        self.assertEqual(per_line["summary"]["gross_cum"], D("1.02"))
        contract_total = dict(contract, rounding_rule="total_half_up_2")
        per_total = compute_claim(contract_total, odd_lines, dict(ZERO_PREVIOUS))
        # Unrounded sum 1.005 rounds half-up to 1.01.
        self.assertEqual(per_total["summary"]["gross_cum"], D("1.01"))

    def test_unknown_rounding_rule_is_an_error_not_a_default(self):
        with self.assertRaises(ValueError):
            Rounding("")
        with self.assertRaises(ValueError):
            Rounding(None)

    def test_parse_decimal_arabic_digits_and_separators(self):
        self.assertEqual(parse_decimal("١٢٣٤٫٥"), D("1234.5"))
        self.assertEqual(parse_decimal("1,250,000.75"), D("1250000.75"))
        self.assertEqual(parse_decimal("12,5"), D("12.5"))
        self.assertEqual(parse_decimal(0.1), D("0.1"))
        with self.assertRaises(ValueError):
            parse_decimal("abc")
        with self.assertRaises(ValueError):
            parse_decimal("")


if __name__ == "__main__":
    unittest.main()

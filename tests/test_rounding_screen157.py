"""Claim screen must show rates/line amounts exactly as export.

hand calculation: A1x1.005 B1x1.015 C1x2.665 D1x0.335 E1x0.005
F7x0.10, raw sum 5.725.  Screen previously half-up-rounded every rate
and line amount to 2dp regardless of the user-chosen rule.
"""

import re
import unittest
from decimal import Decimal

from claimward.web import App

D = Decimal
RATES = ["1.005", "1.015", "2.665", "0.335", "0.005", "0.10"]
QTYS = ["1", "1", "1", "1", "1", "7"]
# rule: (line amounts as in export, gross shown on screen)
EXPECTED = {
    "line_half_up_2": (["1.01", "1.02", "2.67", "0.34", "0.01", "0.70"], "5.75"),
    "line_half_even_2": (["1.00", "1.02", "2.66", "0.34", "0.00", "0.70"], "5.72"),
    "total_half_up_2": (["1.005", "1.015", "2.665", "0.335", "0.005", "0.70"], "5.73"),
    "total_half_even_2": (["1.005", "1.015", "2.665", "0.335", "0.005", "0.70"], "5.72"),
    "total_half_up_0": (["1.005", "1.015", "2.665", "0.335", "0.005", "0.70"], "6.00"),
}


def lines_table(rule):
    amounts, gross = EXPECTED[rule]
    lines = []
    for i, (rate, qty, amount) in enumerate(zip(RATES, QTYS, amounts)):
        lines.append(
            {
                "code": chr(ord("A") + i),
                "description": f"Item{i}",
                "unit": "m",
                "boq_qty": D("10"),
                "rate": D(rate),
                "prev_cum_qty": D("0"),
                "prev_amount": D("0"),
                "current_qty": D(qty),
                "current_amount": D(amount),
                "cum_qty": D(qty),
                "cum_amount": D(amount),
                "over_boq_qty": D("0"),
                "over_boq_pct": D("0"),
            }
        )
    result = {"lines": lines, "summary": {"gross_prev": D("0"), "gross_current": D(gross), "gross_cum": D(gross)}}
    contract = {"rounding_rule": rule, "contract_amount": "1000"}
    return App.__new__(App)._lines_table(result, contract)


class RoundingScreen157(unittest.TestCase):
    def test_rates_and_line_amounts_exact_as_export_all_rules(self):
        for rule, (amounts, gross) in EXPECTED.items():
            with self.subTest(rule=rule):
                html = lines_table(rule)
                cells = re.findall(r"<td class='num'>([^<]+)</td>", html)
                # Per line: boq_qty, rate, prev_qty, prev_amount,
                # current_qty, current_amount, cum_qty, cum_amount.
                screen_rates = [cells[i * 8 + 1] for i in range(6)]
                screen_amounts = [cells[i * 8 + 5] for i in range(6)]
                self.assertEqual(screen_rates, RATES)
                self.assertEqual(screen_amounts, amounts)
                self.assertEqual(cells[-2], gross)
                if rule.startswith("line_"):
                    # Displayed lines sum to the displayed gross.
                    self.assertEqual(sum(D(a) for a in screen_amounts), D(gross))
                else:
                    # Unrounded lines are labelled exact/unrounded, so
                    # they are not mistaken for rounded lines that
                    # should sum to the rounded gross.
                    self.assertIn("unrounded", html.lower())
                    self.assertIn("exact", html.lower())

    def test_half_even_example_rate_1005_amount_100(self):
        html = lines_table("line_half_even_2")
        cells = re.findall(r"<td class='num'>([^<]+)</td>", html)
        self.assertEqual(cells[1], "1.005")  # rate, exact
        self.assertEqual(cells[5], "1.00")  # amount, half-even


if __name__ == "__main__":
    unittest.main()

"""Sociologist totals header/value pairing (sheet 5803).

Hand figures from test_sociologist2572 seed data:
SO-1 18d 6 partial 4 full, SO-2 15/5/3, SO-3 0/0/0,
SO-4 20/8/5, SO-5 12/4/2. Totals by hand: standing 5,
days 18+15+0+20+12=65, partial 6+5+0+8+4=23,
full 4+3+0+5+2=14, reported 4, not reported 1.
Full (14) and partial (23) differ, so a swapped column
cannot pass: each header must sit over its own number.
"""

import re
import unittest

from tests.test_sociologist2572 import Sociologist2572Test


class SociologistTotalsHeaders5803Test(Sociologist2572Test):
    def test_each_totals_header_labels_its_own_value(self):
        self.seed()
        body = self.page()
        table = re.search(r"<h2>Totals</h2>\s*<table>(.*?)</table>", body, re.S)
        self.assertIsNotNone(table, body)
        headers = re.findall(r"<th[^>]*>([^<]+)</th>", table.group(1))
        values = re.findall(r"<td class='num'>([^<]+)</td>", table.group(1))
        self.assertEqual(len(headers), len(values), (headers, values))
        paired = dict(zip(headers, values, strict=True))
        self.assertEqual(
            paired,
            {
                "Standing": "5",
                "Days": "65",
                "Full": "14",
                "Partial": "23",
                "Reported": "4",
                "Not reported": "1",
            },
        )


if __name__ == "__main__":
    unittest.main()

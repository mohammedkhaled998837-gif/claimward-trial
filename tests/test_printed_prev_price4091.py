"""Previous price adjustment is read from the certified claims
themselves, never as the residual of the previous column.

Hand calculation: claim 1 (see test_materials_line4083) certifies
items 43,000 + materials 153,750 + price adjustment 1,000 = gross
197,750.  Claim 2 repeats the same quantities with no price
adjustment: current items 43,000, gross current 43,000, cumulative
240,750.  Its previous column must print price adjustment 1,000 --
the amount claim 1 itself certified.

Then one piastre is injected into claim 2's frozen previous gross
(197,750.01, cumulative 240,750.01), as a legacy/rounding error
would.  The printed previous price adjustment must stay 1,000.00;
the piastre must appear on its own line «فرق تقريب سابق», so the
previous-column sum test can fail: items + materials + price alone
is 197,750.00, not the printed 197,750.01, and only adding the
named rounding line reaches the printed total.
"""

import csv
import io
import json
import unittest
from decimal import Decimal

from tests.test_materials_line4083 import MaterialsLine4083Test, money, table_rows

D = Decimal
LABELS = (
    "إجمالي البنود — Items total",
    "المواد في الموقع — Materials on site",
    "فروق الأسعار — Price adjustment",
    "فرق تقريب سابق — Previous rounding difference",
    "إجمالي المستخلص — Claim total",
)


class PrintedPrevPrice4091Test(MaterialsLine4083Test):
    def printed(self, claim_id, suffix):
        status, _, payload, _ = self.app.handle("GET", f"/claims/{claim_id}{suffix}", {}, None)
        self.assertEqual(status, 200)
        by_label = {}
        for row in table_rows(payload.decode()):
            for label in LABELS:
                if row and row[0].startswith(label) and len(row) == 6:
                    by_label[label] = [money(row[1]), money(row[3]), money(row[5])]
        return by_label

    def test_previous_price_from_certified_not_residual(self):
        self.claim(
            {"A": 10, "B": 20, "C": 10, "D": 10},
            ("2027-01-01", "2027-01-31"),
            "1000",
            "2000",
        )
        claim2 = self.claim(
            {"A": 10, "B": 20, "C": 10, "D": 10},
            ("2027-02-01", "2027-02-28"),
            "0",
            "1000",
        )
        for suffix in ("", "/print"):
            rows = self.printed(claim2, suffix)
            self.assertEqual(rows[LABELS[2]], [D("1000.00"), D("0.00"), D("1000.00")], suffix)
            self.assertNotIn(LABELS[3], rows, suffix)

        # Inject the wrong piastre into the frozen previous gross.
        raw = self.store.conn.execute("SELECT certified_snapshot_json FROM claims WHERE id=?", (claim2,)).fetchone()[0]
        snapshot = json.loads(raw)
        snapshot["summary"]["gross_prev"] = {"__decimal__": "197750.01"}
        snapshot["summary"]["gross_cum"] = {"__decimal__": "240750.01"}
        self.store.conn.execute(
            "UPDATE claims SET certified_snapshot_json=? WHERE id=?",
            (json.dumps(snapshot), claim2),
        )
        self.store.conn.commit()

        for suffix in ("", "/print"):
            rows = self.printed(claim2, suffix)
            self.assertEqual(rows[LABELS[0]][0], D("43000.00"), suffix)
            self.assertEqual(rows[LABELS[1]][0], D("153750.00"), suffix)
            # Not the residual 1,000.01: claim 1 certified 1,000.00.
            self.assertEqual(rows[LABELS[2]], [D("1000.00"), D("0.00"), D("1000.00")], suffix)
            self.assertEqual(rows[LABELS[3]], [D("0.01"), D("0.00"), D("0.01")], suffix)
            self.assertEqual(rows[LABELS[4]][0], D("197750.01"), suffix)
            # The sum test can fail in the previous column: without
            # the named rounding line it does not reach the total.
            self.assertNotEqual(
                rows[LABELS[0]][0] + rows[LABELS[1]][0] + rows[LABELS[2]][0],
                rows[LABELS[4]][0],
                suffix,
            )
            for column in range(3):
                self.assertEqual(
                    rows[LABELS[0]][column]
                    + rows[LABELS[1]][column]
                    + rows[LABELS[2]][column]
                    + rows[LABELS[3]][column],
                    rows[LABELS[4]][column],
                    suffix,
                )

        status, _, payload, _ = self.app.handle("GET", f"/claims/{claim2}/export.csv", {}, None)
        self.assertEqual(status, 200)
        rows = list(csv.reader(io.StringIO(payload.decode("utf-8-sig"))))
        totals = {}
        for key in (
            "items_total",
            "materials_on_site",
            "price_adjustment_total",
            "previous_rounding_difference",
            "gross_total",
        ):
            match = [r for r in rows if len(r) >= 11 and r[0] == key]
            self.assertEqual(len(match), 1, f"CSV line {key} missing")
            totals[key] = [D(match[0][6]), D(match[0][8]), D(match[0][10])]
        self.assertEqual(totals["price_adjustment_total"], [D("1000.00"), D("0.00"), D("1000.00")])
        self.assertEqual(totals["previous_rounding_difference"], [D("0.01"), D("0.00"), D("0.01")])
        self.assertNotEqual(
            totals["items_total"][0] + totals["materials_on_site"][0] + totals["price_adjustment_total"][0],
            totals["gross_total"][0],
        )
        for column in range(3):
            self.assertEqual(
                totals["items_total"][column]
                + totals["materials_on_site"][column]
                + totals["price_adjustment_total"][column]
                + totals["previous_rounding_difference"][column],
                totals["gross_total"][column],
            )


if __name__ == "__main__":
    unittest.main()

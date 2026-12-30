"""Materials on site have their own printed line; printed lines sum
to the printed total on the page, in print, and in CSV.

Hand calculation (BOQ A 100x1000, B 200x500, C 50x2000; approved VO
adds D 100x300; retention 5%, advance recovery 10% of gross):
Steel on site 5 t x 41,000 x 75% = 153,750.00.
Claim 1 items current A10+B20+C10+D10 = 10,000+10,000+20,000+3,000
= 43,000; price adjustment +1,000; materials current +153,750;
gross current 197,750 = cumulative. Retention 9,887.50, advance
19,775, consultant deduction 2,000 -> net 166,087.50.
Claim 2 (steel installed, on site 0): items current A90+B160+C40+D90
= 90,000+80,000+80,000+27,000 = 277,000; materials current
0 - 153,750 = -153,750; gross current 123,250; cumulative items
320,000 + materials 0 + price adjustment 1,000 = 321,000
= previous gross 197,750 + current 123,250. Retention 6,162.50,
advance recovery capped: recovered 19,775 + 10% of 123,250
would pass the 30,000 advance, so recovery is 10,225;
deduction 1,000 -> net 105,862.50.
The printed retention, advance-recovery and consultant-deduction
lines themselves are read on every surface (page, print, CSV), each
checked against the hand numbers above, and printed gross minus
those three printed lines must equal the printed net.
"""

import csv
import io
import re
import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal
STEEL = {
    "reference": ["MAT-STEEL"],
    "name": ["حديد Steel"],
    "boq_code": ["C"],
    "unit": ["t"],
    "delivered_qty": ["5"],
    "installed_qty": ["0"],
    "unit_value": ["41000"],
    "contract_pct": ["75"],
    "recorded_on": ["2027-01-04"],
}


def money(text):
    return D(text.replace(",", "").strip())


def table_rows(page):
    rows = []
    for raw in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
        cells = [re.sub(r"<[^>]+>", "", cell).strip() for cell in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", raw, re.S)]
        if cells:
            rows.append(cells)
    return rows


class MaterialsLine4083Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        headers = self.ok("/contracts", dict(CONTRACT_FORM))
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})
        self.ok(
            f"/contracts/{self.cid}/variations",
            {
                "number": ["VO-01"],
                "title": ["عزل"],
                "approved": ["yes"],
                "approval_date": ["2027-01-02"],
                "approval_ref": ["خطاب 12"],
                "lines": ["D,عزل مائي Waterproofing,m2,100,300"],
            },
        )
        self.ok(f"/contracts/{self.cid}/materials", dict(STEEL))
        self.ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def ok(self, path, form=None, files=None):
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def claim(self, quantities, period, price_manual, deduction):
        form = {
            "period_from": [period[0]],
            "period_to": [period[1]],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            "price_adjustment_manual": [price_manual],
            "price_adjustment_reason": ["تصحيح مؤشر متفق عليه" if D(price_manual) else ""],
        }
        for code, qty in quantities.items():
            form[f"current_{self.ids[code]}"] = [str(qty)]
        headers = self.ok(f"/contracts/{self.cid}/claims", form)
        claim_id = int(headers["Location"].rsplit("/", 1)[1].split("?")[0])
        self.ok(f"/claims/{claim_id}/submit", {"submitted_date": [period[1]]})
        self.ok(
            f"/claims/{claim_id}/deductions",
            {
                "item_id": [""],
                "qty_deducted": ["0"],
                "amount_deducted": [deduction],
                "reason": ["خصم استشاري متفق عليه"],
            },
        )
        self.ok(f"/claims/{claim_id}/certify", {"certificate_date": [period[1]]})
        return claim_id

    def check_page(self, claim_id, suffix, expected):
        status, _, payload, _ = self.app.handle("GET", f"/claims/{claim_id}{suffix}", {}, None)
        self.assertEqual(status, 200)
        page = payload.decode()
        rows = table_rows(page)
        items = [r for r in rows if len(r) == 11 and r[0] in ("A", "B", "C", "D")]
        self.assertEqual(len(items), 4, rows)
        by_label = {}
        for row in rows:
            for label in (
                "إجمالي البنود — Items total",
                "المواد في الموقع — Materials on site",
                "فروق الأسعار — Price adjustment",
                "فرق تقريب سابق — Previous rounding difference",
                "إجمالي المستخلص — Claim total",
            ):
                if row and row[0].startswith(label) and len(row) == 6:
                    by_label[label] = [money(row[1]), money(row[3]), money(row[5])]
        self.assertTrue(
            {
                "إجمالي البنود — Items total",
                "المواد في الموقع — Materials on site",
                "فروق الأسعار — Price adjustment",
                "إجمالي المستخلص — Claim total",
            }
            <= set(by_label),
            f"printed total lines missing on {suffix or 'page'}: {sorted(by_label)}",
        )
        # Previous price adjustment comes from the certified claims,
        # not the residual: a leftover piastre prints only on the
        # named rounding line, so this sum can fail previously.
        rounding = by_label.get("فرق تقريب سابق — Previous rounding difference", [D("0")] * 3)
        # Sum of printed item lines = printed items total, each column.
        for column, cell in enumerate((6, 8, 10)):
            self.assertEqual(
                sum((money(r[cell]) for r in items), D("0")),
                by_label["إجمالي البنود — Items total"][column],
            )
            # Items + materials + price adjustment = claim total.
            self.assertEqual(
                by_label["إجمالي البنود — Items total"][column]
                + by_label["المواد في الموقع — Materials on site"][column]
                + by_label["فروق الأسعار — Price adjustment"][column]
                + rounding[column],
                by_label["إجمالي المستخلص — Claim total"][column],
            )
        self.assertEqual(by_label["إجمالي البنود — Items total"], expected["items"])
        self.assertEqual(by_label["المواد في الموقع — Materials on site"], expected["materials"])
        self.assertEqual(by_label["فروق الأسعار — Price adjustment"], expected["price"])
        self.assertEqual(by_label["إجمالي المستخلص — Claim total"], expected["gross"])
        # Summary lines sum to the printed gross and net.
        summary = {
            r[0]: money(r[1])
            for r in rows
            if len(r) == 2 and r[1].replace(",", "").replace("-", "").replace(".", "").isdigit()
        }
        gross_before = next(v for k, v in summary.items() if k.startswith("قيمة الأعمال قبل فروق الأسعار"))
        price = next(v for k, v in summary.items() if k.startswith("فروق الأسعار"))
        materials = next(v for k, v in summary.items() if k.startswith("المواد في الموقع"))
        gross = next(v for k, v in summary.items() if "Gross this claim" in k)
        self.assertEqual(gross_before + price + materials, gross)
        self.assertEqual(gross, expected["gross"][1])
        net = next(v for k, v in summary.items() if "NET PAYABLE" in k)
        self.assertEqual(net, expected["net"])

        # The printed deduction lines themselves: each must appear
        # exactly once, printed as a negative amount, and match the
        # hand-computed value -- a correct net beside a wrong or
        # missing printed line must fail here.
        def printed(fragment):
            matches = [v for k, v in summary.items() if fragment in k]
            self.assertEqual(
                len(matches),
                1,
                f"printed line {fragment!r} found {len(matches)} times on {suffix or 'page'}",
            )
            return matches[0]

        retention = -printed("Retention withheld")
        advance = -printed("Advance recovery")
        deduction = -printed("Consultant deductions")
        self.assertEqual(retention, expected["retention"])
        self.assertEqual(advance, expected["advance"])
        self.assertEqual(deduction, expected["deduction"])
        # Every other printed summary adjustment is zero in this
        # scenario, so the equation below is the whole story.
        for fragment in (
            "Retention released",
            "Delay damages",
            "Early-completion bonus",
            "Withholding held",
            "Withholding released",
        ):
            self.assertEqual(printed(fragment), D("0"), fragment)
        self.assertEqual(gross - retention - advance - deduction, net)
        return page

    def check_csv(self, claim_id, expected):
        status, _, payload, _ = self.app.handle("GET", f"/claims/{claim_id}/export.csv", {}, None)
        self.assertEqual(status, 200)
        rows = list(csv.reader(io.StringIO(payload.decode("utf-8-sig"))))
        items = [r for r in rows if len(r) >= 11 and r[0] in ("A", "B", "C", "D")]
        self.assertEqual(len(items), 4)
        totals = {}
        for key in ("items_total", "materials_on_site", "price_adjustment_total", "gross_total"):
            match = [r for r in rows if r and r[0] == key]
            self.assertEqual(len(match), 1, f"CSV line {key} missing")
            totals[key] = [D(match[0][6]), D(match[0][8]), D(match[0][10])]
        rounding_row = [r for r in rows if len(r) >= 11 and r[0] == "previous_rounding_difference"]
        rounding = (
            [D(rounding_row[0][6]), D(rounding_row[0][8]), D(rounding_row[0][10])] if rounding_row else [D("0")] * 3
        )
        for column, cell in enumerate((6, 8, 10)):
            self.assertEqual(sum((D(r[cell]) for r in items), D("0")), totals["items_total"][column])
            self.assertEqual(
                totals["items_total"][column]
                + totals["materials_on_site"][column]
                + totals["price_adjustment_total"][column]
                + rounding[column],
                totals["gross_total"][column],
            )
        self.assertEqual(totals["items_total"], expected["items"])
        self.assertEqual(totals["materials_on_site"], expected["materials"])
        self.assertEqual(totals["price_adjustment_total"], expected["price"])
        self.assertEqual(totals["gross_total"], expected["gross"])
        summary = {r[0]: r[1] for r in rows if len(r) == 2}
        self.assertEqual(D(summary["materials_prev"]), expected["materials"][0])
        self.assertEqual(D(summary["materials_current"]), expected["materials"][1])
        self.assertEqual(D(summary["materials_on_site_cum"]), expected["materials"][2])
        self.assertEqual(
            D(summary["gross_before_adjustment"]) + D(summary["price_adjustment"]) + D(summary["materials_current"]),
            D(summary["gross_current"]),
        )
        self.assertEqual(D(summary["net_current"]), expected["net"])
        # The printed deduction lines themselves, each exactly once
        # and matching the hand-computed value, then gross minus
        # those three printed lines equals the printed net.
        for key in ("gross_current", "retention_withheld", "advance_recovery", "other_deductions", "net_current"):
            self.assertEqual(
                len([r for r in rows if len(r) == 2 and r[0] == key]),
                1,
                f"CSV summary line {key} missing or duplicated",
            )
        retention = D(summary["retention_withheld"])
        advance = D(summary["advance_recovery"])
        deduction = D(summary["other_deductions"])
        self.assertEqual(retention, expected["retention"])
        self.assertEqual(advance, expected["advance"])
        self.assertEqual(deduction, expected["deduction"])
        # Every other printed summary adjustment is zero in this
        # scenario, so the equation below is the whole story.
        for key in (
            "retention_released",
            "ld_this",
            "bonus_this",
            "withholding_withheld",
            "withholding_released",
        ):
            self.assertEqual(D(summary[key]), D("0"), key)
        self.assertEqual(
            D(summary["gross_current"]) - retention - advance - deduction,
            D(summary["net_current"]),
        )

    def test_printed_lines_sum_to_printed_total(self):
        claim1 = self.claim(
            {"A": 10, "B": 20, "C": 10, "D": 10},
            ("2027-01-01", "2027-01-31"),
            "1000",
            "2000",
        )
        expected1 = {
            "items": [D("0.00"), D("43000.00"), D("43000.00")],
            "materials": [D("0.00"), D("153750.00"), D("153750.00")],
            "price": [D("0.00"), D("1000.00"), D("1000.00")],
            "gross": [D("0.00"), D("197750.00"), D("197750.00")],
            "retention": D("9887.50"),
            "advance": D("19775.00"),
            "deduction": D("2000.00"),
            "net": D("166087.50"),
        }
        self.check_page(claim1, "", expected1)
        self.check_page(claim1, "/print", expected1)
        self.check_csv(claim1, expected1)

        # Installation month: the steel leaves the materials position,
        # the line shows the negative current amount.
        row = self.store.list_materials(self.cid)[0]
        self.ok(
            f"/materials/{row['id']}/correct",
            dict(STEEL, installed_qty=["5"], recorded_on=["2027-02-10"], reason=["اتركّب في الشغل"]),
        )
        claim2 = self.claim(
            {"A": 90, "B": 160, "C": 40, "D": 90},
            ("2027-02-01", "2027-02-28"),
            "0",
            "1000",
        )
        expected2 = {
            "items": [D("43000.00"), D("277000.00"), D("320000.00")],
            "materials": [D("153750.00"), D("-153750.00"), D("0.00")],
            "price": [D("1000.00"), D("0.00"), D("1000.00")],
            "gross": [D("197750.00"), D("123250.00"), D("321000.00")],
            "retention": D("6162.50"),
            "advance": D("10225.00"),
            "deduction": D("1000.00"),
            "net": D("105862.50"),
        }
        page2 = self.check_page(claim2, "", expected2)
        self.assertIn("-153,750.00", page2)
        self.check_page(claim2, "/print", expected2)
        self.check_csv(claim2, expected2)

        # The already-certified claim 1 reprints with its materials
        # line after claim 2 moved the position.
        self.check_page(claim1, "", expected1)
        self.check_page(claim1, "/print", expected1)
        self.check_csv(claim1, expected1)


if __name__ == "__main__":
    unittest.main()

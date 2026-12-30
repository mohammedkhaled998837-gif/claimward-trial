"""Money workday audit: printed lines sum to the printed total.

Hand calculation first, empty database, one contract, two months.
BOQ A 100x333.33, B 200x117.17, C 50x2000.01 (contract 156,767.50);
approved VO-01 adds D 100x210.75. Retention 5%, advance 10% of the
contract recovered at 10% of each gross.

Month 1 items: A 10.5x333.33=3,499.965->3,499.97;
B 33.333x117.17=3,905.62761->3,905.63; C 7.777x2000.01=15,554.08;
D 13.33x210.75=2,809.2975->2,809.30; items total 25,768.98.
Steel on site (3.7-1.1)t x 41,000.33 x 75% = 79,950.6435->79,950.64.
Price adjustment +1,234.56. Gross 25,768.98+79,950.64+1,234.56
= 106,954.18. Retention 5% = 5,347.71, advance recovery 10%
= 10,695.42, consultant deduction 2,000.01, net 88,911.04.

Month 2 (steel installed, on site 0): items current
6,666.60+1,171.70+10,000.05+2,107.50 = 19,945.85; materials current
-79,950.64; price adjustment -234.56 (previous 1,234.56, cumulative
1,000.00). Gross current -60,239.35, cumulative 46,714.83.
Retention withheld -3,011.97 and advance recovery -6,023.94 are
printed as positive add-backs; deduction 500.00; net
-60,239.35+3,011.97+6,023.94-500.00 = -51,703.44.

On the page, in print, and in CSV the printed item lines must sum to
the printed items total and items+materials+price must equal the
printed claim total in every column; the CSV summary price
previous/cumulative must agree with the printed price line. After
month 2 and a later variation order, month 1's certified snapshot,
print, and CSV must be unchanged.
"""

import csv
import io
import re
import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App

D = Decimal
CONTRACT = {
    "name": ["Audit Contract"],
    "project": ["Audit"],
    "owner": ["Owner"],
    "consultant": ["Consultant"],
    "currency": ["EGP"],
    "country": ["Egypt"],
    "rule_set": ["World Bank SPD Small Works (Dec 2019)"],
    "contract_amount": ["156767.50"],
    "completion_date": ["31/12/2027"],
    "retention_pct": ["5"],
    "retention_release_mode": ["full_at_final"],
    "advance_kind": ["percent"],
    "advance_value": ["10"],
    "advance_recovery_method": ["percent_of_gross"],
    "advance_recovery_value": ["10"],
    "ld_rate_kind": ["amount_per_day"],
    "ld_rate_value": ["1000"],
    "ld_cap_kind": ["percent"],
    "ld_cap_value": ["10"],
    "ld_cap_basis": ["original"],
    "bonus_rate_kind": ["none"],
    "bonus_rate_value": [""],
    "bonus_cap_kind": ["none"],
    "bonus_cap_value": [""],
    "bonus_cap_basis": [""],
    "rounding_rule": ["line_half_up_2"],
    "defects_liability_months": ["12"],
    "payment_due_days": ["28"],
    "rerate_mode": ["adjustment_decision"],
    "rerate_qty_threshold_pct": ["25"],
    "rerate_value_threshold_pct": ["1"],
    "engineer": ["Engineer"],
    "fiscal_year_start_month": ["7"],
}
BOQ = (
    b"code,description,unit,qty,rate\nA,Excavation,m3,100,333.33\nB,Concrete,m2,200,117.17\nC,Brickwork,m2,50,2000.01\n"
)
STEEL = {
    "reference": ["MAT-1"],
    "name": ["Steel"],
    "boq_code": ["C"],
    "unit": ["t"],
    "delivered_qty": ["3.7"],
    "installed_qty": ["1.1"],
    "unit_value": ["41000.33"],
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


class Workday5810PricePrevTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        headers = self.ok("/contracts", dict(CONTRACT))
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})
        self.ok(
            f"/contracts/{self.cid}/variations",
            {
                "number": ["VO-01"],
                "title": ["Waterproofing"],
                "approved": ["yes"],
                "approval_date": ["2027-01-02"],
                "approval_ref": ["Letter 12"],
                "lines": ["D,Waterproofing,m2,100,210.75"],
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

    def get(self, path):
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, path)
        return payload.decode()

    def claim(self, quantities, period, price, deduction):
        form = {
            "period_from": [period[0]],
            "period_to": [period[1]],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            "price_adjustment_manual": [price],
            "price_adjustment_reason": ["Agreed index correction"],
        }
        for code, qty in quantities.items():
            form[f"current_{self.ids[code]}"] = [qty]
        headers = self.ok(f"/contracts/{self.cid}/claims", form)
        claim_id = int(headers["Location"].rsplit("/", 1)[1].split("?")[0])
        self.ok(f"/claims/{claim_id}/submit", {"submitted_date": [period[1]]})
        self.ok(
            f"/claims/{claim_id}/deductions",
            {
                "item_id": [""],
                "qty_deducted": ["0"],
                "amount_deducted": [deduction],
                "reason": ["Consultant deduction"],
            },
        )
        self.ok(
            f"/claims/{claim_id}/certify",
            {"certificate_date": [period[1]], "confirm_negative_net": ["1"]},
        )
        return claim_id

    def check_page(self, claim_id, suffix, expected):
        rows = table_rows(self.get(f"/claims/{claim_id}{suffix}"))
        items = [r for r in rows if len(r) == 11 and r[0] in ("A", "B", "C", "D")]
        self.assertEqual(len(items), 4, rows)
        totals = {}
        for row in rows:
            if len(row) == 6 and row[0] in (
                "Items total",
                "Materials on site",
                "Price adjustment",
                "Claim total",
            ):
                totals[row[0]] = [money(row[1]), money(row[3]), money(row[5])]
        self.assertEqual(
            set(totals),
            {"Items total", "Materials on site", "Price adjustment", "Claim total"},
        )
        for column, cell in enumerate((6, 8, 10)):
            self.assertEqual(
                sum((money(r[cell]) for r in items), D("0")),
                totals["Items total"][column],
            )
            self.assertEqual(
                totals["Items total"][column]
                + totals["Materials on site"][column]
                + totals["Price adjustment"][column],
                totals["Claim total"][column],
            )
        self.assertEqual(totals["Items total"], expected["items"])
        self.assertEqual(totals["Materials on site"], expected["materials"])
        self.assertEqual(totals["Price adjustment"], expected["price"])
        self.assertEqual(totals["Claim total"], expected["gross"])
        summary = {
            r[0]: money(r[1])
            for r in rows
            if len(r) == 2 and r[1].replace(",", "").replace("-", "").replace(".", "").isdigit()
        }
        self.assertEqual(summary["Gross this claim"], expected["gross"][1])
        self.assertEqual(
            summary["Gross before price adjustment"]
            + summary["Materials on site"]
            + next(v for k, v in summary.items() if k.startswith("Price adjustment")),
            summary["Gross this claim"],
        )
        self.assertEqual(summary["NET PAYABLE THIS CLAIM"], expected["net"])
        self.assertEqual(
            summary["Gross this claim"]
            + next(v for k, v in summary.items() if k.startswith("Retention withheld"))
            + summary["Advance recovery"]
            + summary["Consultant deductions"],
            summary["NET PAYABLE THIS CLAIM"],
        )

    def check_csv(self, claim_id, expected):
        rows = list(csv.reader(io.StringIO(self.get(f"/claims/{claim_id}/export.csv"))))
        items = [r for r in rows if len(r) >= 11 and r[0] in ("A", "B", "C", "D")]
        self.assertEqual(len(items), 4)
        totals = {}
        for key in ("items_total", "materials_on_site", "price_adjustment_total", "gross_total"):
            match = [r for r in rows if r and r[0] == key]
            self.assertEqual(len(match), 1, key)
            totals[key] = [D(match[0][6]), D(match[0][8]), D(match[0][10])]
        for column, cell in enumerate((6, 8, 10)):
            self.assertEqual(sum((D(r[cell]) for r in items), D("0")), totals["items_total"][column])
            self.assertEqual(
                totals["items_total"][column]
                + totals["materials_on_site"][column]
                + totals["price_adjustment_total"][column],
                totals["gross_total"][column],
            )
        self.assertEqual(totals["items_total"], expected["items"])
        self.assertEqual(totals["materials_on_site"], expected["materials"])
        self.assertEqual(totals["price_adjustment_total"], expected["price"])
        self.assertEqual(totals["gross_total"], expected["gross"])
        summary = {r[0]: r[1] for r in rows if len(r) == 2}
        # The summary price previous/cumulative must agree with the
        # printed price line above, not restart from zero.
        self.assertEqual(D(summary["price_adjustment_prev"]), expected["price"][0])
        self.assertEqual(D(summary["price_adjustment"]), expected["price"][1])
        self.assertEqual(D(summary["price_adjustment_cum"]), expected["price"][2])
        self.assertEqual(D(summary["materials_prev"]), expected["materials"][0])
        self.assertEqual(D(summary["materials_current"]), expected["materials"][1])
        self.assertEqual(D(summary["materials_on_site_cum"]), expected["materials"][2])
        self.assertEqual(D(summary["gross_current"]), expected["gross"][1])
        self.assertEqual(D(summary["net_current"]), expected["net"])
        self.assertEqual(
            D(summary["gross_current"])
            - D(summary["retention_withheld"])
            - D(summary["advance_recovery"])
            - D(summary["other_deductions"]),
            D(summary["net_current"]),
        )

    def test_printed_lines_sum_and_snapshot_unchanged(self):
        claim1 = self.claim(
            {"A": "10.5", "B": "33.333", "C": "7.777", "D": "13.33"},
            ("2027-01-01", "2027-01-31"),
            "1234.56",
            "2000.01",
        )
        expected1 = {
            "items": [D("0.00"), D("25768.98"), D("25768.98")],
            "materials": [D("0.00"), D("79950.64"), D("79950.64")],
            "price": [D("0.00"), D("1234.56"), D("1234.56")],
            "gross": [D("0.00"), D("106954.18"), D("106954.18")],
            "net": D("88911.04"),
        }
        self.check_page(claim1, "", expected1)
        self.check_page(claim1, "/print", expected1)
        self.check_csv(claim1, expected1)
        snapshot_before = self.store.get_claim(claim1)["certified_snapshot_json"]
        print_before = self.get(f"/claims/{claim1}/print")
        csv_before = self.get(f"/claims/{claim1}/export.csv")

        row = self.store.list_materials(self.cid)[0]
        self.ok(
            f"/materials/{row['id']}/correct",
            dict(
                STEEL,
                installed_qty=["3.7"],
                recorded_on=["2027-02-10"],
                reason=["Installed"],
            ),
        )
        claim2 = self.claim(
            {"A": "20", "B": "10", "C": "5", "D": "10"},
            ("2027-02-01", "2027-02-28"),
            "-234.56",
            "500",
        )
        expected2 = {
            "items": [D("25768.98"), D("19945.85"), D("45714.83")],
            "materials": [D("79950.64"), D("-79950.64"), D("0.00")],
            "price": [D("1234.56"), D("-234.56"), D("1000.00")],
            "gross": [D("106954.18"), D("-60239.35"), D("46714.83")],
            "net": D("-51703.44"),
        }
        self.check_page(claim2, "", expected2)
        self.check_page(claim2, "/print", expected2)
        self.check_csv(claim2, expected2)

        # A later approved variation must not move the certified month.
        self.ok(
            f"/contracts/{self.cid}/variations",
            {
                "number": ["VO-02"],
                "title": ["Extra"],
                "approved": ["yes"],
                "approval_date": ["2027-03-02"],
                "approval_ref": ["Letter 13"],
                "lines": ["E,Extra work,m2,10,999.99"],
            },
        )
        self.assertEqual(self.store.get_claim(claim1)["certified_snapshot_json"], snapshot_before)
        self.assertEqual(self.get(f"/claims/{claim1}/print"), print_before)
        self.assertEqual(self.get(f"/claims/{claim1}/export.csv"), csv_before)


if __name__ == "__main__":
    unittest.main()

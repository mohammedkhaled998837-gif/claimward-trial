"""Quarterly/annual report: a correction lands in its own quarter.

Hand calculation (fiscal year starts January, retention 0, advance 0,
item A at 1,000): August A10 = 10,000; September current A20 = 20,000; Q3 = 30,000.00. September corrected to current
A15 = 15,000 with certificate 5 Nov is -5,000 in Q4, then to
current A22 = 22,000 with certificate 4 Dec is +7,000 in
Q4; Q4 = +2,000.00 and the year = 32,000.00. The closed Q3 must not
change. Across the year end: December A20 = 20,000 in 2027; A15
certificate 5 Feb 2028 is -5,000 and A22 certificate 4 Mar 2028 is
+7,000, so 2028 Q1 and annual read +2,000.00 and 2027 stays 20,000.00.
"""

import re
import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

BOQ = b"code,description,unit,qty,rate\nA,works,lot,200,1000\n"


class ReportClosedQuarter6097Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def build(self):
        form = dict(
            CONTRACT_FORM,
            fiscal_year_start_month=["1"],
            contract_amount=["200000"],
            retention_pct=["0"],
            advance_kind=["amount"],
            advance_value=["0"],
            advance_recovery_method=["manual"],
            advance_recovery_value=[""],
            ld_rate_kind=["none"],
            ld_rate_value=[""],
            ld_cap_kind=["none"],
            ld_cap_value=[""],
        )
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("b.csv", BOQ)}
        )
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.assertEqual(self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})[0], 303)
        items = {i["code"]: i["id"] for i in self.store.list_items(cid)}
        return cid, items

    def claim(self, cid, items, qty, period, submit, cert):
        form = {
            "period_from": [period[0]],
            "period_to": [period[1]],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{items['A']}": [str(qty)],
        }
        status, _, payload, headers = self.post(f"/contracts/{cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.assertEqual(self.post(f"/claims/{claim_id}/submit", {"submitted_date": [submit]})[0], 303)
        status, _, payload, _ = self.post(
            f"/claims/{claim_id}/certify", {"certificate_date": [cert], "confirm_overpaid": ["1"]}
        )
        self.assertEqual(status, 303, payload.decode())
        return claim_id

    def supersede(self, items, claim_id, qty, submit, cert):
        status, _, payload, headers = self.post(f"/claims/{claim_id}/supersede")
        self.assertEqual(status, 303, payload.decode())
        corrected = int(headers["Location"].rsplit("/", 1)[1].split("?")[0])
        form = {
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{items['A']}": [str(qty)],
        }
        status, _, payload, _ = self.post(f"/claims/{corrected}/quantities", form)
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.post(f"/claims/{corrected}/submit", {"submitted_date": [submit]})[0], 303)
        status, _, payload, _ = self.post(
            f"/claims/{corrected}/certify", {"certificate_date": [cert], "confirm_overpaid": ["1"]}
        )
        self.assertEqual(status, 303, payload.decode())
        return corrected

    def report(self, fy, period):
        status, _, payload, _ = self.app.handle("GET", f"/report?fy={fy}&period={period}", {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def net_total(self, text):
        match = re.search(r"Total \([^)]*\)</td>(.*?)</tr>", text, re.S)
        self.assertIsNotNone(match, text)
        cells = re.findall(r"<td class='num'>([^<]+)</td>", match.group(1))
        self.assertEqual(len(cells), 4, cells)
        return cells[-1]

    def test_correction_lands_in_its_own_quarter(self):
        cid, items = self.build()
        self.claim(cid, items, 10, ("2027-08-01", "2027-08-31"), "2027-08-31", "2027-09-05")
        september = self.claim(cid, items, 20, ("2027-09-01", "2027-09-30"), "2027-09-30", "2027-10-05")
        self.assertEqual(self.net_total(self.report(2027, "q3")), "30,000.00")
        corrected = self.supersede(items, september, 15, "2027-11-01", "2027-11-05")
        self.supersede(items, corrected, 22, "2027-12-01", "2027-12-04")

        q3 = self.report(2027, "q3")
        self.assertEqual(self.net_total(q3), "30,000.00")
        self.assertIn("10,000.00", q3)
        self.assertIn("20,000.00", q3)
        self.assertNotIn("22,000.00", q3)

        q4 = self.report(2027, "q4")
        self.assertEqual(self.net_total(q4), "2,000.00")
        self.assertIn("-5,000.00", q4)
        self.assertIn("7,000.00", q4)

        annual = self.report(2027, "annual")
        self.assertEqual(self.net_total(annual), "32,000.00")
        months = self.store.certified_net_by_month(cid)
        self.assertEqual(
            months,
            {
                "2027-08": Decimal("10000.00"),
                "2027-09": Decimal("20000.00"),
                "2027-11": Decimal("-5000.00"),
                "2027-12": Decimal("7000.00"),
            },
        )

    def test_correction_crosses_year_end(self):
        cid, items = self.build()
        december = self.claim(cid, items, 20, ("2027-12-01", "2027-12-31"), "2027-12-31", "2028-01-05")
        corrected = self.supersede(items, december, 15, "2028-02-01", "2028-02-05")
        self.supersede(items, corrected, 22, "2028-03-01", "2028-03-04")

        self.assertEqual(self.net_total(self.report(2027, "q4")), "20,000.00")
        self.assertEqual(self.net_total(self.report(2027, "annual")), "20,000.00")
        q1 = self.report(2028, "q1")
        self.assertEqual(self.net_total(q1), "2,000.00")
        self.assertIn("-5,000.00", q1)
        self.assertIn("7,000.00", q1)
        self.assertEqual(self.net_total(self.report(2028, "annual")), "2,000.00")


if __name__ == "__main__":
    unittest.main()

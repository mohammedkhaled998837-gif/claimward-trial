"""Cases 8-10 hand calculations.

8: March claim A 1x1000 + B 1x500 = 1500 certified. April corrected
version A 0.8x1000 + B 0 = 800. March stays 1500, April shows the
-700 correction (-200 and -500), cumulative 800; April opening
1500 = March closing.
9: original net 100,000 certified 2027-01-01 due 2027-01-29,
corrected to 150,000 certified 2027-03-01, paid 2027-04-28 at 12%
actual/365. Unchanged 100,000 keeps its date: 89 days,
100000x12%x89/365 = 2,926.03. Increase 50,000 named GCC 45.2:
1,463.01. Total 4,389.04. (Before fix the unchanged part was
charged only 30 days = 986.30, its age reset by the correction.)
10: certified 1000 due 2027-03-01 unpaid still overdue 9 days at
2027-03-10 and 40 days at 2027-04-10 in aging, until paid.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

BOQ = b"code,description,unit,qty,rate\nA,works,lot,200,1000\nB,works2,lot,200,500\n"


class Cases810Test(unittest.TestCase):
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
            interest_enabled=["yes"],
            interest_rate_pct=["12"],
            interest_day_count=["actual/365"],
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

    def claim(self, cid, items, qtys, period, submit, cert):
        form = {
            "period_from": [period[0]],
            "period_to": [period[1]],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
        }
        for code in items:
            form[f"current_{items[code]}"] = [str(qtys.get(code, 0))]
        status, _, payload, headers = self.post(f"/contracts/{cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.assertEqual(self.post(f"/claims/{claim_id}/submit", {"submitted_date": [submit]})[0], 303)
        status, _, payload, _ = self.post(
            f"/claims/{claim_id}/certify", {"certificate_date": [cert], "confirm_overpaid": ["1"]}
        )
        self.assertEqual(status, 303, payload.decode())
        return claim_id

    def supersede(self, items, claim_id, qtys, submit, cert):
        status, _, payload, headers = self.post(f"/claims/{claim_id}/supersede")
        self.assertEqual(status, 303, payload.decode())
        corrected = int(headers["Location"].rsplit("/", 1)[1].split("?")[0])
        form = {"delay_days": ["0"], "retention_release": ["0"], "advance_recovery": ["0"], "is_final": ["no"]}
        for code in items:
            form[f"current_{items[code]}"] = [str(qtys.get(code, 0))]
        status, _, payload, _ = self.post(f"/claims/{corrected}/quantities", form)
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.post(f"/claims/{corrected}/submit", {"submitted_date": [submit]})[0], 303)
        status, _, payload, _ = self.post(
            f"/claims/{corrected}/certify", {"certificate_date": [cert], "confirm_overpaid": ["1"]}
        )
        self.assertEqual(status, 303, payload.decode())
        return corrected

    def test_case8_correction_after_month_end(self):
        cid, items = self.build()
        claim1 = self.claim(cid, items, {"A": 1, "B": 1}, ("2027-03-01", "2027-03-31"), "2027-03-31", "2027-04-01")
        self.assertEqual(self.store.certified_net_by_month(cid), {"2027-03": Decimal("1500.00")})
        self.supersede(items, claim1, {"A": "0.8", "B": 0}, "2027-04-14", "2027-04-15")
        months = self.store.certified_net_by_month(cid)
        self.assertEqual(months, {"2027-03": Decimal("1500.00"), "2027-04": Decimal("-700.00")})
        self.assertEqual(sum(months.values()), Decimal("800.00"))

    def test_case9_unchanged_part_keeps_its_date(self):
        cid, items = self.build()
        claim1 = self.claim(cid, items, {"A": 100}, ("2026-12-01", "2026-12-31"), "2026-12-31", "2027-01-01")
        corrected = self.supersede(items, claim1, {"A": 150}, "2027-02-25", "2027-03-01")
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/payments",
            {
                "reference": ["PAY6027"],
                "date_paid": ["2027-04-28"],
                "amount": ["150000"],
                f"alloc_{corrected}": ["150000"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{cid}")
        text = payload.decode()
        self.assertIn("2,926.03", text)
        self.assertIn("1,463.01", text)
        self.assertIn("4,389.04", text)

    def test_case10_overdue_stays_until_outcome(self):
        cid, items = self.build()
        self.claim(cid, items, {"A": 1}, ("2027-01-01", "2027-01-31"), "2027-01-31", "2027-02-01")
        for as_of, days in (("2027-03-10", 9), ("2027-04-10", 40)):
            rows = self.store.receivables_aging(cid, as_of, [30, 60, 90])["rows"]
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["days_overdue"], days)
            self.assertEqual(rows[0]["outstanding"], Decimal("1000.00"))


if __name__ == "__main__":
    unittest.main()

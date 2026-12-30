"""Supersede refusal names the working route; reversal needs a date.

Hand calculation (item A at 100, no retention/advance/LD, fiscal
year starts January): September cumulative 50 = 5,000.00 in Q3.
October current 50 (cumulative 100) = 5,000.00 in Q4. September
cannot be superseded while October stands, and superseding October
first only moves the same refusal to September, so the message must
name the route that works: a negative quantity in the next claim
with a written reason. November current -20 (cumulative 80) =
-2,000.00; Q4 = 5,000.00 - 2,000.00 = 3,000.00 and Q3 stays
5,000.00. A payment reversal posted without its date is refused
and nothing changes; with the date it records on that date.
"""

import re
import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

BOQ = b"code,description,unit,qty,rate\nA,works,lot,200,100\n"


class ReworkMessage6110Test(unittest.TestCase):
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
            contract_amount=["20000"],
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

    def claim(self, cid, items, qty, period, submit, cert, reason=""):
        form = {
            "period_from": [period[0]],
            "period_to": [period[1]],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{items['A']}": [str(qty)],
        }
        if reason:
            form["correction_reason"] = [reason]
        status, _, payload, headers = self.post(f"/contracts/{cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.assertEqual(self.post(f"/claims/{claim_id}/submit", {"submitted_date": [submit]})[0], 303)
        status, _, payload, _ = self.post(
            f"/claims/{claim_id}/certify",
            {"certificate_date": [cert], "confirm_overpaid": ["1"], "confirm_negative_net": ["1"]},
        )
        self.assertEqual(status, 303, payload.decode())
        return claim_id

    def quarter_total(self, period):
        status, _, payload, _ = self.app.handle("GET", f"/report?fy=2026&period={period}", {}, None)
        self.assertEqual(status, 200, payload.decode())
        match = re.search(r"Total \([^)]*\)</td>(.*?)</tr>", payload.decode(), re.S)
        self.assertIsNotNone(match, payload.decode())
        cells = re.findall(r"<td class='num'>([^<]+)</td>", match.group(1))
        return cells[-1]

    def test_refusal_names_negative_quantity_route(self):
        cid, items = self.build()
        september = self.claim(cid, items, 50, ("2026-09-01", "2026-09-30"), "2026-09-30", "2026-10-07")
        self.claim(cid, items, 50, ("2026-10-01", "2026-10-31"), "2026-10-31", "2026-11-07")
        self.assertEqual(self.quarter_total("q3"), "5,000.00")

        status, _, payload, _ = self.post(f"/claims/{september}/supersede")
        self.assertEqual(status, 400, payload.decode())
        text = payload.decode()
        self.assertIn("negative quantity", text)
        self.assertIn("next claim", text)
        self.assertIn("written reason", text)
        self.assertNotIn("supersede it first", text)

        november = self.claim(
            cid,
            items,
            -20,
            ("2026-11-01", "2026-11-30"),
            "2026-11-30",
            "2026-12-07",
            reason="September quantity overstated by 20",
        )
        status, _, payload, _ = self.app.handle("GET", f"/claims/{november}", {}, None)
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("-2,000.00", payload.decode())
        self.assertEqual(self.quarter_total("q4"), "3,000.00")
        self.assertEqual(self.quarter_total("q3"), "5,000.00")

    def test_reversal_without_date_refused(self):
        cid, items = self.build()
        september = self.claim(cid, items, 50, ("2026-09-01", "2026-09-30"), "2026-09-30", "2026-10-07")
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/payments",
            {
                "reference": ["PAY-6110"],
                "date_paid": ["2026-10-20"],
                "amount": ["5000"],
                f"alloc_{september}": ["5000"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        payment_id = self.store.list_payments(cid)[0]["id"]

        status, _, payload, _ = self.post(
            f"/contracts/{cid}/payments/{payment_id}/reverse", {"reason": ["bank returned"]}
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("reverse date is required", payload.decode())
        self.assertFalse(self.store.list_payments(cid)[0]["reversed"])

        status, _, payload, _ = self.post(
            f"/contracts/{cid}/payments/{payment_id}/reverse",
            {"reason": ["bank returned"], "reversed_on": ["2026-11-10"]},
        )
        self.assertEqual(status, 303, payload.decode())
        payment = self.store.list_payments(cid)[0]
        self.assertTrue(payment["reversed"])
        self.assertEqual(payment["reversed_on"], "2026-11-10")


if __name__ == "__main__":
    unittest.main()

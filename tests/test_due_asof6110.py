"""Frozen due days and portfolio as_of (items 1 and 4).

Hand figures: net 9,000 certified 2026-09-05 with due days 30 is
due 2026-10-05; after settings become 60 every place still says
2026-10-05, 76 days overdue on 2026-12-20 (not 46 from
2026-11-04), and paying 2026-10-20 is 15 days late:
9000 x 12% x 15/365 = 44.38. Sub net 9,000 certified 2027-02-01
with due_days 7 is due 2027-02-08 even after the subcontract
becomes 30 days. Portfolio as_of 2026-10-31 does not see a
2026-11-10 payment; a correction certified 2026-12-04 and a
reversal dated 2026-12-10 do not rewrite October or November.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

D = Decimal


class DueAsofTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def build(self, **over):
        form = dict(
            CONTRACT_FORM,
            contract_amount=["1000000"],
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
            price_adjustment_basis=["off"],
            price_fixed_a=[""],
            price_retention_base=[""],
            price_inputs=[""],
            payment_due_days=["30"],
        )
        form.update(over)
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        cid = int(headers["Location"].rsplit("/", 1)[1])
        boq = b"code,description,unit,qty,rate\nA,works,lot,200,1000\n"
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("b.csv", boq)}
        )
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.assertEqual(self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})[0], 303)
        return cid, self.store.list_items(cid)[0], form

    def claim(self, cid, item, qty, cert, period):
        form = {
            "period_from": [period[0]],
            "period_to": [period[1]],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{item['id']}": [str(qty)],
        }
        status, _, payload, headers = self.post(f"/contracts/{cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.assertEqual(self.post(f"/claims/{claim_id}/submit", {"submitted_date": [period[1]]})[0], 303)
        status, _, payload, _ = self.post(
            f"/claims/{claim_id}/certify", {"certificate_date": [cert], "confirm_overpaid": ["1"]}
        )
        self.assertEqual(status, 303, payload.decode())
        return claim_id

    def supersede(self, item, claim_id, qty, submit, cert):
        status, _, payload, headers = self.post(f"/claims/{claim_id}/supersede")
        self.assertEqual(status, 303, payload.decode())
        corrected = int(headers["Location"].rsplit("/", 1)[1].split("?")[0])
        form = {
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{item['id']}": [str(qty)],
        }
        status, _, payload, _ = self.post(f"/claims/{corrected}/quantities", form)
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.post(f"/claims/{corrected}/submit", {"submitted_date": [submit]})[0], 303)
        status, _, payload, _ = self.post(
            f"/claims/{corrected}/certify", {"certificate_date": [cert], "confirm_overpaid": ["1"]}
        )
        self.assertEqual(status, 303, payload.decode())
        return corrected

    def pay(self, cid, claim_id, reference, date_paid, amount):
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/payments",
            {
                "reference": [reference],
                "date_paid": [date_paid],
                "amount": [amount],
                f"alloc_{claim_id}": [amount],
            },
        )
        self.assertEqual(status, 303, payload.decode())

    def row(self, as_of):
        return self.store.portfolio(as_of)["contracts"][0]

    def test_due_days_frozen_everywhere(self):
        cid, item, form = self.build()
        claim_id = self.claim(cid, item, 9, "2026-09-05", ("2026-08-01", "2026-08-31"))
        changed = dict(form, payment_due_days=["60"])
        changed["confirm_settings_history_change"] = ["1"]
        changed["confirm_currency_change"] = ["1"]
        status, _, payload, _ = self.post(f"/contracts/{cid}/settings", changed)
        self.assertEqual(status, 200, payload.decode())

        row = self.row("2026-12-20")
        self.assertEqual(row["tranches"][0]["due_date"], "2026-10-05")
        self.assertEqual(row["tranches"][0]["days_overdue"], 76)
        self.assertEqual(row["overdue"], D("9000.00"))
        aging = self.store.receivables_aging(cid, "2026-12-20", [30, 60, 90])
        self.assertEqual(aging["rows"][0]["due_date"], "2026-10-05")
        self.assertEqual(aging["rows"][0]["days_overdue"], 76)
        self.assertEqual(aging["rows"][0]["bucket"], "61-90")
        for path in (f"/claims/{claim_id}", f"/claims/{claim_id}/print"):
            status, _, payload, _ = self.app.handle("GET", path)
            self.assertEqual(status, 200, payload.decode())
            self.assertIn("Payment due date: 2026-10-05", payload.decode())
            self.assertNotIn("2026-11-04", payload.decode())

        self.pay(cid, claim_id, "PAY-6110", "2026-10-20", "9000")
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{cid}")
        text = payload.decode()
        self.assertIn("due 2026-10-05", text)
        self.assertIn("15 days late, interest 44.38", text)

    def test_portfolio_as_of_ignores_later_payment(self):
        cid, item, _ = self.build()
        claim_id = self.claim(cid, item, 10, "2026-09-05", ("2026-08-01", "2026-08-31"))
        self.pay(cid, claim_id, "PAY-6110B", "2026-11-10", "10000")

        october = self.row("2026-10-31")
        self.assertEqual(october["paid"], D("0"))
        self.assertEqual(october["net_payable"], D("10000.00"))
        self.assertEqual(october["outstanding"], D("10000.00"))
        self.assertEqual(october["overdue"], D("10000.00"))
        self.assertEqual(october["tranches"][0]["allocated"], D("0"))
        self.assertEqual(october["tranches"][0]["days_overdue"], 26)
        aging = self.store.receivables_aging(cid, "2026-10-31", [30, 60, 90])
        self.assertEqual(aging["total_outstanding"], D("10000.00"))
        self.assertEqual(aging["paid_tranches"], 0)

        november = self.row("2026-11-30")
        self.assertEqual(november["paid"], D("10000.00"))
        self.assertEqual(november["outstanding"], D("0.00"))

    def test_portfolio_as_of_version_and_reversal(self):
        cid, item, _ = self.build()
        claim_id = self.claim(cid, item, 20, "2026-10-07", ("2026-09-01", "2026-09-30"))
        self.pay(cid, claim_id, "PAY-6110C", "2026-11-10", "20000")
        self.supersede(item, claim_id, 15, "2026-12-03", "2026-12-04")
        payment_id = self.store.list_payments(cid)[0]["id"]
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/payments/{payment_id}/reverse",
            {"reason": ["bank returned"], "reversed_on": ["2026-12-10"]},
        )
        self.assertEqual(status, 303, payload.decode())

        october = self.row("2026-10-31")
        self.assertEqual(
            (october["net_payable"], october["paid"], october["outstanding"]), (D("20000.00"), D("0"), D("20000.00"))
        )
        november = self.row("2026-11-30")
        self.assertEqual(
            (november["net_payable"], november["paid"], november["outstanding"]),
            (D("20000.00"), D("20000.00"), D("0.00")),
        )
        december5 = self.row("2026-12-05")
        self.assertEqual(december5["net_payable"], D("15000.00"))
        self.assertEqual(december5["paid"], D("20000.00"))
        self.assertEqual(december5["outstanding"], D("-5000.00"))
        self.assertEqual(december5["employer_credit"], D("5000.00"))
        december20 = self.row("2026-12-20")
        self.assertEqual((december20["paid"], december20["outstanding"]), (D("0"), D("15000.00")))

    def test_sub_due_days_frozen_with_terms(self):
        cid, _item, _ = self.build()
        sub_form = {
            "code": ["SUB-6110"],
            "name_ar": ["مقاول باطن"],
            "name_en": ["SUB-6110"],
            "scope_ar": ["نطاق"],
            "scope_en": ["scope"],
            "currency": ["EGP"],
            "due_rule": ["after_certification"],
            "due_days": ["7"],
            "retention_pct": ["5"],
            "retention_release": ["none"],
            "advance_amount": ["0.00"],
            "advance_recovery_pct": ["0"],
            "rounding_rule": ["line_half_up_2"],
            "interest_basis": ["Not agreed"],
            "delay_damages": ["None"],
            "tax_withholding": ["5%"],
            "stated_price": ["200000"],
            "completion_date": ["2027-12-31"],
            "defects_end_date": ["2028-12-31"],
            "negative_net_rule": ["carry_forward_excess"],
            "overpayment_rule": ["offset_next_claim"],
            "tax_pct": ["5"],
            "delay_damages_amount": ["0"],
        }
        status, _, payload, headers = self.post(f"/contracts/{cid}/subcontractors", sub_form)
        self.assertEqual(status, 303, payload.decode())
        sub_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/subcontractors/{sub_id}/items",
            {
                "code": ["S-01"],
                "description_ar": ["بند"],
                "description_en": ["S-01"],
                "unit": ["lot"],
                "contract_qty": ["200"],
                "rate": ["1000"],
                "main_item_code": ["A"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, headers = self.post(
            f"/subcontractors/{sub_id}/claims", {"period_from": ["2027-01-01"], "period_to": ["2027-01-31"]}
        )
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        sub_item = self.store.list_sub_items(sub_id)[0]
        status, _, payload, _ = self.post(
            f"/subclaims/{claim_id}/quantities", {f"qty_{sub_item['id']}": ["10"], f"sheet_{sub_item['id']}": ["MS-1"]}
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.post(f"/subclaims/{claim_id}/submit", {})[0], 303)
        status, _, payload, _ = self.post(
            f"/subclaims/{claim_id}/certify",
            {
                "certified_date": ["2027-02-01"],
                "main_received_date": [""],
                "certifier": ["engineer"],
                "confirm_over_allocation": ["1"],
                "over_allocation_reason": ["6110"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        # Subcontract terms amended after certification.
        self.store.conn.execute("UPDATE subcontracts SET due_days='30' WHERE id=?", (sub_id,))
        self.store.conn.commit()

        status, _, payload, _ = self.app.handle("GET", f"/subclaims/{claim_id}/statement.csv")
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("due_days,7", payload.decode())
        self.assertIn("due_date,2027-02-08", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/subclaims/{claim_id}")
        self.assertIn("Due date: 2027-02-08", payload.decode())
        totals = self.store.subcontractor_totals(cid, "2027-02-20")
        self.assertEqual(totals["overdue"], D("9000.00"))


if __name__ == "__main__":
    unittest.main()

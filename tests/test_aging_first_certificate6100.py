"""Aging, portfolio and payment date keep the first certificate.

Hand calculation (payment_due_days 28, no retention/advance/LD):
September claim A 20 x 1000 = 20,000, certificate 2026-10-07,
due 2026-11-04. Corrected to 15,000 (certificate 2026-11-05),
then to 22,000 (certificate 2026-12-04). A real payment dated
2026-11-10 for 20,000 recorded after the corrections leaves
2,000 open; as of 2026-12-20 it is 46 days overdue (from
2026-11-04), bucket 31-60. A payment dated 2026-10-06 is before
the first certificate and is refused naming 2026-10-07.
Reversing the 20,000 payment takes a date: 2026-11-09 (before
the payment) and a future date are refused; 2026-12-10 records
and receipts read Nov +20,000, Dec -20,000.
Down correction after full payment: 20,000 paid, corrected to
15,000, is an employer credit of 5,000, never not-yet-due -5,000.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_cases8_10_6027 import BOQ
from tests.test_web_day import CONTRACT_FORM

D = Decimal


class AgingFirstCertificateTest(unittest.TestCase):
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

    def corrected_chain(self):
        cid, items = self.build()
        claim = self.claim(cid, items, {"A": 20}, ("2026-09-01", "2026-09-30"), "2026-09-30", "2026-10-07")
        claim = self.supersede(items, claim, {"A": 15}, "2026-11-04", "2026-11-05")
        claim = self.supersede(items, claim, {"A": 22}, "2026-12-03", "2026-12-04")
        return cid, claim

    def pay(self, cid, claim, reference, date_paid, amount):
        return self.post(
            f"/contracts/{cid}/payments",
            {
                "reference": [reference],
                "date_paid": [date_paid],
                "amount": [amount],
                f"alloc_{claim}": [amount],
            },
        )

    def test_open_2000_ages_46_days_from_first_certificate(self):
        cid, claim = self.corrected_chain()
        # C: the real 10 November payment, recorded after the
        # 4 December correction certificate, must record.
        status, _, payload, _ = self.pay(cid, claim, "PAY-6100", "2026-11-10", "20000")
        self.assertEqual(status, 303, payload.decode())
        # Before the first certificate still refused, naming it.
        status, _, payload, _ = self.pay(cid, claim, "PAY-EARLY", "2026-10-06", "100")
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("2026-10-07", payload.decode())
        self.assertEqual(len(self.store.list_payments(cid)), 1)

        aging = self.store.receivables_aging(cid, "2026-12-20", [30, 60, 90])
        buckets = {b["label"]: (b["claims"], b["amount"]) for b in aging["buckets"]}
        self.assertEqual(buckets["31-60"], (1, D("2000.00")))
        self.assertEqual(buckets["not_yet_due"], (0, D("0")))
        self.assertEqual(aging["total_outstanding"], D("2000.00"))
        row = aging["rows"][0]
        self.assertEqual(row["due_date"], "2026-11-04")
        self.assertEqual(row["days_overdue"], 46)

        portfolio = self.store.portfolio("2026-12-20")
        contract_row = portfolio["contracts"][0]
        self.assertEqual(contract_row["overdue"], D("2000.00"))
        self.assertEqual(contract_row["not_yet_due"], D("0"))
        self.assertEqual(contract_row["outstanding"], D("2000.00"))
        tranche = contract_row["tranches"][0]
        self.assertEqual(tranche["due_date"], "2026-11-04")
        self.assertEqual(tranche["days_overdue"], 46)
        self.assertEqual(tranche["status"], "overdue")

        status, _, payload, _ = self.app.handle("GET", f"/contracts/{cid}/aging?as_of=2026-12-20&edges=30,60,90")
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("31-60 days overdue", payload.decode())
        self.assertIn("2,000.00", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{cid}/aging.csv?as_of=2026-12-20&edges=30,60,90")
        self.assertIn("31-60,1,2000.00", payload.decode())
        # The claim page itself shows the same due date.
        status, _, payload, _ = self.app.handle("GET", f"/claims/{claim}")
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("Payment due date: 2026-11-04", payload.decode())

    def test_reverse_payment_takes_a_date(self):
        cid, claim = self.corrected_chain()
        status, _, payload, _ = self.pay(cid, claim, "PAY-6100", "2026-11-10", "20000")
        self.assertEqual(status, 303, payload.decode())
        payment_id = self.store.list_payments(cid)[0]["id"]
        for bad_date in ("2026-11-09", "2031-01-01", "2026-W01-1"):
            status, _, payload, _ = self.post(
                f"/contracts/{cid}/payments/{payment_id}/reverse",
                {"reason": ["bank returned"], "reversed_on": [bad_date]},
            )
            self.assertEqual(status, 400, (bad_date, payload.decode()))
            self.assertFalse(self.store.list_payments(cid)[0]["reversed"])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/payments/{payment_id}/reverse",
            {"reason": ["bank returned"], "reversed_on": ["2026-12-10"]},
        )
        self.assertEqual(status, 303, payload.decode())
        payment = self.store.list_payments(cid)[0]
        self.assertTrue(payment["reversed"])
        self.assertEqual(payment["reversed_on"], "2026-12-10")
        self.assertEqual(
            self.store.receipts_by_month(cid),
            {"2026-11": D("20000.00"), "2026-12": D("-20000.00")},
        )

    def test_down_correction_overpayment_is_employer_credit(self):
        cid, items = self.build()
        claim = self.claim(cid, items, {"A": 20}, ("2026-09-01", "2026-09-30"), "2026-09-30", "2026-10-07")
        status, _, payload, _ = self.pay(cid, claim, "PAY-6100", "2026-11-10", "20000")
        self.assertEqual(status, 303, payload.decode())
        self.supersede(items, claim, {"A": 15}, "2026-12-03", "2026-12-04")

        portfolio = self.store.portfolio("2026-12-20")
        contract_row = portfolio["contracts"][0]
        self.assertEqual(contract_row["outstanding"], D("-5000.00"))
        self.assertEqual(contract_row["not_yet_due"], D("0"))
        self.assertEqual(contract_row["employer_credit"], D("5000.00"))
        self.assertEqual(contract_row["tranches"][0]["status"], "employer_credit")

        aging = self.store.receivables_aging(cid, "2026-12-20", [30, 60, 90])
        self.assertEqual(aging["employer_credit"], D("5000.00"))
        self.assertEqual(aging["total_outstanding"], D("0"))
        buckets = {b["label"]: b["amount"] for b in aging["buckets"]}
        self.assertEqual(buckets["not_yet_due"], D("0"))

        status, _, payload, _ = self.app.handle("GET", "/portfolio?as_of=2026-12-20")
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("Employer credit", payload.decode())
        self.assertIn("5,000.00", payload.decode())
        # Overdue 0, not yet due 0, employer credit 5,000: the
        # -5,000 outstanding is never the not-yet-due figure.
        self.assertIn(
            "<td class='num'>-5,000.00</td><td class='num'>0.00</td>"
            "<td class='num'>0.00</td><td class='num'>5,000.00</td>",
            payload.decode(),
        )


if __name__ == "__main__":
    unittest.main()

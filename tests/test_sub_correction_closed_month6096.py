"""Sub-claim correction after month close: closed month, age, old payment.

Hand figures (rate 100, retention/advance 0, due certification + 7d):
Aug qty100 = 10,000 certified 2026-09-05, paid 10,000 on 2026-09-10.
Sep qty200 = 20,000 certified 2026-10-28, due 2026-11-04.
Sep corrected qty150 = 15,000 certificate 2026-11-05 (-5,000 November),
then qty220 = 22,000 certificate 2026-12-04 (+7,000 December).
Real payment 20,000 paid 2026-11-10, recorded after 2026-12-04.

Totals as_of 2026-10-31 read after both corrections: net 30,000,
paid 10,000, outstanding 20,000 (closed month unchanged).
as_of 2026-11-30: net 25,000, paid 30,000, outstanding -5,000,
overpaid 5,000. as_of 2026-12-20: net 32,000, paid 30,000,
outstanding 2,000, and that 2,000 is 46 days past due 2026-11-04,
so overdue 2,000; the 2026-12-04 correction must not reset the due
date. The 2026-11-10 payment is accepted (first certificate
2026-10-28); a payment dated 2026-10-27 is still refused.
"""

import unittest
from decimal import Decimal

from tests.test_overpayment import OverpaymentTest

D = Decimal


class SubCorrectionClosedMonthTest(unittest.TestCase):
    def setUp(self):
        self.h = OverpaymentTest()
        self.h.setUp()
        self.store = self.h.store

    def tearDown(self):
        self.h.tearDown()

    def certify(self, claim_id, qty, certified_date):
        claim = self.store.get_sub_claim(claim_id)
        item = self.store.list_sub_items(claim["subcontract_id"])[0]
        status, _, payload, _ = self.h.post(
            f"/subclaims/{claim_id}/quantities",
            {f"qty_{item['id']}": [str(qty)], f"sheet_{item['id']}": ["MS-1"]},
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.h.post(f"/subclaims/{claim_id}/submit", {})
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.h.post(
            f"/subclaims/{claim_id}/certify",
            {"certified_date": [certified_date], "main_received_date": [""], "certifier": ["engineer"]},
        )
        self.assertEqual(status, 303, payload.decode())

    def new_claim(self, sub_id, period, qty, certified_date):
        status, _, payload, headers = self.h.post(
            f"/subcontractors/{sub_id}/claims",
            {"period_from": [period[0]], "period_to": [period[1]]},
        )
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.certify(claim_id, qty, certified_date)
        return claim_id

    def supersede(self, claim_id, qty, certified_date):
        status, _, payload, headers = self.h.post(f"/subclaims/{claim_id}/supersede", {"reason": ["re-measure"]})
        self.assertEqual(status, 303, payload.decode())
        new_id = int(headers["Location"].rsplit("/", 1)[1])
        self.certify(new_id, qty, certified_date)
        return new_id

    def pay(self, claim_id, amount, paid_date, reference):
        return self.h.post(
            f"/subclaims/{claim_id}/payments",
            {"amount": [amount], "paid_date": [paid_date], "reference": [reference]},
        )

    def test_closed_month_age_and_late_recorded_payment(self):
        cid, sub_id = self.h.setup_sub()
        aug = self.new_claim(sub_id, ("2026-08-01", "2026-08-31"), 100, "2026-09-05")
        status, _, payload, _ = self.pay(aug, "10000.00", "2026-09-10", "PAY-AUG")
        self.assertEqual(status, 303, payload.decode())
        sep = self.new_claim(sub_id, ("2026-09-01", "2026-09-30"), 200, "2026-10-28")
        sep = self.supersede(sep, 150, "2026-11-05")
        sep = self.supersede(sep, 220, "2026-12-04")

        # Payment before the first certificate is still refused.
        status, _, payload, _ = self.pay(sep, "1.00", "2026-10-27", "PAY-EARLY")
        self.assertNotEqual(status, 303)
        self.assertEqual(self.store.list_sub_payments(sep), [])

        # Real 2026-11-10 payment recorded late is accepted.
        status, _, payload, _ = self.pay(sep, "20000.00", "2026-11-10", "PAY-SEP")
        self.assertEqual(status, 303, payload.decode())

        october = self.store.subcontractor_totals(cid, as_of="2026-10-31")
        self.assertEqual(october["net_payable"], D("30000.00"))
        self.assertEqual(october["paid"], D("10000.00"))
        self.assertEqual(october["outstanding"], D("20000.00"))

        november = self.store.subcontractor_totals(cid, as_of="2026-11-30")
        self.assertEqual(november["net_payable"], D("25000.00"))
        self.assertEqual(november["paid"], D("30000.00"))
        self.assertEqual(november["outstanding"], D("-5000.00"))
        self.assertEqual(november["overpaid"], D("5000.00"))

        december = self.store.subcontractor_totals(cid, as_of="2026-12-20")
        self.assertEqual(december["net_payable"], D("32000.00"))
        self.assertEqual(december["paid"], D("30000.00"))
        self.assertEqual(december["outstanding"], D("2000.00"))
        self.assertEqual(december["overdue"], D("2000.00"))

        status, text = self.h.get(f"/subclaims/{sep}")
        self.assertEqual(status, 200)
        self.assertIn("Due date: 2026-11-04", text)
        status, text = self.h.get(f"/contracts/{cid}/subcontractors?as_of=2026-10-31")
        self.assertEqual(status, 200)
        self.assertIn("30,000.00", text)
        self.assertIn("20,000.00", text)


if __name__ == "__main__":
    unittest.main()

"""Subcontractor payment returned after a closed month.

Hand figures (rate 100, no retention/advance): qty 237.5 = 23,750.00.
Payments: 9,500.00 on 2026-10-10 and 14,250.00 on 2026-10-20, so
paid as_of 2026-10-31 is 23,750.00. The 14,250.00 payment returns on
2026-11-10: October and 2026-11-09 still read 23,750.00, while
2026-11-30 reads 9,500.00. Blank, pre-payment, and future return
dates are refused and change nothing.
"""

import unittest
from decimal import Decimal

from tests.test_overpayment import OverpaymentTest

D = Decimal


class SubReturnDateTest(unittest.TestCase):
    def setUp(self):
        self.h = OverpaymentTest()
        self.h.setUp()
        self.store = self.h.store

    def tearDown(self):
        self.h.tearDown()

    def test_return_date_required_and_closed_month_stands(self):
        cid, sub_id = self.h.setup_sub()
        status, _, payload, headers = self.h.post(
            f"/subcontractors/{sub_id}/claims",
            {"period_from": ["2026-09-01"], "period_to": ["2026-09-30"]},
        )
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        item = self.store.list_sub_items(sub_id)[0]
        status, _, payload, _ = self.h.post(
            f"/subclaims/{claim_id}/quantities",
            {f"qty_{item['id']}": ["237.5"], f"sheet_{item['id']}": ["MS-1"]},
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.h.post(f"/subclaims/{claim_id}/submit", {})
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.h.post(
            f"/subclaims/{claim_id}/certify",
            {"certified_date": ["2026-10-05"], "main_received_date": [""], "certifier": ["engineer"]},
        )
        self.assertEqual(status, 303, payload.decode())
        for amount, paid_date, reference in (
            ("9500.00", "2026-10-10", "PAY-9500"),
            ("14250.00", "2026-10-20", "PAY-14250"),
        ):
            status, _, payload, _ = self.h.post(
                f"/subclaims/{claim_id}/payments",
                {"amount": [amount], "paid_date": [paid_date], "reference": [reference]},
            )
            self.assertEqual(status, 303, payload.decode())
        payment = self.store.list_sub_payments(claim_id)[1]
        self.assertEqual(
            self.store.subcontractor_totals(cid, as_of="2026-10-31")["paid"],
            D("23750.00"),
        )

        status, text = self.h.get(f"/subclaims/{claim_id}")
        self.assertEqual(status, 200)
        self.assertIn("name='reversed_on' required", text)

        for bad_date in ("", "2026-10-19", "2999-01-01", "not-a-date"):
            status, _, payload, _ = self.h.post(
                f"/subclaims/{claim_id}/payments/{payment['id']}/reverse",
                {"reason": ["bank returned"], "reversed_on": [bad_date]},
            )
            self.assertNotEqual(status, 303, bad_date)
            row = self.store.list_sub_payments(claim_id)[1]
            self.assertFalse(row["reversed"], bad_date)
            self.assertEqual(row["reversed_on"], "", bad_date)

        status, _, payload, _ = self.h.post(
            f"/subclaims/{claim_id}/payments/{payment['id']}/reverse",
            {"reason": ["bank returned"], "reversed_on": ["2026-11-10"]},
        )
        self.assertEqual(status, 303, payload.decode())
        row = self.store.list_sub_payments(claim_id)[1]
        self.assertTrue(row["reversed"])
        self.assertEqual(row["reversed_on"], "2026-11-10")
        self.assertEqual(
            self.store.subcontractor_totals(cid, as_of="2026-10-31")["paid"],
            D("23750.00"),
        )
        self.assertEqual(
            self.store.subcontractor_totals(cid, as_of="2026-11-09")["paid"],
            D("23750.00"),
        )
        self.assertEqual(
            self.store.subcontractor_totals(cid, as_of="2026-11-30")["paid"],
            D("9500.00"),
        )
        status, text = self.h.get(f"/contracts/{cid}/subcontractors?as_of=2026-10-31")
        self.assertEqual(status, 200)
        self.assertIn("23,750.00", text)


if __name__ == "__main__":
    unittest.main()

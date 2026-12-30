"""Subcontractor totals screen: negative outstanding named overpaid.

Hand numbers: sub rate
100.00, claim certified 286 x 100 = 28,600.00 and paid 28,600.00,
then superseded and re-certified 90 x 100 = 9,000.00 (confirmed
overpaid). Outstanding = 9,000.00 - 28,600.00 = -19,600.00, so the
totals screen must show an overpaid / owed-back row of exactly
19,600.00, with the other totals unchanged.
"""

import unittest
from decimal import Decimal

from tests.test_overpayment import OverpaymentTest

D = Decimal


class SubTotalsOverpaidTest(unittest.TestCase):
    def setUp(self):
        self.h = OverpaymentTest()
        self.h.setUp()
        self.store = self.h.store

    def tearDown(self):
        self.h.tearDown()

    def test_negative_outstanding_named_owed_back_exact(self):
        cid, sub_id = self.h.setup_sub()
        claim1, status, text = self.h.sub_claim(sub_id, ("2027-01-01", "2027-01-31"), 286)
        self.assertEqual(status, 303, text)
        status, _, payload, _ = self.h.pay(claim1, "28600.00")
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, headers = self.h.post(f"/subclaims/{claim1}/supersede", {"reason": ["re-measure"]})
        self.assertEqual(status, 303, payload.decode())
        new_id = int(headers["Location"].rsplit("/", 1)[1])
        _, status, text = self.h.finish_claim(new_id, 90, confirm_overpaid=True)
        self.assertEqual(status, 303, text)

        totals = self.store.subcontractor_totals(cid, as_of="2027-03-01")
        self.assertEqual(totals["outstanding"], D("-19600.00"))
        self.assertEqual(totals["overpaid"], D("19600.00"))
        self.assertEqual(totals["net_payable"], D("9000.00"))
        self.assertEqual(totals["paid"], D("28600.00"))

        status, text = self.h.get(f"/contracts/{cid}/subcontractors?as_of=2027-03-01")
        self.assertEqual(status, 200)
        # Outstanding row still shows the exact negative total.
        self.assertIn("-19,600.00", text)
        # And it is named: an overpaid / owed-back row of 19,600.00.
        self.assertRegex(
            text,
            r"(?i)overpaid[^<]*owed back</td>"
            r"<td class='num'>19,600\.00</td>",
        )


if __name__ == "__main__":
    unittest.main()

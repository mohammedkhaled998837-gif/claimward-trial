"""GCC 45.2 increase hand calculations (sheets 6037, 6052).

GCC 45.2: an amount increased in a later certificate earns
interest from the date it should have been certified but for the
dispute. One rule for any increase, even after a decrease: from
the original due date. The oldest certificate in the chain is
the date for the whole amount.

1) 100,000 certified 2027-03-01, corrected to 80,000 on
2027-04-01, corrected back to 100,000 on 2027-05-01: all
100,000 runs from 2027-03-01. Due 28 days after certificate
(2027-03-29), paid 2027-06-28 is 91 days late, 12% actual/365:
80,000 plain: 80000x12%x91/365 = 2,393.42.
20,000 GCC 45.2 increase: 20000x12%x91/365 = 598.36.
Total 2,991.78. (Sheet6037 charged the 20,000 from May, 197.26,
total 2,590.68; corrected in sheet6052, the increase runs from
the original due date even though a decrease came before it.)
A payment of only 80,000 pays the plain part first, so its
interest is 2,393.42 and the GCC 45.2 part is untouched.

3) A corrected version submitted, never certified, and cancelled
by a later version never enters certified_net_by_month: March
1500 certified, corrected 800 submitted in April and returned,
reworked 800 certified in May reads March 1500, May -700,
cumulative 800 -- the uncertified 800 appears nowhere.

2) 100,000 certified 2027-03-01, then three word-only
corrections (same quantities) on 2027-04-01, 2027-05-01 and
2027-06-01: the date stays 2027-03-01, due 2027-03-29, paid
2027-06-28 is 91 days late:
100000x12%x91/365 = 2,991.78.
"""

import unittest

from tests.test_cases8_10_6027 import Cases810Test


class DebtLayers6037Test(Cases810Test):
    def pay(self, cid, claim_id, amount, reference):
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/payments",
            {
                "reference": [reference],
                "date_paid": ["2027-06-28"],
                "amount": [amount],
                f"alloc_{claim_id}": [amount],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{cid}")
        self.assertEqual(status, 200)
        return payload.decode()

    def test_increase_after_decrease_runs_from_original_due_date(self):
        cid, items = self.build()
        claim1 = self.claim(cid, items, {"A": 100}, ("2027-02-01", "2027-02-28"), "2027-02-28", "2027-03-01")
        claim2 = self.supersede(items, claim1, {"A": 80}, "2027-03-31", "2027-04-01")
        claim3 = self.supersede(items, claim2, {"A": 100}, "2027-04-30", "2027-05-01")
        text = self.pay(cid, claim3, "100000", "PAY6037-A")
        self.assertIn("2,393.42", text)
        self.assertIn("598.36", text)
        self.assertIn("GCC 45.2", text)
        self.assertIn("2,991.78", text)
        self.assertNotIn("197.26", text)

    def test_payment_pays_oldest_layer_first(self):
        cid, items = self.build()
        claim1 = self.claim(cid, items, {"A": 100}, ("2027-02-01", "2027-02-28"), "2027-02-28", "2027-03-01")
        claim2 = self.supersede(items, claim1, {"A": 80}, "2027-03-31", "2027-04-01")
        claim3 = self.supersede(items, claim2, {"A": 100}, "2027-04-30", "2027-05-01")
        text = self.pay(cid, claim3, "80000", "PAY6037-B")
        self.assertIn("2,393.42", text)
        self.assertNotIn("598.36", text)

    def test_word_only_corrections_keep_oldest_date(self):
        cid, items = self.build()
        claim1 = self.claim(cid, items, {"A": 100}, ("2027-02-01", "2027-02-28"), "2027-02-28", "2027-03-01")
        claim2 = self.supersede(items, claim1, {"A": 100}, "2027-03-31", "2027-04-01")
        claim3 = self.supersede(items, claim2, {"A": 100}, "2027-04-30", "2027-05-01")
        claim4 = self.supersede(items, claim3, {"A": 100}, "2027-05-31", "2027-06-01")
        text = self.pay(cid, claim4, "100000", "PAY6037-C")
        self.assertIn("91 days late", text)
        self.assertIn("2,991.78", text)

    def test_uncertified_correction_never_enters_certified_months(self):
        from decimal import Decimal

        cid, items = self.build()
        claim1 = self.claim(cid, items, {"A": 1, "B": 1}, ("2027-03-01", "2027-03-31"), "2027-03-31", "2027-04-01")
        status, _, payload, headers = self.post(f"/claims/{claim1}/supersede")
        self.assertEqual(status, 303, payload.decode())
        corrected = int(headers["Location"].rsplit("/", 1)[1].split("?")[0])
        form = {"delay_days": ["0"], "retention_release": ["0"], "advance_recovery": ["0"], "is_final": ["no"]}
        for code in items:
            form[f"current_{items[code]}"] = [str({"A": "0.8", "B": 0}[code])]
        self.assertEqual(self.post(f"/claims/{corrected}/quantities", form)[0], 303)
        self.assertEqual(self.post(f"/claims/{corrected}/submit", {"submitted_date": ["2027-04-14"]})[0], 303)
        # Submitted, not certified: March stands alone.
        self.assertEqual(self.store.certified_net_by_month(cid), {"2027-03": Decimal("1500.00")})
        self.assertEqual(
            self.post(
                f"/claims/{corrected}/return", {"return_date": ["2027-04-20"], "return_reason": ["wrong figures"]}
            )[0],
            303,
        )
        status, _, payload, headers = self.post(f"/claims/{corrected}/rework")
        self.assertEqual(status, 303, payload.decode())
        rework = int(headers["Location"].rsplit("/", 1)[1].split("?")[0])
        self.assertEqual(self.post(f"/claims/{rework}/submit", {"submitted_date": ["2027-05-10"]})[0], 303)
        self.assertEqual(
            self.post(f"/claims/{rework}/certify", {"certificate_date": ["2027-05-15"], "confirm_overpaid": ["1"]})[0],
            303,
        )
        months = self.store.certified_net_by_month(cid)
        self.assertEqual(months, {"2027-03": Decimal("1500.00"), "2027-05": Decimal("-700.00")})
        self.assertEqual(sum(months.values()), Decimal("800.00"))


if __name__ == "__main__":
    unittest.main()

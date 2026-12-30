"""Layered debt hand calculations (sheet6037).

Debt is layers. The part that stayed the whole time keeps the
oldest date in the whole correction chain, however many
corrections. A decrease is taken off the newest layer, an
increase is a new layer from its own day, and a payment pays
the oldest layer first.

1) 100,000 certified 2027-03-01, corrected to 80,000 on
2027-04-01, corrected back to 100,000 on 2027-05-01:
layers are 80,000 from 2027-03-01 and 20,000 from 2027-05-01.
Due 28 days after certificate, paid 2027-06-28, 12% actual/365:
80,000 due 2027-03-29 is 91 days late:
80000x12%x91/365 = 2,393.42.
20,000 due 2027-05-29 is 30 days late:
20000x12%x30/365 = 197.26. Total 2,590.68.
A payment of only 80,000 pays the oldest layer first, so its
interest is 2,393.42 and none of the May layer is touched.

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

    def test_decrease_off_newest_increase_new_layer(self):
        cid, items = self.build()
        claim1 = self.claim(cid, items, {"A": 100}, ("2027-02-01", "2027-02-28"), "2027-02-28", "2027-03-01")
        claim2 = self.supersede(items, claim1, {"A": 80}, "2027-03-31", "2027-04-01")
        claim3 = self.supersede(items, claim2, {"A": 100}, "2027-04-30", "2027-05-01")
        text = self.pay(cid, claim3, "100000", "PAY6037-A")
        self.assertIn("2,393.42", text)
        self.assertIn("197.26", text)
        self.assertIn("2,590.68", text)

    def test_payment_pays_oldest_layer_first(self):
        cid, items = self.build()
        claim1 = self.claim(cid, items, {"A": 100}, ("2027-02-01", "2027-02-28"), "2027-02-28", "2027-03-01")
        claim2 = self.supersede(items, claim1, {"A": 80}, "2027-03-31", "2027-04-01")
        claim3 = self.supersede(items, claim2, {"A": 100}, "2027-04-30", "2027-05-01")
        text = self.pay(cid, claim3, "80000", "PAY6037-B")
        self.assertIn("2,393.42", text)
        self.assertNotIn("197.26", text)

    def test_word_only_corrections_keep_oldest_date(self):
        cid, items = self.build()
        claim1 = self.claim(cid, items, {"A": 100}, ("2027-02-01", "2027-02-28"), "2027-02-28", "2027-03-01")
        claim2 = self.supersede(items, claim1, {"A": 100}, "2027-03-31", "2027-04-01")
        claim3 = self.supersede(items, claim2, {"A": 100}, "2027-04-30", "2027-05-01")
        claim4 = self.supersede(items, claim3, {"A": 100}, "2027-05-31", "2027-06-01")
        text = self.pay(cid, claim4, "100000", "PAY6037-C")
        self.assertIn("91 days late", text)
        self.assertIn("2,991.78", text)


if __name__ == "__main__":
    unittest.main()

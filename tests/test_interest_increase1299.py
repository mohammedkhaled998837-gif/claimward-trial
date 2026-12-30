"""GCC 45.2: interest on an amount increased by a later certificate.

Hand calculation: interest 12% actual/365, payment due 28 days after
certificate. Claim 1 net 100,000 certified 2027-01-01 (due
2027-01-29); its corrected version net 150,000 certified 2027-03-01
(due 2027-03-29); payment 150,000 on 2027-04-28.
Increase 50,000 x 12% x 89/365 = 1,463.01 (from the original due
date); the original 100,000 keeps its due date: x 12% x 89/365 = 2,926.03;
total 4,389.04. Correcting the claim does not reset the age of
the unchanged debt.
A payment of only the original 100,000 earns no increase interest.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

BOQ = b"code,description,unit,qty,rate\nA,works,lot,200,1000\n"


class InterestIncrease1299Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def build(self, payment):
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
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq1299.csv", BOQ)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.assertEqual(self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})[0], 303)
        item = self.store.list_items(cid)[0]["id"]
        status, _, payload, headers = self.post(
            f"/contracts/{cid}/claims",
            {
                "period_from": ["2026-12-01"],
                "period_to": ["2026-12-31"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
                f"current_{item}": ["100"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        claim1 = int(headers["Location"].rsplit("/", 1)[1])
        self.assertEqual(self.post(f"/claims/{claim1}/submit", {"submitted_date": ["2026-12-31"]})[0], 303)
        self.assertEqual(self.post(f"/claims/{claim1}/certify", {"certificate_date": ["2027-01-01"]})[0], 303)
        status, _, payload, headers = self.post(f"/claims/{claim1}/supersede")
        self.assertEqual(status, 303, payload.decode())
        corrected = int(headers["Location"].rsplit("/", 1)[1].split("?")[0])
        status, _, payload, _ = self.post(
            f"/claims/{corrected}/quantities",
            {
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
                f"current_{item}": ["150"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.post(f"/claims/{corrected}/submit", {"submitted_date": ["2027-02-25"]})[0], 303)
        status, _, payload, _ = self.post(f"/claims/{corrected}/certify", {"certificate_date": ["2027-03-01"]})
        self.assertEqual(status, 303, payload.decode())
        amounts = payment if isinstance(payment, list) else [payment]
        for index, amount in enumerate(amounts):
            status, _, payload, _ = self.post(
                f"/contracts/{cid}/payments",
                {
                    "reference": [f"PAY1299-{index}"],
                    "date_paid": ["2027-04-28"],
                    "amount": [amount],
                    f"alloc_{corrected}": [amount],
                },
            )
            self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{cid}")
        self.assertEqual(status, 200)
        return payload.decode()

    def test_increase_interest_from_original_due_date(self):
        text = self.build("150000")
        self.assertIn("layer 50,000.00 due 2027-01-29 (GCC 45.2)", text)
        self.assertIn("1,463.01", text)
        self.assertIn("2,926.03", text)
        self.assertIn("4,389.04", text)

    def test_split_payments_still_name_the_increase_part(self):
        # Same hand calc paid in two allocations on the same day:
        # 100,000 is the original amount (2,926.03), the next 50,000 is
        # the increase (1,463.01 from the original due date).
        text = self.build(["100000", "50000"])
        self.assertIn("layer 50,000.00 due 2027-01-29 (GCC 45.2)", text)
        self.assertIn("1,463.01", text)
        self.assertIn("2,926.03", text)

    def test_payment_of_original_amount_only_has_no_increase_part(self):
        text = self.build("100000")
        self.assertIn("2,926.03", text)
        self.assertNotIn("1,463.01", text)


if __name__ == "__main__":
    unittest.main()

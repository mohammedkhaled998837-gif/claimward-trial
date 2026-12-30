"""Money-seven, hand calculation before running.

Certified net 100.00. Payments 40 + 25 leave 35; a further 50
(15 over the remainder) is refused, 35 completes it, and another
15 is refused. Reversing the 25 leaves 75 paid / 25 remaining and
the 40 and 35 untouched; reversing it again is refused. The
February receipts stay 100 and the reversal is -25 in the month it
happens. A payment dated tomorrow is refused. Contract Alpha's
pages contain no BetaSecret row. Backup restored into an empty
database keeps paid 75, and the same payment reference on the Cairo
clock-change day is refused as a duplicate.
"""

import unittest
from datetime import date, timedelta
from decimal import Decimal
from unittest import mock

from claimward import store_identity
from claimward.store import Store
from claimward.web import App
from tests.test_hand_calculation import CONTRACT_FORM

D = Decimal


class MoneySevenClaimwardTest(unittest.TestCase):
    def setUp(self):
        # Money-seven runs on the real day, not the suite's pinned
        # day (tests/__init__.py), so tomorrow is refused for real.
        real = mock.patch.object(store_identity, "today", date.today)
        real.start()
        self.addCleanup(real.stop)
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None, app=None):
        app = app or self.app
        form = dict(form or {})
        form.setdefault("csrf_token", [app.csrf_token])
        return app.handle("POST", path, form, files)

    def contract(self, name, owner, amount="100"):
        form = dict(CONTRACT_FORM)
        form.update(
            name=[name],
            owner=[owner],
            contract_amount=[amount],
            retention_pct=["0"],
            advance_kind=["amount"],
            advance_value=["0"],
            advance_recovery_value=["0"],
            ld_rate_value=["0"],
            completion_date=[(date.today() + timedelta(days=365)).isoformat()],  # planned: free
        )
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1])

    def certified_claim(self, cid):
        boq = b"code,description,unit,qty,rate\nA,Work,item,1,100\n"
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", boq)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
        item = self.store.list_items(cid)[0]["id"]
        status, _, payload, headers = self.post(
            f"/contracts/{cid}/claims",
            {
                "period_from": ["2026-01-01"],
                "period_to": ["2026-01-31"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
                f"current_{item}": ["1"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        claim = int(headers["Location"].rsplit("/", 1)[1])
        for path, form in (
            (f"/claims/{claim}/submit", {"submitted_date": ["2026-01-31"], "confirm_no_work": ["1"]}),
            (f"/claims/{claim}/certify", {"certificate_date": ["2026-01-31"]}),
        ):
            status, _, payload, _ = self.post(path, form)
            self.assertEqual(status, 303, payload.decode())
        return claim

    def test_money_seven(self):
        cid = self.contract("Alpha", "OwnerAlpha")
        claim = self.certified_claim(cid)
        self.contract("BetaSecret", "OwnerBeta", "777")

        def pay(ref, when, amount):
            return self.post(
                f"/contracts/{cid}/payments",
                {
                    "reference": [ref],
                    "date_paid": [when],
                    "amount": [amount],
                    f"alloc_{claim}": [amount],
                },
            )

        def paid():
            return sum((D(p["amount"]) for p in self.store.list_payments(cid) if not p["reversed"]), D(0))

        # Cases 2 and 4: 1 February belongs to February only;
        # 40 + 25 = 65 paid, 35 remaining.
        self.assertEqual(pay("P40", "2026-02-01", "40")[0], 303)
        self.assertEqual(self.store.cash_receipts_comparison(cid)["receipts"], {"2026-02": D("40")})
        self.assertEqual(pay("P25", "2026-02-02", "25")[0], 303)
        self.assertEqual((paid(), D(100) - paid()), (D("65"), D("35")))

        # Case 1: 50 is 15 over the remainder; after 35 completes
        # the 100, another 15 is refused too.
        self.assertEqual(pay("PEXCESS", "2026-02-03", "50")[0], 400)
        self.assertEqual(pay("P35", "2026-02-03", "35")[0], 303)
        self.assertEqual(pay("P15AGAIN", "2026-02-04", "15")[0], 400)
        self.assertEqual(paid(), D("100"))

        # Cases 4 and 5: reversing 25 leaves 75/25, does not touch
        # 40 or 35, cannot be reversed again, February stays 100
        # and -25 lands in the reversal month.
        p25 = next(p for p in self.store.list_payments(cid) if p["reference"] == "P25")
        status, *_ = self.post(
            f"/contracts/{cid}/payments/{p25['id']}/reverse",
            {"reason": ["bank returned"], "reversed_on": [date.today().isoformat()]},
        )
        self.assertEqual(status, 303)
        self.assertEqual((paid(), D(100) - paid()), (D("75"), D("25")))
        status, *_ = self.post(
            f"/contracts/{cid}/payments/{p25['id']}/reverse",
            {"reason": ["again"], "reversed_on": [date.today().isoformat()]},
        )
        self.assertEqual(status, 400)
        self.assertEqual(paid(), D("75"))
        receipts = self.store.cash_receipts_comparison(cid)["receipts"]
        self.assertEqual(receipts["2026-02"], D("100"))
        self.assertEqual(receipts[date.today().isoformat()[:7]], D("-25"))

        # Case 3: tomorrow has not happened.
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        status, _, payload, _ = pay("PFUTURE", tomorrow, "25")
        self.assertEqual(status, 400, payload.decode())
        self.assertIn(tomorrow, payload.decode())
        self.assertIn(f"after today {date.today().isoformat()}", payload.decode())
        self.assertEqual(paid(), D("75"))

        # Case 3, delivery: a delivery dated tomorrow is refused
        # naming the date and today; delivered today is recorded.
        # (The contract completion date above is planned a year
        # ahead and was accepted: planned dates stay free.)
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-1"],
                "supplier": ["Supplier"],
                "ordered_on": [date.today().isoformat()],
                "payment_terms_days": ["30"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        po = self.store.list_purchase_orders(cid)[0]
        status, _, payload, _ = self.post(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["cement"], "unit": ["bag"], "qty_ordered": ["10"], "unit_price": ["5"]},
        )
        self.assertIn(status, (200, 303), payload.decode())
        line = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        status, _, payload, _ = self.post(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-FUTURE"], "delivered_on": [tomorrow], f"qty_{line}": ["10"]},
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn(tomorrow, payload.decode())
        self.assertIn(f"after today {date.today().isoformat()}", payload.decode())
        status, _, payload, _ = self.post(
            f"/purchase-orders/{po['id']}/deliveries",
            {
                "reference": ["DN-TODAY"],
                "delivered_on": [date.today().isoformat()],
                f"qty_{line}": ["10"],
            },
        )
        self.assertIn(status, (200, 303), payload.decode())

        # Case 6: Alpha pages carry no Beta row.
        for path in (f"/contracts/{cid}", f"/contracts/{cid}/cash-flow-forecasts"):
            status, _, payload, _ = self.app.handle("GET", path)
            self.assertEqual(status, 200)
            self.assertNotIn("BetaSecret", payload.decode())
            self.assertNotIn("OwnerBeta", payload.decode())

        # Case 7: export, restore into empty, same numbers; the
        # same reference on the Cairo clock-change day is one
        # payment, refused the second time.
        status, _, data, _ = self.app.handle("GET", "/backup")
        self.assertEqual(status, 200)
        store2 = Store(":memory:")
        app2 = App(store2)
        try:
            status, _, payload, _ = self.post(
                "/restore",
                {"confirm_rollback": ["1"]},
                files={"backup_file": ("b.sqlite3", data)},
                app=app2,
            )
            self.assertEqual(status, 303, payload.decode())
            restored_paid = sum((D(p["amount"]) for p in store2.list_payments(cid) if not p["reversed"]), D(0))
            self.assertEqual(restored_paid, D("75"))
            self.assertEqual(store2.cash_receipts_comparison(cid)["receipts"], receipts)
        finally:
            store2.close()
        self.assertEqual(pay("P40", "2026-10-29", "1")[0], 400)
        self.assertEqual(paid(), D("75"))


if __name__ == "__main__":
    unittest.main()

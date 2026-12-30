"""Superseding a certified+paid claim must carry its
payment allocations to the corrected version.

Hand calculation (contract 200,000; retention 5%; advance recovery
10% of gross): BOQ A 100x1000 + B 50x2000. Claim 1 A40+B20 gross
80,000, retention 4,000, recovery 8,000, net 68,000. Paid 60,000
active (a second 8,000 payment is reversed). Corrected A50+B20
gross 90,000, retention 4,500, recovery 9,000, net 76,500, so the
true outstanding after superseding is 76,500 - 60,000 = 16,500 --
never the full 76,500 a second time. Corrected down to A20+B20
gross 60,000, net 51,000 against 68,000 already paid is 17,000
overpaid and must be confirmed by name before it certifies.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

D = Decimal
BOQ = ("code,description,unit,qty,rate\nA,حفر Excavation,m3,100,1000\nB,خرسانة Concrete,m3,50,2000\n").encode()


class Supersede474Fix488Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        if path.endswith("/submit"):
            form.setdefault("submitted_date", ["2027-02-01"])
        if path.endswith("/certify"):
            form.setdefault("certificate_date", ["2027-02-05"])
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def setup_paid_claim(self, paid="68000"):
        form = dict(CONTRACT_FORM, contract_amount=["200000"])
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq488.csv", BOQ)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, *_ = self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303)
        ids = {i["code"]: i["id"] for i in self.store.list_items(cid)}
        status, _, payload, headers = self.post(
            f"/contracts/{cid}/claims",
            {
                "period_from": ["2027-01-01"],
                "period_to": ["2027-01-31"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
                f"current_{ids['A']}": ["40"],
                f"current_{ids['B']}": ["20"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        claim1 = int(headers["Location"].rsplit("/", 1)[1])
        self.post(f"/claims/{claim1}/submit", {"confirm_no_work": ["1"]})
        status, _, payload, _ = self.post(f"/claims/{claim1}/certify")
        self.assertEqual(status, 303, payload.decode())
        return cid, ids, claim1

    def pay(self, cid, claim_id, amount, reference):
        return self.post(
            f"/contracts/{cid}/payments",
            {"reference": [reference], "date_paid": ["2027-02-10"], "amount": [amount], f"alloc_{claim_id}": [amount]},
        )

    def corrected(self, claim1, ids, qty_a):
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
                f"current_{ids['A']}": [str(qty_a)],
                f"current_{ids['B']}": ["20"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.post(f"/claims/{corrected}/submit", {"confirm_no_work": ["1"]})
        return corrected

    def tranche(self, cid, claim_id):
        row = self.store.portfolio("2027-03-01")["contracts"][0]
        return row, next(t for t in row["tranches"] if t["claim_id"] == claim_id)

    def test_allocations_follow_corrected_version_no_double_pay(self):
        cid, ids, claim1 = self.setup_paid_claim()
        status, _, payload, _ = self.pay(cid, claim1, "60000", "PAY488A")
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.pay(cid, claim1, "8000", "PAY488B")
        self.assertEqual(status, 303, payload.decode())
        reversed_id = self.store.list_payments(cid)[1]["id"]
        status, *_ = self.post(
            f"/contracts/{cid}/payments/{reversed_id}/reverse",
            {"reason": ["recorded twice"], "reversed_on": ["2027-02-11"]},
        )
        self.assertEqual(status, 303)

        corrected = self.corrected(claim1, ids, 50)
        status, _, payload, _ = self.post(f"/claims/{corrected}/certify")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.get_claim(claim1)["status"], "superseded")

        # The active 60,000 now stands against v2; the reversed
        # payment's allocation stays on v1 as history.
        payments = self.store.list_payments(cid)
        self.assertEqual(payments[0]["allocations"][0]["claim_id"], corrected)
        self.assertEqual(payments[1]["allocations"][0]["claim_id"], claim1)
        row, tranche = self.tranche(cid, corrected)
        self.assertEqual(tranche["net_payable"], D("76500.00"))
        self.assertEqual(tranche["allocated"], D("60000"))
        self.assertEqual(tranche["outstanding"], D("16500.00"))
        self.assertEqual(row["paid"], D("60000"))
        self.assertEqual(row["outstanding"], D("16500.00"))

        # Paying the corrected net in full would pay 60,000 twice.
        status, _, payload, _ = self.pay(cid, corrected, "76500", "PAY488C")
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("60000", payload.decode())
        self.assertEqual(len(self.store.list_payments(cid)), 2)
        # The true balance still pays.
        status, _, payload, _ = self.pay(cid, corrected, "16500", "PAY488D")
        self.assertEqual(status, 303, payload.decode())
        _, tranche = self.tranche(cid, corrected)
        self.assertEqual(tranche["outstanding"], D("0.00"))

    def test_corrected_below_paid_needs_named_confirmation(self):
        cid, ids, claim1 = self.setup_paid_claim()
        status, _, payload, _ = self.pay(cid, claim1, "68000", "PAY488E")
        self.assertEqual(status, 303, payload.decode())
        corrected = self.corrected(claim1, ids, 20)
        status, _, payload, _ = self.app.handle("GET", f"/claims/{corrected}")
        self.assertEqual(status, 200)
        self.assertIn("confirm_overpaid", payload.decode())

        status, _, payload, _ = self.post(f"/claims/{corrected}/certify")
        self.assertEqual(status, 400, payload.decode())
        text = payload.decode()
        for figure in ("68,000", "51,000", "17,000"):
            self.assertIn(figure, text)
        self.assertIn("confirm_overpaid", text)
        # Nothing moved: original still certified and holding the
        # allocation, corrected still submitted.
        self.assertEqual(self.store.get_claim(claim1)["status"], "certified")
        self.assertEqual(self.store.get_claim(corrected)["status"], "submitted")
        self.assertEqual(self.store.list_payments(cid)[0]["allocations"][0]["claim_id"], claim1)

        status, _, payload, _ = self.post(f"/claims/{corrected}/certify", {"confirm_overpaid": ["1"]})
        self.assertEqual(status, 303, payload.decode())
        row, tranche = self.tranche(cid, corrected)
        self.assertEqual(tranche["allocated"], D("68000"))
        self.assertEqual(tranche["outstanding"], D("-17000.00"))
        self.assertEqual(row["paid"], D("68000"))
        self.assertEqual(row["outstanding"], D("-17000.00"))


if __name__ == "__main__":
    unittest.main()

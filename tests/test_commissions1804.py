"""Commission disclosure register (SPD GCC 25.2).

Hand figures: COM-1804 commission bidding EGP 15000 paid;
COM-1804B fee execution EGP 2500.50 to be paid; COM-1804C
gratuity execution USD 300 paid; COM-1804D commission
execution EGP 4000 to be paid. Totals standing 4, bidding 1,
execution 3, paid 2, to_be_paid 2; EGP paid 15000, EGP
to_be_paid 6500.50, USD paid 300. Recording D paid: EGP paid
19000, EGP to_be_paid 2500.50.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Commissions1804Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    def create(self, **over):
        form = {
            "reference": ["COM-1804"],
            "kind": ["commission"],
            "stage": ["bidding"],
            "agent_name": ["Agent A"],
            "agent_address": ["1 Corniche Road"],
            "amount": ["15000"],
            "currency": ["EGP"],
            "purpose": ["bid agent commission"],
            "payment_state": ["paid"],
            "paid_date": ["2027-01-10"],
            "disclosed_date": ["2027-01-12"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/commissions", form)

    def act(self, entry_id, action, **form):
        return self.post(f"/commissions/{entry_id}/{action}", {k: [v] for k, v in form.items()})

    def build(self):
        for over in (
            {},
            {
                "reference": ["COM-1804B"],
                "kind": ["fee"],
                "stage": ["execution"],
                "agent_name": ["Agent B"],
                "amount": ["2500.50"],
                "purpose": ["execution agent fee"],
                "payment_state": ["to_be_paid"],
                "paid_date": [""],
                "disclosed_date": ["2027-02-01"],
            },
            {
                "reference": ["COM-1804C"],
                "kind": ["gratuity"],
                "stage": ["execution"],
                "agent_name": ["Agent C"],
                "amount": ["300"],
                "currency": ["USD"],
                "purpose": ["gratuity"],
                "paid_date": ["2027-02-01"],
                "disclosed_date": ["2027-02-03"],
            },
            {
                "reference": ["COM-1804D"],
                "stage": ["execution"],
                "agent_name": ["Agent D"],
                "amount": ["4000"],
                "purpose": ["execution commission"],
                "payment_state": ["to_be_paid"],
                "paid_date": [""],
                "disclosed_date": ["2027-02-05"],
            },
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())

    def test_hand_figures_and_record_payment(self):
        self.build()
        totals = self.store.commission_totals(self.cid)
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(totals["bidding"], 1)
        self.assertEqual(totals["execution"], 3)
        self.assertEqual(totals["paid"], 2)
        self.assertEqual(totals["to_be_paid"], 2)
        self.assertEqual(totals["by_currency_state"][("EGP", "paid")], Decimal("15000"))
        self.assertEqual(totals["by_currency_state"][("EGP", "to_be_paid")], Decimal("6500.50"))
        self.assertEqual(totals["by_currency_state"][("USD", "paid")], Decimal("300"))
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/commissions")
        self.assertEqual(status, 200)
        self.assertIn("GCC 25.2", payload.decode())
        self.assertIn("6500.50", payload.decode())
        rows = {r["reference"]: r for r in self.store.list_commissions(self.cid)}
        status, _, payload, _ = self.act(rows["COM-1804D"]["id"], "record-paid", paid_date="2027-03-01")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.commission_totals(self.cid)
        self.assertEqual(totals["paid"], 3)
        self.assertEqual(totals["by_currency_state"][("EGP", "paid")], Decimal("19000"))
        self.assertEqual(totals["by_currency_state"][("EGP", "to_be_paid")], Decimal("2500.50"))
        # second payment over recorded one refused, nothing changes
        status, _, payload, _ = self.act(rows["COM-1804D"]["id"], "record-paid", paid_date="2027-03-02")
        self.assertEqual(status, 400)
        self.assertIn("already paid", payload.decode())
        # withdraw payment with reason returns it to to_be_paid
        status, _, payload, _ = self.act(rows["COM-1804D"]["id"], "withdraw-paid", reason="paid date was wrong")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.commission_totals(self.cid)
        self.assertEqual(totals["paid"], 2)
        self.assertEqual(totals["by_currency_state"][("EGP", "to_be_paid")], Decimal("6500.50"))

    def test_refusals_store_nothing(self):
        self.build()
        bad = (
            {"reference": ["COM-1804\u2060"], "agent_name": ["Variant"]},
            {"reference": ["COM-X1"], "kind": [""]},
            {"reference": ["COM-X2"], "stage": [""]},
            {"reference": ["COM-X3"], "payment_state": [""]},
            {"reference": ["COM-X4"], "agent_name": [""]},
            {"reference": ["COM-X5"], "agent_address": [""]},
            {"reference": ["COM-X6"], "purpose": [""]},
            {"reference": ["COM-X7"], "currency": [""]},
            {"reference": ["COM-X8"], "amount": [""]},
            {"reference": ["COM-X9"], "amount": ["-5"]},
            {"reference": ["COM-X10"], "paid_date": [""]},
            {
                "reference": ["COM-X11"],
                "payment_state": ["to_be_paid"],
                "paid_date": ["2027-01-10"],
            },
            {"reference": ["COM-X12"], "disclosed_date": [""]},
        )
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(len(self.store.list_commissions(self.cid)), 4)

    def test_correct_cancel_restore(self):
        self.build()
        rows = {r["reference"]: r for r in self.store.list_commissions(self.cid)}
        entry = rows["COM-1804B"]["id"]
        status, _, payload, _ = self.act(
            entry,
            "correct",
            agent_name="Agent B corrected",
            agent_address="2 Nile Street",
            purpose="corrected purpose",
            amount="2600.50",
            reason="agent letter corrected the fee",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.commission_totals(self.cid)
        self.assertEqual(totals["by_currency_state"][("EGP", "to_be_paid")], Decimal("6600.50"))
        status, _, payload, _ = self.act(entry, "cancel", reason="disclosed twice in error")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.commission_totals(self.cid)["standing"], 3)
        status, _, payload, _ = self.act(entry, "restore", reason="it was a real fee")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.commission_totals(self.cid)["standing"], 4)
        row = self.store.get_commission(entry)
        self.assertIn("corrected", row["history"])
        self.assertIn("cancelled", row["history"])

    def test_archive_guard(self):
        self.build()
        rows = {r["reference"]: r for r in self.store.list_commissions(self.cid)}
        self.store.set_archived(self.cid, True, "closed 1804")
        status, _, payload, _ = self.create(reference=["COM-1804Z"])
        self.assertEqual(status, 400)
        self.assertIn("archived", payload.decode())
        status, _, payload, _ = self.act(rows["COM-1804D"]["id"], "record-paid", paid_date="2027-03-01")
        self.assertEqual(status, 400)
        self.assertIn("archived", payload.decode())
        self.assertEqual(len(self.store.list_commissions(self.cid)), 4)
        self.assertEqual(self.store.commission_totals(self.cid)["paid"], 2)


if __name__ == "__main__":
    unittest.main()

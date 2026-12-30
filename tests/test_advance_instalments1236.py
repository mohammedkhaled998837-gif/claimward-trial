"""Staged advance instalments (SPD PCC GCC 53.1 amount(s)/date(s)).

Hand calculation: contract 300,000, legacy advance setting 10% would
be 30,000, but recorded instalments replace it (never double-count):
ADV-1 60,000 dated 2027-01-10 and ADV-2 40,000 dated 2027-03-10.
Recovery is 10% of gross. Claim 1 period ends 2027-01-31 with gross
200,000 (A 100x1,000 + B 200x500): only ADV-1 is due, so advance
due 60,000, recovery 20,000, balance 40,000, later scheduled 40,000.
Claim 2 period ends 2027-03-31, current gross 100,000 (C 50x2,000):
both instalments due (100,000), recovery another 10,000, cumulative
recovered 30,000, balance 70,000, later scheduled 0.
"""

import json
import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class AdvanceInstalmentsTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        self.import_boq()

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def import_boq(self):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})
        self.assertEqual(status, 303, payload.decode())

    def add_instalment(self, reference, amount, date):
        return self.post(
            f"/contracts/{self.cid}/advance-instalments",
            {"reference": [reference], "amount": [amount], "instalment_date": [date]},
        )

    def record_two(self):
        for reference, amount, date in (
            ("ADV-1", "60000", "2027-01-10"),
            ("ADV-2", "40000", "10/03/2027"),
        ):
            status, _, payload, _ = self.add_instalment(reference, amount, date)
            self.assertEqual(status, 303, payload.decode())

    def create_claim(self, period_from, period_to, quantities):
        ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}
        form = {
            "period_from": [period_from],
            "period_to": [period_to],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
        }
        for code, qty in quantities.items():
            form[f"current_{ids[code]}"] = [str(qty)]
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1])

    def summary(self, claim_id, submitted="2027-04-01"):
        status, _, payload, _ = self.app.handle("GET", f"/claims/{claim_id}", {}, None)
        self.assertEqual(status, 200, payload.decode())
        claim = self.store.get_claim(claim_id)
        # Draft page computes live; submit freezes the same figures.
        self.post(f"/claims/{claim_id}/submit", {"submitted_date": [submitted]})
        claim = self.store.get_claim(claim_id)
        raw = json.loads(claim["snapshot_json"])["summary"]
        return {k: Decimal(v["__decimal__"]) if isinstance(v, dict) else v for k, v in raw.items()}

    def test_recovery_only_from_instalments_due_by_period_end(self):
        self.record_two()
        claim1 = self.create_claim("2027-01-01", "31/01/2027", {"A": 100, "B": 200, "C": 0})
        s1 = self.summary(claim1, "2027-02-01")
        self.assertEqual(s1["advance_total"], Decimal("60000.00"))
        self.assertEqual(s1["advance_scheduled_later"], Decimal("40000.00"))
        self.assertEqual(s1["advance_recovery"], Decimal("20000.00"))
        self.assertEqual(s1["advance_balance"], Decimal("40000.00"))
        status, _, payload, _ = self.post(f"/claims/{claim1}/certify", {"certificate_date": ["2027-02-05"]})
        self.assertEqual(status, 303, payload.decode())

        claim2 = self.create_claim("2027-03-01", "31/03/2027", {"A": 0, "B": 0, "C": 50})
        s2 = self.summary(claim2)
        self.assertEqual(s2["advance_total"], Decimal("100000.00"))
        self.assertEqual(s2["advance_scheduled_later"], Decimal("0.00"))
        self.assertEqual(s2["advance_recovery"], Decimal("10000.00"))
        self.assertEqual(s2["advance_recovered_cum"], Decimal("30000.00"))
        self.assertEqual(s2["advance_balance"], Decimal("70000.00"))

    def test_duplicate_empty_and_invalid_refused_nothing_saved(self):
        self.record_two()
        cases = (
            (" adv-1 ", "1", "2027-01-11", "ADV-1"),
            ("ADV-3", "", "2027-01-11", "amount"),
            ("ADV-3", "-5", "2027-01-11", "amount"),
            ("", "5", "2027-01-11", "reference"),
            ("ADV-3", "5", "", "instalment_date"),
            ("ADV-3", "5", "2027-02-30", "instalment_date"),
        )
        for reference, amount, date, named in cases:
            status, _, payload, _ = self.add_instalment(reference, amount, date)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(named, payload.decode())
        self.assertEqual(len(self.store.list_advance_instalments(self.cid)), 2)

    def test_correct_cancel_restore_from_screen(self):
        self.record_two()
        first = self.store.list_advance_instalments(self.cid)[0]
        status, _, payload, _ = self.post(
            f"/advance-instalments/{first['id']}/correct",
            {
                "reference": ["ADV-1A"],
                "amount": ["65000"],
                "instalment_date": ["2027-01-12"],
                "reason": ["Bank advice corrected"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        row = self.store.list_advance_instalments(self.cid)[0]
        self.assertEqual((row["reference"], row["amount"], row["instalment_date"]), ("ADV-1A", "65000", "2027-01-12"))
        self.assertIn("60000", row["history"])

        status, _, payload, _ = self.post(
            f"/advance-instalments/{first['id']}/cancel", {"reason": ["Recorded twice in error"]}
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.list_advance_instalments(self.cid)[0]["status"], "cancelled")
        status, _, payload, _ = self.post(
            f"/advance-instalments/{first['id']}/restore", {"reason": ["Bank confirms it was paid"]}
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.list_advance_instalments(self.cid)[0]["status"], "recorded")

    def test_page_names_source_and_later_instalment(self):
        self.record_two()
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/advance-instalments", {}, None)
        self.assertEqual(status, 200, payload.decode())
        text = payload.decode()
        self.assertIn("53.1", text)
        self.assertIn("ADV-2", text)
        self.assertIn("40,000.00", text)


if __name__ == "__main__":
    unittest.main()

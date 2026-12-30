"""Receivables aging: certified unpaid in user-declared buckets.

Hand figures (payment_due_days 28):
Claim 1 net 34,000, certificate 2026-12-01, due 2026-12-29,
paid 20,000, outstanding 14,000.
Claim 2 net 17,000, certificate 2027-02-20, due 2027-03-20,
paid 10,000, outstanding 7,000.
Claim 3 net 17,000, certificate 2027-03-01, due 2027-03-29,
unpaid 17,000. As of 2027-03-09 claim 1 is 70 days overdue.
Edges 30,60,90: not yet due 24,000 (claims 2+3); 1-30 0;
31-60 0; 61-90 14,000; over 90 0; no due date 0; total 38,000.
"""

import json
import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class AgingTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})
        self.assertEqual(status, 303, payload.decode())
        self.ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    def certify_claim(self, period_from, period_to, code, qty, certificate_date):
        status, _, payload, headers = self.post(
            f"/contracts/{self.cid}/claims",
            {
                "period_from": [period_from],
                "period_to": [period_to],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
                "delay_days": ["0"],
                **{f"current_{item_id}": ["0"] for item_id in self.ids.values()},
                f"current_{self.ids[code]}": [qty],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(f"/claims/{claim_id}/submit", {"submitted_date": [period_to]})
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", {"certificate_date": [certificate_date]})
        self.assertEqual(status, 303, payload.decode())
        return claim_id

    def pay(self, reference, date_paid, amount, claim_id):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/payments",
            {
                "reference": [reference],
                "date_paid": [date_paid],
                "amount": [amount],
                f"alloc_{claim_id}": [amount],
            },
        )
        self.assertEqual(status, 303, payload.decode())

    def build(self):
        claim1 = self.certify_claim("2026-11-01", "2026-11-30", "A", "40", "2026-12-01")
        claim2 = self.certify_claim("2027-01-01", "2027-01-31", "B", "40", "2027-02-20")
        self.certify_claim("2027-02-01", "2027-02-28", "C", "10", "2027-03-01")
        self.pay("PAY-2971-1", "2027-01-15", "20000", claim1)
        self.pay("PAY-2971-2", "2027-03-01", "10000", claim2)

    def test_aging_buckets_screen_and_csv(self):
        self.build()
        aging = self.store.receivables_aging(self.cid, "2027-03-09", [30, 60, 90])
        buckets = {b["label"]: (b["claims"], b["amount"]) for b in aging["buckets"]}
        self.assertEqual(buckets["not_yet_due"], (2, D("24000.00")))
        self.assertEqual(buckets["1-30"], (0, D("0")))
        self.assertEqual(buckets["31-60"], (0, D("0")))
        self.assertEqual(buckets["61-90"], (1, D("14000.00")))
        self.assertEqual(buckets["over_90"], (0, D("0")))
        self.assertEqual(buckets["no_due_date"], (0, D("0")))
        self.assertEqual(aging["total_outstanding"], D("38000.00"))
        self.assertEqual(aging["paid_tranches"], 0)
        rows = {r["claim_number"]: r for r in aging["rows"]}
        self.assertEqual(rows[1]["days_overdue"], 70)
        self.assertEqual(rows[1]["due_date"], "2026-12-29")
        self.assertEqual(rows[3]["due_date"], "2027-03-29")

        # Screen asks first: no declared inputs, no buckets shown.
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/aging")
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("Receivables aging", payload.decode())
        self.assertNotIn("38,000.00", payload.decode())

        status, _, payload, _ = self.get(f"/contracts/{self.cid}/aging?as_of=2027-03-09&edges=30,60,90")
        self.assertEqual(status, 200, payload.decode())
        text = payload.decode()
        for needle in ("14,000.00", "24,000.00", "38,000.00", "no due date recorded"):
            self.assertIn(needle, text)

        status, _, payload, _ = self.get(f"/contracts/{self.cid}/aging.csv?as_of=2027-03-09&edges=30,60,90")
        self.assertEqual(status, 200, payload.decode())
        lines = payload.decode().strip().splitlines()
        self.assertEqual(
            lines[0],
            "bucket,claims,amount,currency,as_of,edges",
        )
        self.assertIn("61-90,1,14000.00", payload.decode())
        self.assertIn("not_yet_due,2,24000.00", payload.decode())
        self.assertIn("total,3,38000.00", payload.decode())

    def test_legacy_contract_without_due_days_named_not_guessed(self):
        claim1 = self.certify_claim("2026-11-01", "2026-11-30", "A", "40", "2026-12-01")
        self.assertTrue(claim1)
        # Older database: no payment period was ever recorded, in
        # the contract or in the certified snapshot (6110: the
        # frozen snapshot is a recorded source when it has one).
        self.store.conn.execute("UPDATE contracts SET payment_due_days=NULL WHERE id=?", (self.cid,))
        for claim in self.store.list_claims(self.cid):
            for column in ("snapshot_json", "certified_snapshot_json"):
                raw = claim.get(column)
                if raw:
                    snap = json.loads(raw)
                    (snap.get("meta", {}).get("contract_snapshot") or {}).pop("payment_due_days", None)
                    self.store.conn.execute(f"UPDATE claims SET {column}=? WHERE id=?", (json.dumps(snap), claim["id"]))
        self.store.conn.commit()
        aging = self.store.receivables_aging(self.cid, "2027-03-09", [30, 60, 90])
        buckets = {b["label"]: (b["claims"], b["amount"]) for b in aging["buckets"]}
        self.assertEqual(buckets["no_due_date"], (1, D("34000.00")))
        self.assertEqual(aging["total_outstanding"], D("34000.00"))

    def test_declared_inputs_refused_by_name(self):
        self.build()
        for path, needle in (
            (f"/contracts/{self.cid}/aging.csv", "as_of"),
            (f"/contracts/{self.cid}/aging.csv?as_of=2027-03-09", "edges"),
            (f"/contracts/{self.cid}/aging.csv?edges=30,60", "as_of"),
            (f"/contracts/{self.cid}/aging.csv?as_of=2027-03-09&edges=", "edges"),
            (f"/contracts/{self.cid}/aging.csv?as_of=2027-03-09&edges=60,30", "increasing"),
            (f"/contracts/{self.cid}/aging.csv?as_of=2027-03-09&edges=30,30", "increasing"),
            (f"/contracts/{self.cid}/aging.csv?as_of=2027-03-09&edges=0,30", "positive"),
            (f"/contracts/{self.cid}/aging.csv?as_of=2027-03-09&edges=thirty", "edges"),
            (f"/contracts/{self.cid}/aging.csv?as_of=09/03/2027&edges=30", "as_of"),
            (f"/contracts/{self.cid}/aging.csv?as_of=2027-03-09&edges=%C2%B2", "edges"),
        ):
            status, _, payload, _ = self.get(path)
            self.assertEqual(status, 400, (path, payload.decode()))
            self.assertIn(needle, payload.decode(), path)
        with self.assertRaises(ValueError):
            self.store.receivables_aging(self.cid, "2027-03-09", [])


if __name__ == "__main__":
    unittest.main()

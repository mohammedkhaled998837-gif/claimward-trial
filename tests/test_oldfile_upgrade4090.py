"""Old-file upgrade repair: same value as a new file, to the piastre.

Hand cases (2026-12-30 review of 81dd0df):
1. Rate changed twice: item 8000 m3 x 1.25 = 10,000.  Certify 10,
   VO 1.40 «from now», certify 10 more, VO 1.60 «from now».
   Hand: 10 x 1.25 + 10 x 1.40 + 7980 x 1.60
       = 12.50 + 14.00 + 12,768.00 = 12,794.50.
   The old file gave 12,796.50 because the repair summed only the
   direct old-rate (1.40) parts, 10, instead of all 20 certified
   before the second change.
2. Consultant quantity deduction: claimed 10, certified 8, then VO
   1.40 «from now».  Hand: 10,000 + 7992 x 0.15 = 11,198.80
   (8 x 1.25 + 7992 x 1.40 = 10.00 + 11,188.80).  The old file gave
   11,198.50 because the repair read the claimed snapshot (10)
   instead of the certified snapshot (8).
3. Not enough certified record to know certified-before (certified
   snapshot with no rate parts at the new rate): no guessing, the
   stored VO value stays and the contract page warns naming the VO.
"""

import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from claimward.store import Store
from claimward.web import App
from tests.review_blockers_base import ReviewBlockerBase

D = Decimal

BOQ = b"code,description,unit,qty,rate\nA,Concrete,m3,8000,1.25\n"


class OldFileUpgrade4090Test(ReviewBlockerBase):
    def revised(self, store, contract_id):
        return store.revised_contract_value(store.get_contract(contract_id))

    def record_vo(self, contract_id, number, rate):
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/variations",
            {
                "number": [number],
                "title": ["rate change"],
                "approved": ["yes"],
                "approval_date": ["2027-02-01"],
                "approval_ref": ["REF-4090"],
                "lines": [f"A,,,0,{rate}"],
                "vo_resolution": ["rate_change"],
            },
        )
        self.assertEqual(status, 303, payload.decode())

    def certify_qty(self, contract_id, qty, period):
        claim_id = self.create_claim(contract_id, {"A": qty}, period)
        self.certify(claim_id)
        return claim_id

    def make_old(self, store, vo_values):
        """Rewind to a pre-fix file: no certified-before recorded and
        VO values stored as whole-quantity repricing."""
        with store.conn:
            store.conn.execute("UPDATE variation_lines SET certified_qty_before=NULL")
            store.conn.execute("UPDATE items SET orig_boq_qty=NULL, orig_rate=NULL")
            for number, value in vo_values.items():
                store.conn.execute("UPDATE variations SET value=? WHERE number=?", (value, number))
            store.conn.execute("PRAGMA user_version = 181")

    def run_case(self, build, vo_values, expected):
        with tempfile.TemporaryDirectory(dir="/home/hatch/workspace/test-tmp") as tmp:
            path = str(Path(tmp) / "case.db")
            store = Store(path)
            self.store, self.app = store, App(store)
            contract_id = build()
            # New file value, to the piastre.
            self.assertEqual(self.revised(store, contract_id), expected)
            self.make_old(store, vo_values)
            store.close()
            reopened = Store(path)
            try:
                # Upgraded old file: exactly the same value.
                self.assertEqual(self.revised(reopened, contract_id), expected)
            finally:
                reopened.close()

    def test_rate_changed_twice_old_file_same_value(self):
        def build():
            contract_id = self.create_contract(contract_amount=["10000"])
            self.import_boq(contract_id, BOQ)
            self.certify_qty(contract_id, "10", ("2027-01-01", "2027-01-31"))
            self.record_vo(contract_id, "VO-4090a", "1.40")
            self.certify_qty(contract_id, "10", ("2027-02-01", "2027-02-28"))
            self.record_vo(contract_id, "VO-4090b", "1.60")
            return contract_id

        # Whole-quantity repricing as an old file stored it:
        # VO a: 8000 x 0.15 = 1200; VO b: 8000 x 0.20 = 1600.
        self.run_case(build, {"VO-4090a": "1200", "VO-4090b": "1600"}, D("12794.50"))

    def test_rate_changed_twice_certified_after_second_old_file(self):
        # Same as case 1, but 10 more certified at 1.60 after the
        # second VO before the old file is upgraded.  Later
        # certification never moves a VO's value: still 12,794.50
        # (12.50 + 14.00 + 7980 x 1.60).  The first VO's
        # certified-before is 10 (only the 1.25 part), not 10 plus
        # the 1.60 part certified after both changes.
        def build():
            contract_id = self.create_contract(contract_amount=["10000"])
            self.import_boq(contract_id, BOQ)
            self.certify_qty(contract_id, "10", ("2027-01-01", "2027-01-31"))
            self.record_vo(contract_id, "VO-4090a", "1.40")
            self.certify_qty(contract_id, "10", ("2027-02-01", "2027-02-28"))
            self.record_vo(contract_id, "VO-4090b", "1.60")
            self.certify_qty(contract_id, "10", ("2027-03-01", "2027-03-31"))
            return contract_id

        self.run_case(build, {"VO-4090a": "1200", "VO-4090b": "1600"}, D("12794.50"))

    def test_consultant_qty_deduction_old_file_same_value(self):
        def build():
            contract_id = self.create_contract(contract_amount=["10000"])
            self.import_boq(contract_id, BOQ)
            claim_id = self.create_claim(contract_id, {"A": "10"}, ("2027-01-01", "2027-01-31"))
            status, _, payload, _ = self.submit(claim_id)
            self.assertEqual(status, 303, payload.decode())
            item_id = self.ids(contract_id)["A"]
            status, _, payload, _ = self.post(
                f"/claims/{claim_id}/deductions",
                {
                    "item_id": [str(item_id)],
                    "qty_deducted": ["2"],
                    "amount_deducted": ["0"],
                    "reason": ["consultant deduction"],
                },
            )
            self.assertEqual(status, 303, payload.decode())
            status, _, payload, _ = self.post(f"/claims/{claim_id}/certify")
            self.assertEqual(status, 303, payload.decode())
            self.record_vo(contract_id, "VO-4090c", "1.40")
            return contract_id

        # Whole-quantity repricing: 8000 x 0.15 = 1200.
        self.run_case(build, {"VO-4090c": "1200"}, D("11198.80"))

    def test_insufficient_certified_record_keeps_value_and_warns(self):
        with tempfile.TemporaryDirectory(dir="/home/hatch/workspace/test-tmp") as tmp:
            path = str(Path(tmp) / "case.db")
            store = Store(path)
            self.store, self.app = store, App(store)
            contract_id = self.create_contract(contract_amount=["10000"])
            self.import_boq(contract_id, BOQ)
            self.certify_qty(contract_id, "10", ("2027-01-01", "2027-01-31"))
            self.record_vo(contract_id, "VO-4090d", "1.40")
            self.certify_qty(contract_id, "10", ("2027-02-01", "2027-02-28"))
            # Old file whose certified record cannot split the 20
            # certified into before/after the VO: no rate parts and
            # the line rate is already the new rate.  Stored VO value
            # 1150 is distinctive; repair must not guess over it.
            with store.conn:
                rows = store.conn.execute(
                    "SELECT id, certified_snapshot_json FROM claims WHERE certified_snapshot_json IS NOT NULL"
                ).fetchall()
                for claim_id, raw in rows:
                    snap = json.loads(raw)
                    for line in snap.get("lines", []):
                        line.pop("rate_parts", None)
                        line["rate"] = {"__decimal__": "1.40"}
                    store.conn.execute(
                        "UPDATE claims SET certified_snapshot_json=? WHERE id=?",
                        (json.dumps(snap), claim_id),
                    )
            self.make_old(store, {"VO-4090d": "1150"})
            store.close()
            reopened = Store(path)
            try:
                self.assertEqual(self.revised(reopened, contract_id), D("11150"))
                line = reopened.conn.execute("SELECT certified_qty_before FROM variation_lines").fetchone()
                self.assertIsNone(line[0])
                app = App(reopened)
                status, _, payload, _ = app.handle("GET", f"/contracts/{contract_id}", {}, None)
                self.assertEqual(status, 200)
                page = payload.decode()
                self.assertIn("VO-4090d", page)
                self.assertIn("مش كفاية", page)
            finally:
                reopened.close()


if __name__ == "__main__":
    unittest.main()

"""Imported BOQ total and forward rate-change contract value.

Hand cases (2026-12-30 review):
2. BOQ total 2,713,306.51 (04.10: 100 x 265.35 = 26,535.00; Z:
   1 x 2,686,771.51).  Approved VO adds 60 m2 to 04.10 at the BOQ
   rate: 60 x 265.35 = 15,921.00 enters the revised value, but the
   imported BOQ total stays 2,713,306.51 (not 2,729,227.51) and no
   false reconciliation warning appears.
3. Item X 318.4 m3 at 3,215.60 = 1,023,847.04; other item
   1,689,459.47; contract 2,713,306.51.  201.75 certified at the old
   rate, then an approved rate change «from now» to 3,400.15:
   certified part 201.75 x 3,215.60 = 648,747.30, remaining
   116.65 x 3,400.15 = 396,627.4975, item total 1,045,374.7975,
   VO value 21,527.7575, revised contract value 2,734,834.2675
   (printed 2,734,834.27).  «Includes certified» instead prices the
   whole 318.4 at 3,400.15 = 1,082,607.76, VO value 58,760.72,
   revised 2,772,067.23.  Amending or withdrawing the forward VO
   while the certified claim stands on it refuses / does nothing and
   the revised value does not move.  Before any certification the
   same VO can be amended (rate 3,500: 318.4 x (3,500-3,215.60) =
   90,552.96) and withdrawn (revised back to the contract amount),
   and the imported BOQ total never moves through any of it.
"""

import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from claimward.money import Rounding
from claimward.store import Store
from tests.review_blockers_base import ReviewBlockerBase

D = Decimal

BOQ2 = ("code,description,unit,qty,rate\n04.10,بلاط Tiles,m2,100,265.35\nZ,بند آخر Other,item,1,2686771.51\n").encode()

BOQ3 = (
    "code,description,unit,qty,rate\nX,خرسانة Concrete,m3,318.4,3215.60\nY,بند آخر Other,item,1,1689459.47\n"
).encode()


class BoqTotalVoValue4084Test(ReviewBlockerBase):
    def revised(self, contract_id):
        return self.store.revised_contract_value(self.store.get_contract(contract_id))

    def boq_total(self, contract_id):
        contract = self.store.get_contract(contract_id)
        return self.store.boq_total(contract_id, Rounding(contract["rounding_rule"]))

    def record_vo(self, contract_id, number, lines, resolution=None):
        form = {
            "number": [number],
            "title": ["أمر تغيير"],
            "approved": ["yes"],
            "approval_date": ["2027-02-01"],
            "approval_ref": ["REF-4084"],
            "lines": [lines],
        }
        if resolution:
            form["vo_resolution"] = [resolution]
        status, _, payload, _ = self.post(f"/contracts/{contract_id}/variations", form)
        self.assertEqual(status, 303, payload.decode())
        return next(v for v in self.store.list_variations(contract_id) if v["number"] == number)

    def setup3(self, certify=True):
        contract_id = self.create_contract(contract_amount=["2713306.51"])
        self.import_boq(contract_id, BOQ3)
        if certify:
            claim_id = self.create_claim(contract_id, {"X": "201.75"}, ("2027-01-01", "2027-01-31"))
            self.certify(claim_id)
        return contract_id

    def test_imported_boq_total_never_changes_after_vo(self):
        contract_id = self.create_contract(contract_amount=["2713306.51"])
        self.import_boq(contract_id, BOQ2)
        self.assertEqual(self.boq_total(contract_id), D("2713306.51"))
        self.record_vo(contract_id, "VO-4084a", "04.10,,,60,")
        # Revised value takes the +15,921.00; imported total does not.
        self.assertEqual(self.revised(contract_id), D("2729227.51"))
        self.assertEqual(self.boq_total(contract_id), D("2713306.51"))
        page = self.text(self.app.handle("GET", f"/contracts/{contract_id}", {}, None))
        self.assertIn("إجمالي المقايسة المستوردة: <span class='num'>2,713,306.51</span>", page)
        self.assertIn("BOQ total matches the original contract amount exactly", page)
        self.assertNotIn("does not match the original contract amount", page)

    def test_forward_rate_change_revised_value(self):
        contract_id = self.setup3()
        self.record_vo(contract_id, "VO-4084b", "X,,,0,3400.15", resolution="rate_change")
        self.assertEqual(self.revised(contract_id), D("2734834.2675"))
        page = self.text(self.app.handle("GET", f"/contracts/{contract_id}", {}, None))
        self.assertIn("2,734,834.27", page)
        self.assertEqual(self.boq_total(contract_id), D("2713306.51"))

    def test_includes_certified_revised_value_unchanged(self):
        contract_id = self.setup3()
        self.record_vo(contract_id, "VO-4084c", "X,,,0,3400.15", resolution="rate_change_includes_certified")
        self.assertEqual(self.revised(contract_id), D("2772067.23"))

    def test_amend_and_withdraw_forward_vo_after_certified(self):
        contract_id = self.setup3()
        vo = self.record_vo(contract_id, "VO-4084d", "X,,,0,3400.15", resolution="rate_change")
        self.assertEqual(self.revised(contract_id), D("2734834.2675"))
        line = vo["lines"][0]
        status, _, payload, _ = self.post(
            f"/variations/{vo['id']}/amend",
            {
                "title": ["أمر تغيير"],
                "approval_date": ["2027-02-01"],
                "approval_ref": ["REF-4084"],
                f"line_qty_{line['id']}": ["0"],
                f"line_rate_{line['id']}": ["3500"],
            },
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("nothing was changed", payload.decode())
        self.assertEqual(self.revised(contract_id), D("2734834.2675"))
        status, _, payload, _ = self.post(
            f"/variations/{vo['id']}/withdraw", {"withdraw_reason": ["اتلغى بخطاب المالك"]}
        )
        self.assertEqual(self.revised(contract_id), D("2734834.2675"))
        kept = next(v for v in self.store.list_variations(contract_id) if v["id"] == vo["id"])
        self.assertFalse(kept["withdrawn"])
        self.assertEqual(self.boq_total(contract_id), D("2713306.51"))

    def test_amend_and_withdraw_forward_vo_before_certification(self):
        contract_id = self.setup3(certify=False)
        vo = self.record_vo(contract_id, "VO-4084e", "X,,,0,3400.15", resolution="rate_change")
        # Nothing certified yet: whole qty reprices, 318.4 x 184.55.
        self.assertEqual(self.revised(contract_id), D("2772067.23"))
        line = vo["lines"][0]
        status, _, payload, _ = self.post(
            f"/variations/{vo['id']}/amend",
            {
                "title": ["أمر تغيير"],
                "approval_date": ["2027-02-01"],
                "approval_ref": ["REF-4084"],
                f"line_qty_{line['id']}": ["0"],
                f"line_rate_{line['id']}": ["3500"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.revised(contract_id), D("2713306.51") + D("90552.96"))
        status, _, payload, _ = self.post(
            f"/variations/{vo['id']}/withdraw", {"withdraw_reason": ["اتلغى بخطاب المالك"]}
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.revised(contract_id), D("2713306.51"))
        self.assertEqual(self.boq_total(contract_id), D("2713306.51"))
        item = next(i for i in self.store.list_items(contract_id) if i["code"] == "X")
        self.assertEqual(D(item["boq_qty"]), D("318.4"))
        self.assertEqual(D(item["rate"]), D("3215.60"))

    def test_legacy_database_values_repaired_on_open(self):
        # A database written before the fix: VO value stored as the
        # whole-quantity repricing and no original BOQ figures.
        with tempfile.TemporaryDirectory(dir="/home/hatch/workspace/test-tmp") as tmp:
            path = str(Path(tmp) / "legacy.db")
            store = Store(path)
            self.store, self.app = store, type(self.app)(store)
            contract_id = self.setup3()
            vo = self.record_vo(contract_id, "VO-4084f", "X,,,0,3400.15", resolution="rate_change")
            with store.conn:
                store.conn.execute("UPDATE variations SET value='58760.72' WHERE id=?", (vo["id"],))
                store.conn.execute("UPDATE variation_lines SET certified_qty_before=NULL")
                store.conn.execute("UPDATE items SET orig_boq_qty=NULL, orig_rate=NULL")
                store.conn.execute("PRAGMA user_version = 181")
            store.close()
            reopened = Store(path)
            try:
                contract = reopened.get_contract(contract_id)
                self.assertEqual(reopened.revised_contract_value(contract), D("2734834.2675"))
                self.assertEqual(
                    reopened.boq_total(contract_id, Rounding(contract["rounding_rule"])),
                    D("2713306.51"),
                )
            finally:
                reopened.close()


if __name__ == "__main__":
    unittest.main()

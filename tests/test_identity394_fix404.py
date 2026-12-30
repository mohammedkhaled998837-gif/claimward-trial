"""Identity/huge/ghost fixes.

A deduction reason or sub-payment reference differing only by
zero-width characters, case or surrounding spaces is the same
document, never a second deduction/payment.  A final-checklist
evidence reference past the named limit is refused by length.
Ghost qty_/alloc_ form fields and a garbage as_of are refused
naming the field, saving nothing.
"""

import unittest
from decimal import Decimal

from tests.test_subcontractors import SubcontractorTest

ZWSP = "​"


class Identity394Fix404Test(SubcontractorTest):
    def test_deduction_reason_variants_refused(self):
        cid = self.main_contract()
        claim = self.main_claim(cid, ("2027-01-01", "2027-01-31"), {"03.02": 100, "04.01": 0, "03.01": 0})
        item = self.store.list_items(cid)[0]["id"]
        reason = "خصم استشاري 404 كسر عينة"
        self.store.add_deduction(claim, item, Decimal("0"), Decimal("500"), reason)
        for variant in (reason.replace("404", "4" + ZWSP + "04"), "  " + reason + "  "):
            with self.assertRaises(ValueError) as ctx:
                self.store.add_deduction(claim, item, Decimal("0"), Decimal("500"), variant)
            self.assertIn("deduct twice", str(ctx.exception))
        self.assertEqual(len(self.store.list_deductions(claim)), 1)
        # A genuinely different reason still records.
        self.store.add_deduction(claim, item, Decimal("0"), Decimal("500"), reason + " مرجع تاني")
        self.assertEqual(len(self.store.list_deductions(claim)), 2)

    def _certified_sub_claim(self):
        cid = self.main_contract()
        self.main_claim(cid, ("2027-01-01", "2027-01-31"), {"03.02": 100, "04.01": 0, "03.01": 0})
        sub = self.add_sub(cid, "SUB404", "after_certification", 14, 5, "0.00", 0)
        self.add_item(sub, "S404", "m2", 100, "100.00", "03.02")
        return cid, self.sub_claim(sub, ("2027-01-01", "2027-01-31"), {"S404": 8})

    def test_sub_payment_reference_variants_refused(self):
        _, claim = self._certified_sub_claim()
        self.pay(claim, "100", "2027-02-10", "SPAY404")
        for variant in ("spay404", "SPAY" + ZWSP + "404", " SPAY404 "):
            status, _, payload, _ = self.post(
                f"/subclaims/{claim}/payments", {"amount": ["100"], "paid_date": ["2027-02-11"], "reference": [variant]}
            )
            self.assertEqual(status, 400, (variant, payload.decode()))
            self.assertIn("SPAY404", payload.decode())
            self.assertEqual(len(self.store.list_sub_payments(claim)), 1)
        self.pay(claim, "100", "2027-02-12", "SPAY405")
        self.assertEqual(len(self.store.list_sub_payments(claim)), 2)

    def test_checklist_evidence_over_limit_refused_by_length(self):
        cid = self.main_contract()
        url = f"/contracts/{cid}/final-checklist/quantities"
        status, _, payload, _ = self.post(
            url, {"status": ["done"], "evidence_ref": ["E" * 50001], "recorded_date": ["2027-05-01"], "reason": [""]}
        )
        text = payload.decode()
        self.assertEqual(status, 400, text[:200])
        self.assertIn("50001", text)
        self.assertIn("50000", text)
        row = [r for r in self.store.list_final_checklist(cid) if r["item_key"] == "quantities"][0]
        self.assertNotEqual(row["status"], "done")
        # Exactly at the limit still records.
        status, _, payload, _ = self.post(
            url, {"status": ["done"], "evidence_ref": ["E" * 50000], "recorded_date": ["2027-05-01"], "reason": [""]}
        )
        self.assertEqual(status, 303, payload.decode()[:200])

    def test_ghost_sub_quantity_field_named_nothing_saved(self):
        cid = self.main_contract()
        sub = self.add_sub(cid, "SUB404G", "after_certification", 14, 5, "0.00", 0)
        self.add_item(sub, "S404G", "m2", 100, "100.00", "03.02")
        status, _, payload, headers = self.post(
            f"/subcontractors/{sub}/claims", {"period_from": ["2027-01-01"], "period_to": ["2027-01-31"]}
        )
        self.assertEqual(status, 303, payload.decode())
        claim = int(headers["Location"].rsplit("/", 1)[1])
        item = self.store.list_sub_items(sub)[0]["id"]
        status, _, payload, _ = self.post(f"/subclaims/{claim}/quantities", {f"qty_{item}": ["8"], "qty_999404": ["7"]})
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("999404", payload.decode())
        self.assertEqual(self.store.sub_claim_lines(claim), [])

    def test_ghost_alloc_and_garbage_as_of_named(self):
        cid = self.main_contract()
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/payments",
            {"reference": ["PAY404"], "date_paid": ["2027-02-10"], "amount": ["5"], "alloc_999404": ["5"]},
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("999404", payload.decode())
        self.assertEqual(self.store.list_payments(cid), [])
        for path in ("/portfolio?as_of=garbage404", "/workload?as_of=garbage404"):
            status, text = self.get(path)
            self.assertEqual(status, 400, (path, text[:200]))
            self.assertIn("as_of", text)
            self.assertIn("garbage404", text)
            self.assertNotIn("Invalid isoformat", text)


if __name__ == "__main__":
    unittest.main()

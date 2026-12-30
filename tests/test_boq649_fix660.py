"""BOQ scope after certified money, and strict typed-number forms.

A new BOQ item imported after a claim was submitted/certified would
enter certified money without an approved variation order.  Typed
numbers with malformed comma grouping, an exponent or underscores
were silently reinterpreted instead of refused by name.
"""

import unittest
from decimal import Decimal

from claimward.money import parse_decimal
from tests.review_blockers_base import ReviewBlockerBase

NEW_ITEM_CSV = b"code,description,unit,qty,rate\nE660,Extra work,m3,10,9999\n"


class ParseDecimalStrictFormTest(unittest.TestCase):
    def test_documented_forms_still_parse(self):
        self.assertEqual(parse_decimal("1,250"), Decimal("1250"))
        self.assertEqual(parse_decimal("1,25"), Decimal("1.25"))
        self.assertEqual(parse_decimal("12,5"), Decimal("12.5"))
        self.assertEqual(parse_decimal("1,250,000.75"), Decimal("1250000.75"))
        self.assertEqual(parse_decimal("١٬٢٥٠٫٥"), Decimal("1250.5"))
        self.assertEqual(parse_decimal("١٠"), Decimal("10"))
        self.assertEqual(parse_decimal("+5"), Decimal("5"))
        self.assertEqual(parse_decimal("-1,250.5"), Decimal("-1250.5"))
        self.assertEqual(parse_decimal(0.1), Decimal("0.1"))

    def test_malformed_grouping_exponent_underscore_refused_named(self):
        for raw in ("1,2,3", "12,34,56", "1,2,300.5", "3e5", "1E2", "3_000_00", "1_000"):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError) as caught:
                    parse_decimal(raw, "contract_amount")
                self.assertIn("contract_amount", str(caught.exception))
                self.assertIn(raw, str(caught.exception))


class BoqAfterCertifiedTest(ReviewBlockerBase):
    def _preview_new_item(self, cid):
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("extra660.csv", NEW_ITEM_CSV)},
        )
        return status, payload.decode()

    def test_new_boq_item_after_certified_refused_named_nothing_imported(self):
        cid = self.create_contract()
        self.import_boq(cid)
        claim_id = self.create_claim(cid, {"A": 10}, ("2027-01-01", "2027-01-31"))
        self.certify(claim_id)
        before = [i["code"] for i in self.store.list_items(cid)]

        status, text = self._preview_new_item(cid)
        self.assertNotEqual(status, 303, text)
        self.assertIn("0 imported", text)
        self.assertIn("variation", text.lower())
        self.assertEqual([i["code"] for i in self.store.list_items(cid)], before)

    def test_preview_created_before_certify_cannot_apply_after(self):
        cid = self.create_contract()
        self.import_boq(cid)
        status, text = self._preview_new_item(cid)
        self.assertEqual(status, 200, text)
        preview_id = text.split("name='preview_id' value='")[1].split("'")[0]

        claim_id = self.create_claim(cid, {"A": 10}, ("2027-01-01", "2027-01-31"))
        self.certify(claim_id)

        status, _, payload, _ = self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertNotEqual(status, 303, payload.decode())
        self.assertIn("0 imported", payload.decode())
        self.assertNotIn("E660", [i["code"] for i in self.store.list_items(cid)])

    def test_second_boq_file_before_any_submission_still_imports(self):
        cid = self.create_contract()
        self.import_boq(cid)
        status, text = self._preview_new_item(cid)
        self.assertEqual(status, 200, text)
        preview_id = text.split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, headers = self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303, payload.decode())
        self.assertIn("imported=1", headers["Location"])
        self.assertIn("E660", [i["code"] for i in self.store.list_items(cid)])


if __name__ == "__main__":
    unittest.main()

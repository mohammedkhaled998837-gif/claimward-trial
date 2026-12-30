"""Subcontractor written-text caps: a paste accident in the scope, an
item, a deduction's remedial action / reference / duplicate note, or a
written reason (withdraw deduction, reverse payment, supersede claim)
is refused by name with its actual length, like every other name and
written text in the program; nothing is saved or changed.  At the
limit the same entry records.
"""

from __future__ import annotations

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_hand_calculation import CONTRACT_FORM

OVER_TEXT = "ن" * 50001
AT_TEXT = "ن" * 50000
OVER_NAME = "R" * 301
AT_NAME = "R" * 300


class SubcontractorTextCapsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)
        form = dict(CONTRACT_FORM)
        form["csrf_token"] = [self.app.csrf_token]
        status, _, payload, headers = self.app.handle("POST", "/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self) -> None:
        self.store.close()

    def make_sub(self, **overrides: str) -> int | None:
        fields = {
            "code": "SUB-CAP",
            "name_ar": "مقاول باطن",
            "name_en": "Sub Cap",
            "scope_ar": "نطاق",
            "scope_en": "scope",
        }
        fields.update(overrides)
        return self.store.create_subcontract(self.cid, fields)

    def make_claim_with_item(self) -> tuple[int, int, int]:
        sub_id = self.make_sub()
        assert sub_id is not None
        item_id = self.store.add_sub_item(
            sub_id,
            {
                "code": "S1",
                "description_ar": "بند",
                "description_en": "item",
                "unit": "m2",
                "contract_qty": Decimal("100"),
                "rate": Decimal("50"),
                "main_item_code": "03.02",
            },
        )
        assert item_id is not None
        claim_id = self.store.create_sub_claim(sub_id, "2027-01-01", "2027-01-31")
        assert claim_id is not None
        return sub_id, item_id, claim_id

    def deduction_fields(self, **overrides: object) -> dict[str, object]:
        fields: dict[str, object] = {
            "kind": "back_charge",
            "item_code": "",
            "qty": Decimal("0"),
            "amount": Decimal("100"),
            "reason": "damaged work",
            "notice_date": "2027-01-10",
            "remedial_action": "repair it",
            "reference": "DED-1",
        }
        fields.update(overrides)
        return fields

    def test_scope_over_limit_named_at_once_nothing_saved(self) -> None:
        with self.assertRaises(ValueError) as caught:
            self.make_sub(scope_ar=OVER_TEXT, scope_en=OVER_TEXT)
        message = str(caught.exception)
        self.assertIn("scope_ar", message)
        self.assertIn("scope_en", message)
        self.assertIn("50001", message)
        self.assertEqual(self.store.list_subcontracts(self.cid), [])
        sub_id = self.make_sub(scope_ar=AT_TEXT, scope_en=AT_TEXT)
        self.assertIsNotNone(sub_id)

    def test_item_text_over_limit_named_at_once_nothing_saved(self) -> None:
        sub_id = self.make_sub()
        assert sub_id is not None
        with self.assertRaises(ValueError) as caught:
            self.store.add_sub_item(
                sub_id,
                {
                    "code": OVER_NAME,
                    "description_ar": OVER_TEXT,
                    "description_en": OVER_TEXT,
                    "unit": OVER_NAME,
                    "contract_qty": Decimal("10"),
                    "rate": Decimal("5"),
                    "main_item_code": OVER_NAME,
                },
            )
        message = str(caught.exception)
        for label in ("code", "description_ar", "description_en", "unit", "main_item_code"):
            self.assertIn(label, message)
        self.assertIn("301", message)
        self.assertIn("50001", message)
        self.assertEqual(self.store.list_sub_items(sub_id), [])
        item_id = self.store.add_sub_item(
            sub_id,
            {
                "code": AT_NAME,
                "description_ar": AT_TEXT,
                "description_en": AT_TEXT,
                "unit": AT_NAME,
                "contract_qty": Decimal("10"),
                "rate": Decimal("5"),
                "main_item_code": AT_NAME,
            },
        )
        self.assertIsNotNone(item_id)

    def test_sheet_reference_over_limit_refused_nothing_saved(self) -> None:
        _sub_id, item_id, claim_id = self.make_claim_with_item()
        with self.assertRaises(ValueError) as caught:
            self.store.set_sub_quantities(claim_id, {item_id: (Decimal("10"), OVER_NAME)})
        self.assertIn("sheet", str(caught.exception))
        self.assertIn("301", str(caught.exception))
        self.assertEqual(self.store.sub_claim_lines(claim_id), [])
        self.store.set_sub_quantities(claim_id, {item_id: (Decimal("10"), AT_NAME)})
        self.assertEqual(len(self.store.sub_claim_lines(claim_id)), 1)

    def test_deduction_written_fields_over_limit_named_at_once(self) -> None:
        _sub_id, _item_id, claim_id = self.make_claim_with_item()
        with self.assertRaises(ValueError) as caught:
            self.store.add_sub_deduction(
                claim_id,
                self.deduction_fields(
                    remedial_action=OVER_TEXT,
                    reference=OVER_NAME,
                    duplicate_note=OVER_TEXT,
                ),
            )
        message = str(caught.exception)
        self.assertIn("remedial_action", message)
        self.assertIn("reference", message)
        self.assertIn("duplicate_note", message)
        self.assertEqual(self.store.list_sub_deductions(claim_id), [])
        deduction_id = self.store.add_sub_deduction(
            claim_id,
            self.deduction_fields(
                remedial_action=AT_TEXT,
                reference=AT_NAME,
                duplicate_note=AT_TEXT,
            ),
        )
        self.assertIsNotNone(deduction_id)

    def test_withdraw_deduction_reason_over_limit_nothing_changes(self) -> None:
        _sub_id, _item_id, claim_id = self.make_claim_with_item()
        deduction_id = self.store.add_sub_deduction(claim_id, self.deduction_fields())
        assert deduction_id is not None
        with self.assertRaises(ValueError) as caught:
            self.store.delete_sub_deduction(deduction_id, OVER_TEXT)
        self.assertIn("50001", str(caught.exception))
        row = self.store.list_sub_deductions(claim_id)[0]
        self.assertFalse(row["withdrawn_reason"])
        self.store.delete_sub_deduction(deduction_id, AT_TEXT)
        row = self.store.list_sub_deductions(claim_id)[0]
        self.assertEqual(len(row["withdrawn_reason"]), 50000)

    def test_reverse_payment_and_supersede_reasons_over_limit(self) -> None:
        _sub_id, _item_id, claim_id = self.make_claim_with_item()
        self.store.set_sub_claim_status(claim_id, "certified")
        payment_id = self.store.add_sub_payment(claim_id, Decimal("100"), "2027-02-01", "PAY-1")
        assert payment_id is not None
        with self.assertRaises(ValueError) as caught:
            self.store.reverse_sub_payment(payment_id, OVER_TEXT)
        self.assertIn("50001", str(caught.exception))
        self.assertFalse(self.store.list_sub_payments(claim_id)[0]["reversed"])
        with self.assertRaises(ValueError) as caught:
            self.store.supersede_sub_claim(claim_id, OVER_TEXT)
        self.assertIn("50001", str(caught.exception))
        claim = self.store.get_sub_claim(claim_id)
        assert claim is not None
        self.assertEqual(claim["status"], "certified")
        self.store.reverse_sub_payment(payment_id, AT_TEXT, "2027-02-02")
        self.assertTrue(self.store.list_sub_payments(claim_id)[0]["reversed"])
        new_id = self.store.supersede_sub_claim(claim_id, AT_TEXT)
        self.assertIsNotNone(new_id)

    def test_over_limit_reasons_refused_on_screen_not_server_error(self) -> None:
        _sub_id, _item_id, claim_id = self.make_claim_with_item()
        self.store.set_sub_claim_status(claim_id, "certified")
        payment_id = self.store.add_sub_payment(claim_id, Decimal("100"), "2027-02-01", "PAY-2")
        assert payment_id is not None
        for path in (
            f"/subclaims/{claim_id}/supersede",
            f"/subclaims/{claim_id}/payments/{payment_id}/reverse",
        ):
            form = {"csrf_token": [self.app.csrf_token], "reason": [OVER_TEXT]}
            status, _, payload, _ = self.app.handle("POST", path, form)
            self.assertEqual(status, 400, payload.decode()[:500])
            self.assertIn("50001", payload.decode())
        claim = self.store.get_sub_claim(claim_id)
        assert claim is not None
        self.assertEqual(claim["status"], "certified")
        self.assertFalse(self.store.list_sub_payments(claim_id)[0]["reversed"])


if __name__ == "__main__":
    unittest.main()

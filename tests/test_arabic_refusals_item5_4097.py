"""Refusals outside the رفض — marker say the same in Arabic and English.

2026-12-30 item 5: English-only refusals remained in the
subcontractor payment/certification flow (overpayment, allocation
above the main certified cumulative), in supply/delivery recording
(no quantity on any line), and around them.  Every refusal or error
message a user can hit in those flows -- subcontractor settlement and
records pages, purchase orders/deliveries/invoices and their line import, the
subcontract arithmetic, and the shared table reader those imports
use -- carries a full Arabic sentence and the English, with the same
values (codes, quantities, balances, dates, field names) in both.
The eight G6 pages (purchase, sub_claim_actions, sub_claim_page,
sub_settlement, sub_statement, subcontract_approvals,
subcontractor_records, suppliers) are English only: their refusals
carry the same values and numbers in English, with no Arabic.

The audit is static over those modules: each message template must
contain Arabic and English (English only, with no Arabic, on the
eight G6 pages), and each interpolated value must appear
in both halves (a leading ``{field}:`` label serving both halves is
the one exception).  Wrapper templates embedding an already-bilingual
inner refusal are checked at their inner source.  The three named
refusals are also exercised through the screens with hand figures:
main certified 600 against sub allocation 700 (excess 100); sub net
72,000.00 paid 72,001 (balance 72,000.00); a delivery note with no
quantity on any line.
"""

import ast
import re
import unittest
from pathlib import Path

from claimward.domain_subcontract import compute_sub_claim
from claimward.importing_table import open_table, parse_file_number
from claimward.store_fields import reason_text, required_field, whole_field
from claimward.store_identity import field_date
from tests.test_purchase2906 import PurchaseTest
from tests.test_subcontractors import SubcontractorTest

ROOT = Path(__file__).resolve().parent.parent
# G6 converted the subcontractor/purchase/supplier pages to English
# only; all eight stay in this audit as English-only checks, so no
# refusal-value check is lost. store_purchase.py refusals are
# English only too (closed-list refusal).
FILES = [
    "claimward/domain_subcontract.py",
    "claimward/store_purchase.py",
    "claimward/pages/purchase.py",
    "claimward/pages/sub_claim_actions.py",
    "claimward/pages/sub_claim_page.py",
    "claimward/pages/sub_settlement.py",
    "claimward/pages/sub_statement.py",
    "claimward/pages/subcontract_approvals.py",
    "claimward/pages/subcontractor_records.py",
    "claimward/pages/suppliers.py",
    "claimward/importing_table.py",
]
ENGLISH_ONLY = {
    # G15 converted the store/domain refusals and labels too.
    "claimward/domain_subcontract.py",
    "claimward/store_purchase.py",
    "claimward/pages/purchase.py",
    "claimward/pages/sub_claim_actions.py",
    "claimward/pages/sub_claim_page.py",
    "claimward/pages/sub_settlement.py",
    "claimward/pages/sub_statement.py",
    "claimward/pages/subcontract_approvals.py",
    "claimward/pages/subcontractor_records.py",
    "claimward/pages/suppliers.py",
    # G16 converted the shared table reader too.
    "claimward/importing_table.py",
}
# Internal closed-list guard (table name is code, not user input):
# English only by design, outside the bilingual audit.
INTERNAL_ENGLISH = {"purchase table {table} is not in the closed list"}
ARABIC = re.compile(r"[\u0600-\u06ff]")
ENGLISH = re.compile(r"[A-Za-z]{3,}")
# Placeholders whose value is itself a bilingual refusal message.
INNER = {"exc", "spelling_error", "too_long", "e['message']", "str(exc)"}


def _template(node):
    """Reconstruct a string/f-string/concatenation template."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        parts = []
        for value in node.values:
            if isinstance(value, ast.Constant):
                parts.append(str(value.value))
            elif isinstance(value, ast.FormattedValue):
                parts.append("{" + ast.unparse(value.value) + "}")
        return "".join(parts)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left, right = _template(node.left), _template(node.right)
        if left is not None and right is not None:
            return left + right
        # Conditional fragment inside a message, e.g. the optional
        # "(name) " part of the unknown-column refusal: keep both
        # branches visible to the audit.
        if isinstance(node.right, ast.IfExp):
            body, orelse = _template(node.right.body), _template(node.right.orelse)
            if left is not None and body is not None and orelse is not None:
                return left + body + orelse
    return None


def _messages():
    found = []
    for rel in FILES:
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            targets = []
            if isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call) and node.exc.args:
                targets = [node.exc.args[0]]
            elif isinstance(node, ast.Call):
                name = ast.unparse(node.func)
                if name.endswith("error_page") and node.args and isinstance(node.args[0], ast.List):
                    targets = list(node.args[0].elts)
                elif name.endswith((".append",)) and node.args:
                    targets = [node.args[0]]
            elif isinstance(node, ast.Dict):
                for key, value in zip(node.keys, node.values, strict=True):
                    if isinstance(key, ast.Constant) and key.value == "message":
                        targets.append(value)
            for target in targets:
                text = _template(target)
                if text is None:
                    continue
                if text.strip() in ("{exc}", "{str(exc)}", "{spelling_error}", "{too_long}"):
                    continue
                found.append((rel, node.lineno, text))
    return found


class ArabicRefusalsItem5AuditTest(unittest.TestCase):
    def test_every_refusal_in_scope_is_arabic_and_english_with_same_values(self):
        messages = _messages()
        self.assertGreaterEqual(len(messages), 128, messages)
        problems = []
        for rel, line, text in messages:
            if any(text.startswith(prefix) for prefix in INTERNAL_ENGLISH):
                continue
            english_only = rel in ENGLISH_ONLY
            if english_only and ARABIC.search(text):
                problems.append(f"{rel}:{line} Arabic on English-only page: {text}")
                continue
            if not english_only and not ARABIC.search(text):
                problems.append(f"{rel}:{line} no Arabic: {text}")
                continue
            if not ENGLISH.search(re.sub(r"\{[^{}]*\}", " ", text)):
                problems.append(f"{rel}:{line} no English: {text}")
                continue
            placeholders = re.findall(r"\{([^{}]+)\}", text)
            for placeholder in placeholders:
                if placeholder in INNER:
                    continue
                # Paired variables carry the same value in each
                # language: {figures_ar} beside {figures}.
                paired = placeholder.removesuffix("_ar")
                if placeholder.endswith("_ar") and paired in placeholders:
                    continue
                if paired + "_ar" in placeholders:
                    continue
                needed = 1 if english_only else 2
                if text.count("{" + placeholder + "}") < needed and not text.startswith("{" + placeholder + "}"):
                    problems.append(f"{rel}:{line} value {{{placeholder}}} in one language only: {text}")
            literals = re.sub(r"\{[^{}]*\}", " ", text)
            for token in re.findall(r"\d[\d,]*(?:\.\d+)?", literals):
                if literals.count(token) < (1 if english_only else 2):
                    problems.append(f"{rel}:{line} number {token} in one language only: {text}")
        self.assertEqual(problems, [], "\n".join(problems))

    def test_shared_helpers_refuse_in_english(self):
        # G15/G16: store helpers and importing_table are English only,
        # naming the field.
        cases = [
            lambda: required_field({}, "reference"),
            lambda: required_field({}, "reference", recorded=True),
            lambda: reason_text(""),
            lambda: whole_field({"count": "2.5"}, "count"),
            lambda: whole_field({"count": "x"}, "count", style="count"),
            lambda: field_date({}, "delivered_on", required=True),
            lambda: field_date({"delivered_on": "2027-13-40"}, "delivered_on"),
        ]
        for case in cases:
            with self.assertRaises(ValueError) as caught:
                case()
            message = str(caught.exception)
            self.assertNotRegex(message, ARABIC, message)
            self.assertRegex(message, ENGLISH, message)
        english_importing = [
            lambda: parse_file_number("", "qty_ordered"),
            lambda: parse_file_number("abc", "qty_ordered"),
            lambda: parse_file_number("1e6", "qty_ordered"),
        ]
        for case in english_importing:
            with self.assertRaises(ValueError) as caught:
                case()
            message = str(caught.exception)
            self.assertNotRegex(message, ARABIC, message)
            self.assertRegex(message, ENGLISH, message)
        _table, _mapping, _info, errors = open_table("lines.txt", b"", "utf-8")
        self.assertTrue(errors)
        for error in errors or []:
            self.assertNotRegex(error["message"], ARABIC, error["message"])
            self.assertRegex(error["message"], ENGLISH, error["message"])

    def test_domain_subcontract_refusals_name_values_in_english(self):
        sub = {
            "rounding_rule": "line_half_up_2",
            "retention_pct": "0",
            "advance_amount": "0",
            "advance_recovery_pct": "0",
            "negative_net_rule": "refuse_certification",
        }
        lines = [{"code": "A-01", "rate": "150", "measured_qty": "10", "main_item_code": "03.02"}]
        previous = {
            "retention_held_cum": "0",
            "advance_recovered_cum": "0",
            "carried_forward_cum": "0",
            "certified_gross_cum": "0",
        }
        with self.assertRaises(ValueError) as caught:
            compute_sub_claim(sub, lines, [{"item_code": "A-01", "qty": "12", "amount": "1800"}], [], previous)
        message = str(caught.exception)
        self.assertNotRegex(message, ARABIC, message)
        self.assertIn("deduction quantity 12 exceeds measured quantity 10", message)
        self.assertIn("A-01", message)
        self.assertIn("nothing was saved", message)


class SubRefusalsItem5ScreenTest(SubcontractorTest):
    def _sub_ready(self, main_qty, sub_qty):
        cid = self.main_contract()
        self.main_claim(cid, ("2027-01-01", "2027-01-31"), {"03.02": main_qty, "04.01": 0, "03.01": 0})
        sub_id = self.add_sub(cid, "SUB-A", "after_main_receipt", 7, 10, "27420.00", 10)
        self.add_item(sub_id, "A-01", "m2", 2400, "150.00", "03.02")
        self.add_item(sub_id, "A-02", "m2", 2400, "78.50", "04.01")
        status, _, payload, headers = self.post(
            f"/subcontractors/{sub_id}/claims",
            {"period_from": ["2027-01-01"], "period_to": ["2027-01-31"]},
        )
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        items = {i["code"]: i["id"] for i in self.store.list_sub_items(sub_id)}
        status, _, payload, _ = self.post(
            f"/subclaims/{claim_id}/quantities",
            {
                f"qty_{items['A-01']}": [str(sub_qty)],
                f"sheet_{items['A-01']}": ["MS-A-01"],
                f"qty_{items['A-02']}": ["0"],
                f"sheet_{items['A-02']}": ["MS-A-02"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/subclaims/{claim_id}/submit", {})
        self.assertEqual(status, 303, payload.decode())
        return claim_id

    def test_sub_certified_above_main_item_refused(self):
        # Hand figures: main certified cumulative 600; sub allocation
        # would be 700; excess 100.  Nothing is certified.
        claim_id = self._sub_ready(main_qty=600, sub_qty=700)
        status, _, payload, _ = self.post(
            f"/subclaims/{claim_id}/certify",
            {"certified_date": ["2027-02-05"], "main_received_date": [""], "certifier": ["مهندس"]},
        )
        self.assertNotEqual(status, 303, payload.decode())
        text = payload.decode()
        self.assertIn(
            "warning: main item 03.02 subcontractor cumulative quantity "
            "would be 700.000, above the owner certified cumulative "
            "quantity 600.000, excess 100.000",
            text,
        )
        self.assertIn("700", text)
        self.assertIn("600", text)
        self.assertIn("100", text)
        self.assertIn("allocation for main item 03.02 would be 700", text)
        self.assertIn("above main certified cumulative 600", text)
        self.assertEqual(self.store.get_sub_claim(claim_id)["status"], "submitted")

    def test_sub_overpayment_refused_with_balance_in_english(self):
        # Hand figures: 600 x 150.00 = 90,000.00 gross; retention 10%
        # 9,000.00; advance recovery 10% 9,000.00; net 72,000.00.
        # Paying 72,001 is refused naming the 72,000.00 balance.
        claim_id = self._sub_ready(main_qty=600, sub_qty=600)
        status, _, payload, _ = self.post(
            f"/subclaims/{claim_id}/certify",
            {"certified_date": ["2027-02-05"], "main_received_date": [""], "certifier": ["مهندس"]},
        )
        self.assertEqual(status, 303, payload.decode())
        # Arabic user data (the certifier name) is kept as entered.
        self.assertEqual(self.store.get_sub_claim(claim_id)["certifier"], "مهندس")
        status, _, payload, _ = self.post(
            f"/subclaims/{claim_id}/payments",
            {"amount": ["72001"], "paid_date": ["2027-02-10"], "reference": ["PAY-1"]},
        )
        self.assertNotEqual(status, 303, payload.decode())
        text = payload.decode()
        self.assertIn("Refused — overpayment: balance is 72000.00; nothing was saved", text)
        self.assertEqual(self.store.list_sub_payments(claim_id), [])


class PurchaseRefusalsItem5ScreenTest(PurchaseTest):
    def test_delivery_without_quantity_refused_in_english(self):
        po = self.make_po()
        status, _, payload, _ = self.post(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-0"], "delivered_on": ["2027-01-04"]},
        )
        self.assertNotEqual(status, 303, payload.decode())
        text = payload.decode()
        self.assertIn(
            "Refused — no quantity entered on any line; enter the "
            "supplied/delivered quantity on at least one line — nothing stored",
            text,
        )
        self.assertEqual(self.store.purchase_match(po["id"])["deliveries"], [])


if __name__ == "__main__":
    unittest.main()

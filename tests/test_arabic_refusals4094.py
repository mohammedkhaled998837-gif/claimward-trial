"""Arabic refusal text says the same thing as the English (2026-12-30).

Every refusal that starts with the Arabic refusal marker carries a
full Arabic sentence first, then the English.  The Arabic is not a
generic category: every value shown in the English -- item code,
line/row number, quantities, field name, status, limit -- appears in
the Arabic too, so a reader of only the Arabic knows exactly what
was refused and why (duplicate item and its first row, cumulative
against previous + current with all three numbers, a count that is
not a number, a negative quantity with no reason in the notes,
idle_hours over the total, a missing measurement-book line, a kind
that is not add/deduct, an unknown delay_kind, a value sitting in a
column with no header).

The audit is static over the refusal modules: for each message
template it splits the Arabic from the English and checks that each
interpolated value, each number and each field/choice name in the
English also appears in the Arabic, and that no generic category
phrase survives.  Wrapper messages that embed an already-bilingual
inner refusal ({exc} / joined inner errors) are checked by their
inner source instead.
"""

import ast
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = [
    "claimward/pages/materials.py",
    "claimward/importing_measurements.py",
    "claimward/store_materials.py",
    "claimward/store_measure_book.py",
    "claimward/store_site_diary.py",
    "claimward/store_site_diary_import.py",
    "claimward/store_subcontractors.py",
]
GENERIC = [
    "خانة مطلوبة أو اختيار ناقص",
    "رقم برّه الحد المسموح",
    "مش موجود أو مش من العقد ده",
    "مسجل قبل كده أو مكرر",
    "حالة السجل ما تسمحش",
    "أعمدة الملف مش مظبوطة",
    "الأرقام مش متطابقة",
    "الكود مسجل قبل كده",
    "عدّى الحد المسموح",
    "تاريخ مش مظبوط",
]
# Placeholders whose value is itself a bilingual refusal message.
INNER = {"exc", "name_errors", "text_errors", "sheet_errors"}


def _template(node):
    """Reconstruct a string/f-string template; placeholders as {src}."""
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
    return None


def _messages():
    found = []
    for rel in FILES:
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        nested = {id(part) for joined in ast.walk(tree) if isinstance(joined, ast.JoinedStr) for part in joined.values}
        for node in ast.walk(tree):
            if id(node) in nested:
                continue
            text = _template(node)
            if text and text.startswith("رفض —"):
                found.append((rel, node.lineno, text))
    return found


class ArabicRefusals4094Test(unittest.TestCase):
    def test_every_value_in_english_appears_in_arabic(self):
        messages = _messages()
        self.assertGreaterEqual(len(messages), 99, messages)
        problems = []
        for rel, line, text in messages:
            for phrase in GENERIC:
                if phrase in text:
                    problems.append(f"{rel}:{line} generic category {phrase!r}: {text}")
            if ". " not in text:
                problems.append(f"{rel}:{line} no Arabic/English split: {text}")
                continue
            arabic, english = text.split(". ", 1)
            # Interpolated values.
            for placeholder in re.findall(r"\{([^{}]+)\}", english):
                name = placeholder.split("[")[0].split(".")[0].strip()
                if name in INNER:
                    continue
                if "{" + placeholder + "}" not in arabic:
                    problems.append(f"{rel}:{line} value {{{placeholder}}} not in Arabic: {text}")
            # Literal numbers and field/choice names in the English.
            english_literals = re.sub(r"\{[^{}]*\}", " ", english)
            for token in re.findall(r"\d[\d,]*(?:\.\d+)?", english_literals):
                if token not in arabic:
                    problems.append(f"{rel}:{line} number {token} not in Arabic: {text}")
            for token in re.findall(r"[a-z]+(?:_[a-z]+)+", english_literals):
                if token not in arabic:
                    problems.append(f"{rel}:{line} name {token} not in Arabic: {text}")
        self.assertEqual(problems, [], "\n".join(problems))

    def test_named_examples_say_the_real_reason_in_arabic(self):
        joined = "\n".join(text for _rel, _line, text in _messages())
        # Duplicate measurement: item repeated, first row named.
        self.assertIn("متكرر في ملف الحصر", joined)
        self.assertIn("أول مرة في سطر", joined)
        # Cumulative != previous + current, three numbers.
        self.assertIn("التراكمي", joined)
        self.assertIn("السابق المعتمد", joined)
        # Count that is not a number.
        self.assertIn("مش رقم", joined)
        # Negative without a reason: write it in the notes.
        self.assertIn("اكتب سبب السالب في الملاحظات", joined)
        # idle_hours over the total / missing book line / kinds.
        self.assertIn("idle_hours", joined)
        self.assertIn("سطر دفتر الحصر مش موجود", joined)
        self.assertIn("add أو deduct", joined)
        self.assertIn("delay_kind", joined)
        # Value in a column with no header.
        self.assertIn("عمود من غير عنوان", joined)


if __name__ == "__main__":
    unittest.main()

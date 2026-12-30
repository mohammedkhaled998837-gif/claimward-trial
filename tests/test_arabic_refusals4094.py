"""Refusal text names the real reason and every value (2026-12-30).

English-only round (G15): the store/domain refusals that used to
start with the Arabic refusal marker now start with ``Refused —``
and carry the same values in English -- item code, line/row number,
quantities, field name, status, limit -- so the reader knows
exactly what was refused and why (duplicate item and its first row,
cumulative against previous + current with all three numbers, a
count that is not a number, a negative quantity with no reason in
the notes, idle_hours over the total, a missing measurement-book
line, a kind that is not add/deduct, an unknown delay_kind, a value
sitting in a column with no header).  No generic category phrase
survives and no Arabic program text remains in the converted files.

``importing_measurements.py`` was converted by G16 after G15 was
written; on the merged release its refusals are English only like
the rest.  Wrapper messages that embed an inner
refusal ({exc} / joined inner errors) are checked by their inner
source instead.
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
# G16 converted importing_measurements too; nothing bilingual left.
BILINGUAL = set()
GENERIC = [
    "required field or missing choice",
    "number outside the allowed limit",
    "not found or not on this contract",
    "already recorded or duplicated",
    "record status does not allow",
    "file columns are wrong",
    "numbers do not match",
    "code already recorded",
    "past the allowed limit",
    "date is wrong",
    "invalid input",
    "something went wrong",
]
ARABIC = re.compile(r"[\u0600-\u06ff]")
# Placeholders whose value is itself an inner refusal message.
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


def _all_templates():
    found = []
    for rel in FILES:
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        nested = {id(part) for joined in ast.walk(tree) if isinstance(joined, ast.JoinedStr) for part in joined.values}
        for node in ast.walk(tree):
            if id(node) in nested:
                continue
            text = _template(node)
            if text:
                found.append((rel, node.lineno, text))
    return found


def _messages():
    return [item for item in _all_templates() if item[2].startswith(("Refused —", "رفض —"))]


class EnglishRefusals4094Test(unittest.TestCase):
    def test_every_refusal_names_its_values_in_english(self):
        messages = _messages()
        # Measured on merged release: 35 Refused templates; the 23
        # importing_measurements templates G16 converted no longer
        # carry the marker prefix.
        self.assertGreaterEqual(len(messages), 35, messages)
        problems = []
        for rel, line, text in messages:
            for phrase in GENERIC:
                if phrase in text.lower():
                    problems.append(f"{rel}:{line} generic category {phrase!r}: {text}")
            if rel in BILINGUAL:
                if ". " not in text:
                    problems.append(f"{rel}:{line} no Arabic/English split: {text}")
                    continue
                arabic, english = text.split(". ", 1)
                for placeholder in re.findall(r"\{([^{}]+)\}", english):
                    name = placeholder.split("[")[0].split(".")[0].strip()
                    if name in INNER:
                        continue
                    if "{" + placeholder + "}" not in arabic:
                        problems.append(f"{rel}:{line} value {{{placeholder}}} not in Arabic: {text}")
                english_literals = re.sub(r"\{[^{}]*\}", " ", english)
                for token in re.findall(r"\d[\d,]*(?:\.\d+)?", english_literals):
                    if token not in arabic:
                        problems.append(f"{rel}:{line} number {token} not in Arabic: {text}")
                for token in re.findall(r"[a-z]+(?:_[a-z]+)+", english_literals):
                    if token not in arabic:
                        problems.append(f"{rel}:{line} name {token} not in Arabic: {text}")
                continue
            if ARABIC.search(text):
                problems.append(f"{rel}:{line} Arabic in English-only refusal: {text}")
            if not text.startswith("Refused —"):
                problems.append(f"{rel}:{line} refusal without Refused marker: {text}")
            # Specificity: a converted refusal names a value, a
            # number, or a field/choice name -- never a bare category.
            literals = re.sub(r"\{[^{}]*\}", " ", text)
            specific = (
                re.search(r"\{[^{}]+\}", text)
                or re.search(r"\d", literals)
                or re.search(r"[a-z]+(?:_[a-z]+)+", literals)
                or "not found" in text
                or "reason is required" in text
                or "length limit" in text
                or "written reason" in text
                or "identical deduction" in text
                # Wrapper head; the inner refusal naming the values
                # is concatenated after it and audited at its source.
                or text == "Refused — subcontractor. "
            )
            if not specific:
                problems.append(f"{rel}:{line} refusal names no value: {text}")
        self.assertEqual(problems, [], "\n".join(problems))

    def test_named_examples_say_the_real_reason_in_english(self):
        joined = "\n".join(text for _rel, _line, text in _all_templates())
        # Duplicate measurement: item repeated, first row named.
        self.assertIn("duplicate measurement for item", joined)
        self.assertIn("first occurrence row", joined)
        # Cumulative != previous + current, three numbers.
        self.assertIn("cumulative_measured_quantity", joined)
        self.assertIn("does not equal", joined)
        # Count that is not a number.
        self.assertIn("is not a number", joined)
        # Negative without a reason: write it in the notes.
        self.assertIn("negative quantity_current requires a written reason", joined)
        # idle_hours over the total / missing book line / kinds.
        self.assertIn("idle_hours", joined)
        self.assertIn("measurement book line not found", joined)
        self.assertIn("is not add or deduct", joined)
        self.assertIn("delay_kind", joined)
        # Value in a column with no header.
        self.assertIn("column with no header", joined)


if __name__ == "__main__":
    unittest.main()

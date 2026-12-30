"""Published BOQ shape (fixtures/published/README.md): title rows, a
summary/total block, a repeated header, section rows between items and
headers as a real tender writes them — ``Description of Work``,
``Est Qty``, ``Rate ($) (GST Ex)``.  Rows here are ours; the shape is
the published file's.  Section/total/repeated-header rows are the
user's decision, never silently skipped or imported as items."""

import unittest
from decimal import Decimal

from claimward import importing

D = Decimal

HEADER = 'Item,Description of Work,Est Qty,Unit,"Rate ($)\n(GST Ex)","Amount ($)\n(GST Ex)"\n'

PRICED = (
    "Contract No,ESC-EXAMPLE\n"
    "Description,Replacement fencing example\n"
    "Tenderer,\n"
    "Please Note: green cells must be completed\n" + HEADER + "A,Replacement fencing example,,,,1000\n"
    ",,TOTAL CONTRACT AMOUNT,,,1000\n"
    '"This schedule is NOT a Bill of Quantities, see conditions"\n'
    "Item No,Description of Work,Est Qty,Unit,"
    '"Rate ($)\n(GST Ex)","Amount ($)\n(GST Ex)"\n'
    ",SITE PREPARATION,,,,\n"
    "1,Site establishment,1,Item,400,400\n"
    ",Excavation works,,,,\n"
    "2,Excavation posts,74,m3,5,370\n"
    "3,Concrete posts,12,Nos.,19.1666666667,230\n"
    "TOTAL LUMP SUM AMOUNT for ITEM A,,,,,1000\n"
)

UNPRICED = (
    PRICED.replace(",400,400", ",,0")
    .replace(",5,370", ",,0")
    .replace(",19.1666666667,230", ",,0")
    .replace(",,,,1000", ",,,,0")
    .replace(",,,1000", ",,,0")
)


class PublishedBoqShapeTest(unittest.TestCase):
    def test_real_headers_sections_and_total_are_decisions(self):
        rows, errors, info = importing.parse_boq("published-shape.csv", PRICED.encode())
        self.assertEqual([r["code"] for r in rows], ["1", "2", "3"])
        self.assertEqual(info["header_line"], 5)
        self.assertTrue(all(e.get("kind") == "decision" for e in errors), errors)
        kinds = [e["decision"] for e in errors]
        self.assertIn("header_line", kinds)
        self.assertIn("section_row", kinds)
        self.assertIn("total_row", kinds)
        self.assertIn("repeated_header", kinds)
        total = sum(r["qty"] * r["rate"] for r in rows)
        self.assertEqual(total, D("1000.0000000004"))
        self.assertEqual(info["stated_totals"][-1][1], D("1000"))

    def test_unpriced_tender_rates_are_named_never_filled(self):
        rows, errors, _ = importing.parse_boq("published-shape.csv", UNPRICED.encode())
        self.assertEqual(rows, [])
        hard = [e for e in errors if e.get("kind") != "decision"]
        self.assertEqual(len(hard), 3)
        self.assertTrue(all("rate" in e["message"] and "missing" in e["message"] for e in hard), hard)

    def test_stated_total_mismatch_is_an_error(self):
        bad = PRICED.replace("TOTAL LUMP SUM AMOUNT for ITEM A,,,,,1000", "TOTAL LUMP SUM AMOUNT for ITEM A,,,,,999")
        rows, errors, _ = importing.parse_boq("published-shape.csv", bad.encode())
        hard = [e for e in errors if e.get("kind") != "decision"]
        self.assertEqual(len(rows), 3)
        self.assertEqual(len(hard), 1)
        self.assertIn("stated total 999", hard[0]["message"])


if __name__ == "__main__":
    unittest.main()

"""BOQ / measurement / deduction import: every error at once, row numbers,
nothing imported from a dirty file, Arabic and English headers."""

import io
import unittest
from decimal import Decimal

from claimward import importing

D = Decimal

CLEAN_CSV = """code,description,unit,qty,rate
101,حفر Excavation,m3,1200,85.50
102,خرسانة مسلحة Reinforced concrete,m3,450,6200
103,مباني طوب Brickwork,m2,800,320
"""

ARABIC_CSV = """رقم البند,البيان,الوحدة,الكمية,الفئة
201,عزل مائي,م2,250,180
202,دهانات,م2,900,95.25
"""

DIRTY_CSV = """code,description,unit,qty,rate
101,حفر,m3,1200,85.5
101,حفر مكرر,m3,10,85.5
102,,m3,450,6200
103,مباني,,800,320
104,لياسة,m2,-5,140
105,دهان,m2,300,abc
,بدون كود,m2,10,10
106,أرضيات,m2,,450
"""


class BoqImportTest(unittest.TestCase):
    def test_clean_csv_english_headers_arabic_digits(self):
        rows, errors, _info = importing.parse_boq("boq.csv", CLEAN_CSV.encode())
        self.assertEqual(errors, [])
        self.assertEqual(len(rows), 3)
        self.assertEqual(rows[2]["qty"], D("800"))
        self.assertEqual(rows[2]["rate"], D("320"))

    def test_arabic_indic_digits_in_file_are_reported_not_guessed(self):
        data = ("code,description,unit,qty,rate\n104,أعمال إضافية,m2,١٠٠,75\n").encode()
        rows, errors, _info = importing.parse_boq("boq.csv", data)
        self.assertEqual(rows, [])
        self.assertEqual(errors[0]["row"], 2)
        self.assertIn("ASCII", errors[0]["message"])

    def test_arabic_headers(self):
        rows, errors, _info = importing.parse_boq("boq.csv", ARABIC_CSV.encode())
        self.assertEqual(errors, [])
        self.assertEqual([r["code"] for r in rows], ["201", "202"])

    def test_dirty_file_reports_every_error_with_row_numbers(self):
        rows, errors, _info = importing.parse_boq("boq.csv", DIRTY_CSV.encode())
        by_row = {}
        for error in errors:
            by_row.setdefault(error["row"], []).append(error["message"])
        self.assertIn(3, by_row)  # duplicate code
        self.assertIn(4, by_row)  # missing description
        self.assertIn(5, by_row)  # missing unit
        self.assertIn(6, by_row)  # negative quantity
        self.assertIn(7, by_row)  # non-numeric rate
        self.assertIn(8, by_row)  # missing code
        self.assertIn(9, by_row)  # missing quantity
        self.assertTrue(any("duplicate" in m for m in by_row[3]))
        # Only the one clean row parses; the caller imports nothing.
        self.assertEqual([r["code"] for r in rows], ["101"])

    def test_duplicate_named_even_when_first_occurrence_invalid(self):
        # E1 row 2 has an empty
        # rate, E2 row 3 an empty quantity, E1 row 4 repeats the code.
        # All three errors must be named in one pass, so the user can
        # fix the file once instead of discovering the duplicate only
        # after fixing the empty cells.
        data = ("code,description,unit,qty,rate\nE1,حفر,m3,10,\nE2,خرسانة,m3,,500\nE1,حفر مكرر,m3,10,100\n").encode()
        rows, errors, _info = importing.parse_boq("boq.csv", data)
        by_row = {}
        for error in errors:
            by_row.setdefault(error["row"], []).append(error["message"])
        self.assertEqual(rows, [])
        self.assertEqual(sorted(by_row), [2, 3, 4])
        self.assertTrue(any("rate" in m for m in by_row[2]))
        self.assertTrue(any("quantity" in m for m in by_row[3]))
        self.assertTrue(any("duplicate item_code 'E1'" in m and "first occurrence row 2" in m for m in by_row[4]))
        self.assertEqual(len(errors), 3)

    def test_existing_code_is_an_error(self):
        rows, errors, _info = importing.parse_boq("boq.csv", CLEAN_CSV.encode(), existing_codes=["102"])
        self.assertTrue(any("already exists" in e["message"] for e in errors))

    def test_empty_file_never_succeeds(self):
        rows, errors, _info = importing.parse_boq("boq.csv", b"code,description,unit,qty,rate\n")
        self.assertEqual(rows, [])
        self.assertTrue(errors)

    def test_missing_column_named(self):
        rows, errors, _info = importing.parse_boq("boq.csv", b"code,description,qty\n1,x,2\n")
        self.assertEqual(rows, [])
        self.assertTrue(any("unit" in e["message"] for e in errors))
        self.assertTrue(any("rate" in e["message"] for e in errors))

    def test_xlsx_round_trip(self):
        import openpyxl

        workbook = openpyxl.Workbook()
        sheet = workbook.active
        sheet.append(["رقم البند", "البيان", "الوحدة", "الكمية", "الفئة"])
        sheet.append([301, "تسليح Rebar", "ton", 75.5, 42000])
        sheet.append([302, "شدات Formwork", "m2", 1100, 260])
        buffer = io.BytesIO()
        workbook.save(buffer)
        rows, errors, _info = importing.parse_boq("boq.xlsx", buffer.getvalue())
        self.assertEqual(errors, [])
        self.assertEqual(rows[0]["code"], "301")
        self.assertEqual(rows[0]["qty"], D("75.5"))
        self.assertEqual(rows[1]["rate"], D("260"))


class MeasurementImportTest(unittest.TestCase):
    def test_two_date_formats_and_sheet_fields(self):
        data = (
            "code,current_qty,location,dimensions,count,date,measured_by\n"
            "101,25.5,محور A,10x2.55,1,2027-01-31,أحمد\n"
            "102,40,محور B,8x5,2,31/01/2027,سارة\n"
        ).encode()
        rows, errors, _info = importing.parse_measurements("m.csv", data, ["101", "102"])
        self.assertEqual(errors, [])
        self.assertEqual(rows[0]["measured_on"], "2027-01-31")
        self.assertEqual(rows[1]["measured_on"], "2027-01-31")
        self.assertEqual(rows[0]["current_qty"], D("25.5"))

    def test_unknown_code_and_bad_date_reported_together(self):
        data = b"code,current_qty,date\n999,10,2027-01-31\n101,10,13/32/2027\n"
        rows, errors, _info = importing.parse_measurements("m.csv", data, ["101"])
        self.assertEqual(rows, [])
        self.assertEqual({e["row"] for e in errors}, {2, 3})


class DeductionImportTest(unittest.TestCase):
    def test_deduction_needs_reason(self):
        data = (
            "code,qty_deducted,amount_deducted,reason\n103,100,0,لياسة مرفوضة — rejected plaster\n102,0,5000,\n"
        ).encode()
        rows, errors, _info = importing.parse_deductions("d.csv", data, ["102", "103"])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["qty_deducted"], D("100"))
        self.assertEqual(errors[0]["row"], 3)
        self.assertIn("reason", errors[0]["message"])


if __name__ == "__main__":
    unittest.main()

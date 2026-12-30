"""Item code identity ignores letter case.

'D270' and ' d270 ' are one item, not two: a BOQ carrying both is a
duplicate (0 imported), a BOQ code differing only in case from an
existing contract item is refused, and a measurement/deduction naming
'd270' lands on the BOQ item 'D270' instead of splitting the item.
"""

import unittest
from decimal import Decimal

from claimward import importing

D = Decimal


class CodeCase270Test(unittest.TestCase):
    def test_boq_case_variant_duplicate_refused(self):
        data = ("code,description,unit,qty,rate\nD270,حفر,m3,10,100\n d270 ,حفر تاني,m3,5,100\n").encode()
        rows, errors, _ = importing.parse_boq("b.csv", data)
        # Caller imports 0 when errors exist; the duplicate row
        # itself must never be among the returned rows.
        self.assertEqual([r["code"] for r in rows], ["D270"])
        self.assertTrue(any(e["row"] == 3 and "duplicate" in e["message"] for e in errors), errors)

    def test_boq_case_variant_of_existing_refused(self):
        data = ("code,description,unit,qty,rate\nd270,حفر,m3,10,100\n").encode()
        rows, errors, _ = importing.parse_boq("b.csv", data, existing_codes=["D270"])
        self.assertEqual(rows, [])
        self.assertTrue(any("already exists" in e["message"] for e in errors), errors)

    def test_measurement_case_variant_lands_on_item(self):
        data = b"code,current_qty,date\nd270,4,2027-03-15\n"
        rows, errors, _ = importing.parse_measurements("m.csv", data, ["D270"])
        self.assertEqual(errors, [])
        self.assertEqual(rows[0]["code"], "D270")
        self.assertEqual(rows[0]["current_qty"], D("4"))

    def test_measurement_case_variant_duplicate_refused(self):
        data = b"code,current_qty,date\nD270,4,2027-03-15\nd270,6,2027-03-16\n"
        rows, errors, _ = importing.parse_measurements("m.csv", data, ["D270"])
        self.assertEqual([r["current_qty"] for r in rows], [D("4")])
        self.assertTrue(any(e["row"] == 3 and "duplicate" in e["message"] for e in errors), errors)

    def test_deduction_case_variant_uses_item_rate(self):
        data = ("code,qty_deducted,amount_deducted,reason\nd270,2,200,شغل مرفوض\n").encode()
        rows, errors, _ = importing.parse_deductions("d.csv", data, ["D270"], rates={"D270": "100"})
        self.assertEqual(errors, [])
        self.assertEqual(rows[0]["code"], "D270")
        self.assertEqual(rows[0]["amount_deducted"], D("200"))


if __name__ == "__main__":
    unittest.main()

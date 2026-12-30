"""Defect-cost deduction lines stored before the English-only round
are still recognised as the same notice's line, so they are replaced
and never deducted twice.  The Arabic head below is stored data from
an old database, kept here to prove old lines still match; new lines
carry the English prefix only.
"""

import unittest

from claimward.store_defects import defect_deduction_prefix, is_defect_deduction_line


class DefectPrefix5743Test(unittest.TestCase):
    def test_new_english_prefix_recognised(self):
        defect = {"number": "D-7"}
        reason = defect_deduction_prefix(defect) + "assessed by the Project Manager"
        self.assertTrue(is_defect_deduction_line(reason, defect))
        self.assertNotIn("تكلفة", reason)

    def test_legacy_bilingual_prefix_recognised(self):
        defect = {"number": "D-7"}
        # Stored data from before the English-only round.
        legacy = (
            "تكلفة عيب غير مصلّح D-7 — uncorrected defect D-7 cost "
            "assessed by the Project Manager (GCC 39.1): old reason"
        )
        self.assertTrue(is_defect_deduction_line(legacy, defect))

    def test_other_notice_not_recognised(self):
        defect = {"number": "D-7"}
        other = defect_deduction_prefix({"number": "D-8"}) + "reason"
        self.assertFalse(is_defect_deduction_line(other, defect))
        self.assertFalse(is_defect_deduction_line("manual deduction", defect))


if __name__ == "__main__":
    unittest.main()

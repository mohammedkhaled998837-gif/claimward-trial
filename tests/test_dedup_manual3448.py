"""Hand unification, next five registers (closing بند3, sheet 3448).

Each register below carried its own copy of the same list-by-contract
and get-by-id queries.  They now share ``list_entries``/``get_entry``
from ``store_register``, unified by hand.  Each touched register is
tried from the screen -- create, correct, cancel, restore -- with
the audit machinery that caught the script unification's breakage.
"""

import pathlib
import unittest

from tests.test_dedup_registers_audit3337 import audit_page

REGISTERS = {
    "acceleration-proposals": "store_acceleration_proposals.py",
    "accommodation-inspection": "store_accommodation_inspection.py",
    "adjudicator": "store_adjudicator.py",
    "alcohol-drugs": "store_alcohol_drugs.py",
    "area-activities": "store_area_activities.py",
}

ROOT = pathlib.Path(__file__).resolve().parent.parent / "claimward"


class DedupManual3448Test(unittest.TestCase):
    def test_shared_helpers_used_by_hand(self):
        for filename in REGISTERS.values():
            source = (ROOT / filename).read_text()
            self.assertIn("list_entries(", source, filename)
            self.assertIn("get_entry(", source, filename)
            self.assertNotIn("SELECT * FROM", source, filename)

    def test_each_touched_register_from_the_screen(self):
        for slug in REGISTERS:
            with self.subTest(slug=slug):
                result_slug, error = audit_page(slug)
                self.assertEqual(result_slug, slug)
                self.assertTrue(error.startswith("create-ok "), f"{slug}: {error}")
                self.assertTrue(
                    "correct-ok" in error or "action-ok" in error,
                    f"{slug}: {error}",
                )
                self.assertTrue(error.endswith("cancel-ok restore-ok"), f"{slug}: {error}")


if __name__ == "__main__":
    unittest.main()

"""Hand unification of register list/get mechanics (closing بند3).

The five registers below each carried their own copy of the same
list-by-contract and get-by-id queries.  They now share
``list_entries``/``get_entry`` from ``store_register``, unified by
hand.  Each touched register is tried from the screen -- create,
correct, cancel, restore -- with the audit machinery that caught
the script unification's breakage.
"""

import pathlib
import unittest

from tests.test_dedup_registers_audit3337 import audit_page

REGISTERS = {
    "code-of-conduct": "store_code_of_conduct.py",
    "commissions": "store_commissions.py",
    "disputes": "store_disputes.py",
    "environment": "store_environment.py",
    "key-personnel": "store_key_personnel.py",
}

ROOT = pathlib.Path(__file__).resolve().parent.parent / "claimward"


class DedupManual3408Test(unittest.TestCase):
    def test_shared_helpers_exist_and_are_used_by_hand(self):
        register = (ROOT / "store_register.py").read_text()
        self.assertIn("def list_entries(", register)
        self.assertIn("def get_entry(", register)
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
                # Disputes is a workflow register: its card runs an
                # action (refer) where the others correct the entry.
                self.assertTrue(error.startswith("create-ok "), f"{slug}: {error}")
                self.assertTrue(
                    "correct-ok" in error or "action-ok" in error,
                    f"{slug}: {error}",
                )
                self.assertTrue(error.endswith("cancel-ok restore-ok"), f"{slug}: {error}")


if __name__ == "__main__":
    unittest.main()

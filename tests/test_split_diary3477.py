"""Guard: site diary store split by job, each file under 500 lines."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "claimward"


class SplitDiary3477Tests(unittest.TestCase):
    def test_diary_store_files_under_500_and_import_job_separate(self) -> None:
        main = ROOT / "store_site_diary.py"
        imported = ROOT / "store_site_diary_import.py"
        self.assertLess(len(main.read_text(encoding="utf-8").splitlines()), 500)
        self.assertTrue(imported.exists(), "CSV import job lives in its own module")
        self.assertLess(len(imported.read_text(encoding="utf-8").splitlines()), 500)
        self.assertIn("def _import_site_diary", imported.read_text(encoding="utf-8"))
        self.assertNotIn("def _import_site_diary", main.read_text(encoding="utf-8"))

    def test_store_surface_unchanged(self) -> None:
        from claimward.store import Store
        from claimward.store_bindings_e import BindingsEMixin
        from claimward.store_site_diary_import import _import_site_diary

        self.assertIs(BindingsEMixin.import_site_diary, _import_site_diary)
        self.assertTrue(callable(Store.import_site_diary))
        for name in (
            "create_site_diary",
            "list_site_diary",
            "get_site_diary",
            "correct_site_diary",
            "set_site_diary_status",
            "link_diary_measurement",
            "unlink_diary_measurement",
            "link_diary_delay",
            "unlink_diary_delay",
            "site_diary_totals",
        ):
            self.assertTrue(callable(getattr(Store, name)), name)


if __name__ == "__main__":
    unittest.main()

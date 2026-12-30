"""A refused database file must not stay locked by an open connection.

On Windows an open SQLite connection keeps the file locked, so after
the program refuses a database from a newer release the user cannot
rename, move, or delete that file while the process lives.  Linux
allows renaming an open file, so these tests check the lock directly:
no open file descriptor in this process may point at the refused
database (or its WAL sidecars) once the refusal has been raised.
"""

from __future__ import annotations

import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from claimward.store import Store
from claimward.store_migrations import SCHEMA_VERSION


def _open_descriptors_for(path: Path) -> list[str]:
    """Open fds in this process pointing at ``path`` or its sidecars."""
    if not Path("/proc/self/fd").is_dir():
        raise unittest.SkipTest("needs /proc to inspect open descriptors")
    targets = {str(path), f"{path}-wal", f"{path}-shm", f"{path}-journal"}
    found = []
    for fd in os.listdir("/proc/self/fd"):
        try:
            target = os.readlink(f"/proc/self/fd/{fd}")
        except OSError:
            continue
        if target in targets:
            found.append(target)
    return found


class NewerDatabaseRefusalClosesConnection(unittest.TestCase):
    def test_refusal_names_version_and_releases_the_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "newer.db"
            conn = sqlite3.connect(path)
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
            conn.commit()
            conn.close()

            with self.assertRaises(ValueError) as caught:
                Store(str(path))
            self.assertIn("newer than this program supports", str(caught.exception))
            self.assertIn(str(SCHEMA_VERSION + 1), str(caught.exception))

            # The traceback above still references the half-built Store;
            # its connection must already be closed, not merely
            # unreachable, or Windows keeps the file locked.
            self.assertEqual(_open_descriptors_for(path), [])

            # And the user can rename, reopen, and delete the file.
            moved = Path(tmp) / "moved.db"
            path.rename(moved)
            conn = sqlite3.connect(moved)
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            conn.close()
            self.assertEqual(version, SCHEMA_VERSION + 1)
            moved.unlink()
            self.assertFalse(moved.exists())


if __name__ == "__main__":
    unittest.main()

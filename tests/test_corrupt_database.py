"""A corrupt database file is refused by name at startup.

Pointing the program at a file that is not a SQLite database (a
truncated copy, a text file, another program's data) must not dump a
traceback: startup names the problem, says nothing was changed, tells
the user to set the file aside and restore a backup, and exits 1.
The refused file must not stay locked by an open connection, so the
user can rename it aside (on Windows an open connection would keep
it locked).
"""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from claimward.store import Store

REPO = Path(__file__).resolve().parent.parent
CORRUPT = b"this is not a sqlite database at all\n" * 8


def _open_descriptors_for(path: Path) -> list[str]:
    if not Path("/proc/self/fd").is_dir():
        # No /proc (e.g. Windows): the rename in the test is the proof
        # the file is not locked.
        return []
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


class CorruptDatabaseStartup(unittest.TestCase):
    def test_startup_refuses_by_name_and_exits_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "corrupt.db"
            path.write_bytes(CORRUPT)
            env = dict(os.environ)
            env["CLAIMWARD_DB"] = str(path)
            env["CLAIMWARD_PORT"] = "0"
            proc = subprocess.run(
                [sys.executable, "-m", "claimward"],
                cwd=REPO,
                env=env,
                capture_output=True,
                text=True,
                timeout=60,
            )
            output = proc.stdout + proc.stderr
            self.assertEqual(proc.returncode, 1, output)
            self.assertIn("cannot start", output)
            self.assertIn("corrupt or not a Claimward database", output)
            self.assertIn("nothing was changed", output)
            self.assertIn("restore a backup", output)
            self.assertNotIn("Traceback", output)
            self.assertNotIn("listening", output)
            self.assertEqual(path.read_bytes(), CORRUPT)

    def test_directory_path_refuses_as_unopenable_not_corrupt(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ)
            env["CLAIMWARD_DB"] = tmp
            env["CLAIMWARD_PORT"] = "0"
            proc = subprocess.run(
                [sys.executable, "-m", "claimward"],
                cwd=REPO,
                env=env,
                capture_output=True,
                text=True,
                timeout=60,
            )
            output = proc.stdout + proc.stderr
            self.assertEqual(proc.returncode, 1, output)
            self.assertIn("cannot start", output)
            self.assertIn("cannot open the database file", output)
            self.assertIn(tmp, output)
            self.assertNotIn("corrupt", output)
            self.assertNotIn("Traceback", output)
            self.assertNotIn("listening", output)

    def test_store_refusal_releases_the_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "corrupt.db"
            path.write_bytes(CORRUPT)
            with self.assertRaises(sqlite3.DatabaseError):
                Store(str(path))
            self.assertEqual(_open_descriptors_for(path), [])
            self.assertEqual(path.read_bytes(), CORRUPT)
            moved = Path(tmp) / "set-aside.db"
            path.rename(moved)
            moved.rename(path)


if __name__ == "__main__":
    unittest.main()

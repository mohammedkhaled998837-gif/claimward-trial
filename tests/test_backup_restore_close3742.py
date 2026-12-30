"""Truncated backup restore: probe closed before temp unlink.

On Windows an open SQLite connection keeps the temp file locked,
so unlinking it in the finally block raises and turns the named
refusal into a 500 with the temp file left behind. The spy below
asserts every connection opened during restore is already closed
when os.unlink runs, which fails on Linux too if that regresses.
"""

import os
import sqlite3
import tempfile
import unittest
from unittest import mock

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class _TrackedConnection:
    def __init__(self, real):
        self._real = real
        self.closed = False

    def close(self):
        self.closed = True
        self._real.close()

    def __getattr__(self, name):
        return getattr(self._real, name)


class BackupRestoreClose3742Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, _ = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303, payload.decode())
        status, _, self.backup, _ = self.app.handle("GET", "/backup")
        self.assertEqual(status, 200)
        self.assertTrue(self.backup.startswith(b"SQLite format 3"))

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def restore_with_spies(self, data):
        """Restore while recording connection state at unlink time."""
        tracked = []
        open_at_unlink = []
        real_connect = sqlite3.connect
        real_unlink = os.unlink

        def connect_spy(*args, **kwargs):
            conn = _TrackedConnection(real_connect(*args, **kwargs))
            tracked.append(conn)
            return conn

        def unlink_spy(path, *args, **kwargs):
            open_at_unlink.extend(c for c in tracked if not c.closed)
            return real_unlink(path, *args, **kwargs)

        with tempfile.TemporaryDirectory() as tmpdir:
            with (
                mock.patch.dict(os.environ, {"TMPDIR": tmpdir}),
                mock.patch.object(sqlite3, "connect", connect_spy),
                mock.patch.object(os, "unlink", unlink_spy),
            ):
                result = self.post(
                    "/restore",
                    {"confirm_rollback": ["1"]},
                    files={"backup_file": ("backup.sqlite3", data)},
                )
            leftovers = os.listdir(tmpdir)
        return result, tracked, open_at_unlink, leftovers

    def test_truncated_backup_named_refusal_probe_closed_before_unlink(self):
        before = self.store.list_contracts()
        truncated = self.backup[: len(self.backup) // 2]
        (status, _, payload, _), tracked, open_at_unlink, leftovers = self.restore_with_spies(truncated)
        text = payload.decode()
        # Named refusal in both languages, never a 500.
        self.assertEqual(status, 400, text)
        self.assertIn("damaged or truncated", text)
        self.assertIn("تالف أو مقطوع", text)
        self.assertIn("nothing restored", text)
        # The probe connection existed and was closed before unlink
        # (on Windows the unlink itself would fail otherwise).
        self.assertTrue(tracked, "restore opened no probe connection")
        self.assertEqual(open_at_unlink, [])
        self.assertTrue(all(c.closed for c in tracked))
        # No temp file left, existing database untouched.
        self.assertEqual(leftovers, [])
        self.assertEqual(self.store.list_contracts(), before)

    def test_valid_backup_restore_closes_connections_before_unlink(self):
        (status, _, payload, _), tracked, open_at_unlink, leftovers = self.restore_with_spies(self.backup)
        self.assertEqual(status, 303, payload.decode())
        self.assertTrue(tracked, "restore opened no connection")
        self.assertEqual(open_at_unlink, [])
        self.assertTrue(all(c.closed for c in tracked))
        self.assertEqual(leftovers, [])
        self.assertEqual(len(self.store.list_contracts()), 1)


if __name__ == "__main__":
    unittest.main()

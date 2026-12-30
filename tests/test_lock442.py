"""Database-lock contention must end in a named refusal.

Concurrent duplicate claim event and concurrent submit/certify
surfaced raw sqlite3.OperationalError('database is locked') instead
of the named refusal, and part 1 took ~45s of busy-waiting: a reader
on the second copy (the archived-contract guard runs outside the
write lock) holds a SHARED lock that blocks the first copy's commit
until busy_timeout expires, then the second copy's BEGIN IMMEDIATE
fails raw.

Two copies on one file must: a reader never blocks the writer's
commit, and a write that still cannot get the lock is a named
refusal (nothing saved), never a raw database error.
"""

import os
import tempfile
import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


def seed(store):
    app = App(store)
    form = dict(CONTRACT_FORM)
    form["csrf_token"] = [app.csrf_token]
    status, _, payload, headers = app.handle("POST", "/contracts", form, None)
    assert status == 303, payload.decode()
    cid = int(headers["Location"].rsplit("/", 1)[1])
    claim_id = store.create_claim(cid, "2027-01-01", "2027-01-31", False, 0, Decimal("0"), Decimal("0"), {})
    return cid, claim_id


class Lock442Test(unittest.TestCase):
    def test_reader_does_not_block_writer_commit(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            path = os.path.join(tmp, "claimward.db")
            writer, reader = Store(path), Store(path)
            cid, _ = seed(writer)
            writer.conn.execute("PRAGMA busy_timeout = 300")
            writer.conn.execute("BEGIN IMMEDIATE")
            writer.conn.execute(
                "INSERT INTO claim_events (contract_id, number, event_start) VALUES (?, 'CL-442', '2027-02-01')", (cid,)
            )
            # Second copy reads (guard-style) and holds its cursor.
            cursor = reader.conn.execute("SELECT * FROM contracts WHERE id=?", (cid,))
            self.assertIsNotNone(cursor.fetchone())
            writer.conn.commit()  # must not wait out busy_timeout
            cursor.close()
            self.assertEqual([e["number"] for e in reader.list_claim_events(cid)], ["CL-442"])

    def test_locked_write_is_named_refusal_nothing_saved(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            path = os.path.join(tmp, "claimward.db")
            holder, other = Store(path), Store(path)
            cid, claim_id = seed(holder)
            # Simulate busy_timeout expiring while another copy holds
            # the write lock: no waiting, the lock error is immediate.
            other.conn.execute("PRAGMA busy_timeout = 0")
            holder.conn.execute("BEGIN IMMEDIATE")
            try:
                with self.assertRaises(ValueError) as ctx:
                    other.create_claim_event(cid, {"number": "CL-442", "event_start": "2027-02-01"})
                self.assertIn("locked", str(ctx.exception).lower())
                with self.assertRaises(ValueError) as ctx:
                    other.set_claim_status(claim_id, "submitted", snapshot={}, submitted_date="2027-02-01")
                self.assertIn("locked", str(ctx.exception).lower())
            finally:
                holder.conn.rollback()
            self.assertEqual(other.list_claim_events(cid), [])
            self.assertEqual(other.get_claim(claim_id)["status"], "draft")
            # After the other copy finishes, the same work succeeds.
            other.create_claim_event(cid, {"number": "CL-442", "event_start": "2027-02-01"})
            self.assertEqual(len(other.list_claim_events(cid)), 1)


if __name__ == "__main__":
    unittest.main()

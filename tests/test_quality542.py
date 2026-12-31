"""Submission stops when calculation fails; database files upgrade by
numbered schema version and keep their rows."""

import sqlite3
import tempfile
import unittest
from pathlib import Path

from claimward.store import Store
from claimward.store_schema import SCHEMA_VERSION
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class SubmitCalculationFailureTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def test_failed_calculation_refuses_submission_by_name(self):
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        contract_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        preview_id = payload.decode("utf-8").split("name='preview_id' value='")[1].split("'")[0]
        status, *_ = self.post(f"/contracts/{contract_id}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303)
        ids = {i["code"]: i["id"] for i in self.store.list_items(contract_id)}
        form = {
            "period_from": ["2027-01-01"],
            "period_to": ["31/01/2027"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{ids['A']}": ["40"],
        }
        status, _, _, headers = self.post(f"/contracts/{contract_id}/claims", form)
        self.assertEqual(status, 303)
        claim_id = int(headers["Location"].rsplit("/", 1)[1])

        def broken(claim, certified=False):
            # A real calculation error, named in the narrowed except
            # clause at submit (0.3.0 cleanup item 5); a programming
            # error such as RuntimeError now surfaces instead of being
            # reported as a calculation failure.
            from decimal import InvalidOperation

            raise InvalidOperation("boom542")

        self.app.compute_for_claim = broken
        status, _, payload, _ = self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-02-01"]})
        text = payload.decode("utf-8")
        self.assertEqual(status, 400, text)
        self.assertIn("claim calculation failed", text)
        self.assertIn("boom542", text)
        self.assertIn("nothing was submitted", text)
        self.assertEqual(self.store.get_claim(claim_id)["status"], "draft")


# Tables as they were before the migrated columns existed: only the
# columns the first release had, with a row that must survive.
OLD_TABLES = """
CREATE TABLE contracts (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE claims (id INTEGER PRIMARY KEY,
                     contract_id INTEGER NOT NULL,
                     number INTEGER NOT NULL);
CREATE TABLE variations (id INTEGER PRIMARY KEY,
                         contract_id INTEGER NOT NULL,
                         number TEXT NOT NULL);
CREATE TABLE variation_lines (id INTEGER PRIMARY KEY,
                              variation_id INTEGER NOT NULL);
CREATE TABLE import_previews (id INTEGER PRIMARY KEY,
                              contract_id INTEGER NOT NULL);
CREATE TABLE measurement_sheets (id INTEGER PRIMARY KEY,
                                 claim_id INTEGER NOT NULL);
CREATE TABLE subcontracts (id INTEGER PRIMARY KEY,
                           contract_id INTEGER NOT NULL);
CREATE TABLE sub_deductions (id INTEGER PRIMARY KEY,
                             sub_claim_id INTEGER NOT NULL);
CREATE TABLE sub_payments (id INTEGER PRIMARY KEY,
                           sub_claim_id INTEGER NOT NULL);
CREATE TABLE sub_claims (id INTEGER PRIMARY KEY,
                         subcontract_id INTEGER NOT NULL);
INSERT INTO contracts (id, name) VALUES (1, 'Old contract');
INSERT INTO claims (id, contract_id, number) VALUES (1, 1, 3);
"""


class SchemaMigrationTest(unittest.TestCase):
    def test_old_file_upgrades_by_version_and_keeps_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "old.db")
            conn = sqlite3.connect(path)
            conn.executescript(OLD_TABLES)
            conn.commit()
            self.assertEqual(conn.execute("PRAGMA user_version").fetchone()[0], 0)
            conn.close()

            store = Store(path)
            version = store.conn.execute("PRAGMA user_version").fetchone()[0]
            self.assertEqual(version, SCHEMA_VERSION)
            contract = store.conn.execute(
                "SELECT name, country, archived, next_claim_number FROM contracts WHERE id = 1"
            ).fetchone()
            self.assertEqual(contract[0], "Old contract")
            # Legacy rows gain "not recorded", never an invented country.
            self.assertEqual(contract[1], "")
            self.assertEqual(contract[2], 0)
            self.assertGreaterEqual(contract[3], 4)
            claim_cols = {r[1] for r in store.conn.execute("PRAGMA table_info(claims)")}
            self.assertTrue({"version", "prepared_by", "submitted_date", "price_adjustment_manual"} <= claim_cols)
            schema_after = store.conn.execute(
                "SELECT type, name, sql FROM sqlite_master ORDER BY type, name"
            ).fetchall()
            store.close()

            # Re-opening an up-to-date file is a no-op.
            store = Store(path)
            self.assertEqual(store.conn.execute("PRAGMA user_version").fetchone()[0], SCHEMA_VERSION)
            self.assertEqual(
                store.conn.execute("SELECT type, name, sql FROM sqlite_master ORDER BY type, name").fetchall(),
                schema_after,
            )
            store.close()

    def test_newer_schema_version_is_refused_by_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "newer.db")
            conn = sqlite3.connect(path)
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
            conn.commit()
            conn.close()
            with self.assertRaises(ValueError) as caught:
                Store(path)
            self.assertIn("newer than this program supports", str(caught.exception))


if __name__ == "__main__":
    unittest.main()

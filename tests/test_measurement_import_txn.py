"""Measurement import is one transaction (blocker).

Quantities + measurement sheets + imported-file record + audit either all
land or none do, and the whole file costs one commit, not one per row.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App


class MeasurementImportTxnTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        self.token = getattr(self.app, "csrf_token", "")
        self.contract = self.store.create_contract(
            {
                "name": "Txn",
                "currency": "EGP",
                "country": "مصر",
                "contract_amount": "100000",
                "rule_set": "World Bank SPD Small Works (September 2025)",
                "retention_pct": "0",
                "retention_release_mode": "at_completion",
                "advance_kind": "none",
                "ld_cap_basis": "original",
                "advance_value": "0",
                "advance_recovery_method": "none",
                "advance_recovery_value": "0",
                "ld_rate_kind": "none",
                "ld_rate_value": "0",
                "ld_cap_kind": "none",
                "ld_cap_value": "0",
                "rounding_rule": "line_half_up_2",
            }
        )
        self.store.add_items(
            self.contract,
            [
                {
                    "code": f"{i:03d}",
                    "description": f"item {i}",
                    "unit": "m",
                    "qty": Decimal("1000"),
                    "rate": Decimal("10"),
                }
                for i in range(1, 51)
            ],
        )
        self.claim = self.store.create_claim(
            self.contract, "2027-01-01", "2027-01-31", 0, Decimal("0"), Decimal("0"), Decimal("0"), {}
        )

    def tearDown(self):
        self.store.close()

    def csv_bytes(self, boom=False):
        lines = ["claim_no,item_code,quantity_current,measured_date,location,notes"]
        for i in range(1, 51):
            loc = "BOOM" if boom and i == 25 else f"loc {i}"
            lines.append(f"1,{i:03d},2,2027-01-15,{loc},note {i}")
        return ("\n".join(lines) + "\n").encode()

    def post_import(self, data):
        form = {"encoding": ["utf-8"]}
        if self.token:
            form["csrf_token"] = [self.token]
        return self.app.handle(
            "POST", f"/claims/{self.claim}/import-measurements", form, {"measurements_file": ("meas.csv", data)}
        )

    def counts(self):
        def q(sql):
            return self.store.conn.execute(sql).fetchone()[0]

        return (
            q("SELECT COUNT(*) FROM claim_lines"),
            q("SELECT COUNT(*) FROM measurement_sheets"),
            q("SELECT COUNT(*) FROM imported_files"),
            q("SELECT COUNT(*) FROM audit_trail"),
        )

    def test_one_commit_for_whole_file(self):
        commits = []
        self.store.conn.set_trace_callback(
            lambda sql: commits.append(sql) if sql.strip().upper().startswith("COMMIT") else None
        )
        try:
            status = self.post_import(self.csv_bytes())[0]
        finally:
            self.store.conn.set_trace_callback(None)
        self.assertEqual(status, 303)
        self.assertEqual(self.counts()[:3], (50, 50, 1))
        self.assertEqual(len(commits), 1, commits)

    def test_failure_rolls_back_everything(self):
        self.store.conn.execute(
            "CREATE TRIGGER boom BEFORE INSERT ON measurement_sheets "
            "WHEN NEW.location='BOOM' "
            "BEGIN SELECT RAISE(ABORT,'boom'); END"
        )
        self.store.conn.commit()
        # An unexpected failure mid-import is a named 500 page, never a
        # dropped connection or the raw exception message; the whole
        # file still rolls back, so nothing from it is recorded.
        status, _ctype, body, _headers = self.post_import(self.csv_bytes(boom=True))
        self.assertEqual(status, 500)
        text = body.decode("utf-8")
        self.assertIn("unexpected error in the program", text)
        self.assertIn("not finish", text)
        self.assertNotIn("boom", text)
        self.assertEqual(self.counts(), (0, 0, 0, 0))


if __name__ == "__main__":
    unittest.main()

"""Closed column/table lists: names outside the list are refused.

Hand check: the only fields any caller passes to set_sub_claim_status
are certified_date, main_received_date, certifier, snapshot_json and
over_allocation_reason, so those five are the closed list; a sixth
name (for example number, or an injected fragment) must be refused
by name and change nothing.  Register helpers take table/column
names only from the schema itself, and purchase status helpers only
the three purchase tables.
"""

import unittest

from claimward.store import Store
from claimward.store_purchase import _check_reference, _set_status
from claimward.store_register import get_entry, insert_entry, list_entries, update_entry


class ClosedColumns5697Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")

    def tearDown(self):
        self.store.close()

    def test_sub_claim_field_outside_closed_list_refused(self):
        with self.assertRaises(ValueError) as caught:
            self.store.set_sub_claim_status(1, "certified", number=99)
        self.assertIn("number", str(caught.exception))
        with self.assertRaises(ValueError):
            self.store.set_sub_claim_status(1, "certified", **{"status='x' WHERE 1=1 --": "y"})

    def test_register_table_and_column_outside_schema_refused(self):
        conn = self.store.conn
        with self.assertRaises(ValueError):
            list_entries(conn, "contracts; DROP TABLE contracts", 1, "reference")
        with self.assertRaises(ValueError):
            get_entry(conn, "no_such_table", 1)
        with self.assertRaises(ValueError):
            insert_entry(conn, "contracts", ("no_such_column",), ("x",))
        with self.assertRaises(ValueError):
            update_entry(conn, "contracts", ("name; DROP TABLE contracts",), ("x",), 1)
        with self.assertRaises(ValueError):
            list_entries(conn, "contracts", 1, "reference; DROP TABLE contracts")

    def test_purchase_table_outside_closed_list_refused(self):
        with self.assertRaises(ValueError):
            _check_reference(self.store, "contracts", 1, "PO-1", "delivery note")
        with self.assertRaises(ValueError):
            _set_status(self.store, "contracts", 1, "cancelled", "reason", "delivery note")


if __name__ == "__main__":
    unittest.main()

"""Closed column list for contract settings updates.

The settings screen sends only the contract columns the contract
form validates.  Any other name -- a real column the settings
screen never edits (next_claim_number, created_at, id), an unknown
name, or an injected SQL fragment -- must be refused by name inside
the store, and nothing may change, including a legitimate field
sent in the same press.
"""

import unittest

from claimward.store import Store


def make_contract(store):
    return store.create_contract(
        {
            "name": "Closed columns",
            "currency": "EGP",
            "country": "Egypt",
            "rule_set": "spd-small-works",
            "contract_amount": "100000",
            "retention_pct": "10",
            "retention_release_mode": "half_at_completion",
            "advance_kind": "percent",
            "advance_value": "0",
            "advance_recovery_method": "percent_of_gross",
            "advance_recovery_value": "0",
            "ld_rate_kind": "none",
            "ld_rate_value": "0",
            "ld_cap_kind": "none",
            "ld_cap_value": "0",
            "ld_cap_basis": "original",
            "rounding_rule": "line_half_up_2",
            "fiscal_year_start_month": 7,
        }
    )


class ContractSettingsClosedColumns5809Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.cid = make_contract(self.store)

    def tearDown(self):
        self.store.close()

    def test_name_outside_closed_list_refused_by_name(self):
        for field in ("next_claim_number", "created_at", "id", "no_such_column"):
            with self.subTest(field=field):
                before = self.store.get_contract(self.cid)
                with self.assertRaises(ValueError) as caught:
                    self.store.update_contract_settings(self.cid, {field: 99})
                self.assertIn(field, str(caught.exception))
                self.assertEqual(self.store.get_contract(self.cid), before)

    def test_injected_fragment_refused_and_nothing_saved(self):
        before = self.store.get_contract(self.cid)
        with self.assertRaises(ValueError) as caught:
            self.store.update_contract_settings(
                self.cid,
                {"name": "Renamed", "name='x' WHERE 1=1 --": "y"},
            )
        self.assertIn("name='x' WHERE 1=1 --", str(caught.exception))
        self.assertEqual(self.store.get_contract(self.cid), before)

    def test_settings_fields_still_save(self):
        self.store.update_contract_settings(
            self.cid,
            {"name": "Renamed", "retention_pct": "12", "engineer": "Sam"},
        )
        contract = self.store.get_contract(self.cid)
        self.assertEqual(contract["name"], "Renamed")
        self.assertEqual(contract["retention_pct"], "12")
        self.assertEqual(contract["engineer"], "Sam")


if __name__ == "__main__":
    unittest.main()

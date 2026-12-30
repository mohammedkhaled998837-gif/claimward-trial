"""Two copies of the program on one database file, one claim each.

Expected figures first: a fresh contract's next claim number is 1.
Copy A starts creating a claim and is paused after reading that
number; copy B then tries to create its claim.  B must not also take
number 1: it waits for A's write lock (here shortened, so it is
refused as locked instead of waiting the full timeout) and, retried
after A finishes, takes number 2.  The counter then stands at 3 and
no two claims share a number.
"""

import sqlite3
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

from claimward import store_claims
from claimward.store import Store

ZERO = Decimal("0")


def make_contract(store):
    return store.create_contract(
        {
            "name": "Two programs",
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


def create(store, contract_id, period_from, period_to):
    return store.create_claim(contract_id, period_from, period_to, 0, ZERO, ZERO, ZERO, {})


class ClaimNumberTwoPrograms5892Test(unittest.TestCase):
    def test_second_copy_never_takes_the_same_claim_number(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "claimward.db")
            copy_a = Store(path)
            contract_id = make_contract(copy_a)
            copy_b = Store(path)
            # B waits only briefly for A's lock, so the test does not
            # sit out the program's full busy timeout.
            copy_b.conn.execute("PRAGMA busy_timeout = 200")
            real_present = store_claims.present
            b_outcome = []

            def pause_after_reading_number(row, what):
                # A has read next_claim_number and not yet written.
                # B presses create in exactly that gap.
                if not b_outcome:
                    b_outcome.append(("pressing", None))
                    try:
                        b_outcome[0] = ("created", create(copy_b, contract_id, "2027-02-01", "2027-02-28"))
                    except (sqlite3.OperationalError, ValueError) as error:
                        b_outcome[0] = ("locked", str(error))
                return real_present(row, what)

            try:
                with mock.patch.object(store_claims, "present", pause_after_reading_number):
                    claim_a = create(copy_a, contract_id, "2027-01-01", "2027-01-31")
                if b_outcome and b_outcome[0][0] == "locked":
                    claim_b = create(copy_b, contract_id, "2027-02-01", "2027-02-28")
                else:
                    claim_b = b_outcome[0][1]
                numbers = sorted(c["number"] for c in copy_a.list_claims(contract_id))
                self.assertEqual(numbers, [1, 2])
                self.assertEqual(copy_a.get_claim(claim_a)["number"], 1)
                self.assertEqual(copy_b.get_claim(claim_b)["number"], 2)
                self.assertEqual(copy_a.get_contract(contract_id)["next_claim_number"], 3)
            finally:
                copy_a.close()
                copy_b.close()


if __name__ == "__main__":
    unittest.main()

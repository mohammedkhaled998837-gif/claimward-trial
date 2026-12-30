"""Written reasons on a claim draft past the text limit.

Month steps 7 and 10: a quantity correction carries a written
correction reason, and correcting the derived delay days needs a
written delay-days reason.  The price-adjustment reason on the same
form already refuses past 50,000 characters naming the actual
length; these two were stored at any length on both creating and
editing a draft, so one paste accident lands in the claim record
and its printed form.  Each must refuse by name with nothing
saved; a reason at the limit is a real written reason and records.
An edit that does not touch a stored reason does not re-judge it,
so a legacy draft stays correctable from the screen.
"""

import unittest
from decimal import Decimal

from claimward.store import Store

D = Decimal
LIMIT = 50000


class ClaimReasonCapsTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.cid = self.store.create_contract(
            {
                "name": "Claim reason caps",
                "currency": "EGP",
                "country": "مصر",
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

    def create(self, **reasons):
        return self.store.create_claim(self.cid, "2026-01-01", "2026-01-31", 0, D(0), D(0), D(0), {}, **reasons)

    def test_over_limit_delay_days_reason_refused_named_nothing_saved(self):
        with self.assertRaises(ValueError) as caught:
            self.create(delay_days_reason="x" * (LIMIT + 1))
        self.assertIn("delay-days reason is 50001 characters", str(caught.exception))
        self.assertEqual(self.store.list_claims(self.cid), [])

    def test_over_limit_correction_reason_refused_named_nothing_saved(self):
        with self.assertRaises(ValueError) as caught:
            self.create(correction_reason="y" * (LIMIT + 2))
        self.assertIn("correction reason is 50002 characters", str(caught.exception))
        self.assertEqual(self.store.list_claims(self.cid), [])

    def test_both_over_limit_named_at_once(self):
        with self.assertRaises(ValueError) as caught:
            self.create(
                delay_days_reason="x" * (LIMIT + 1),
                correction_reason="y" * (LIMIT + 1),
            )
        self.assertIn("delay-days reason", str(caught.exception))
        self.assertIn("correction reason", str(caught.exception))
        self.assertEqual(self.store.list_claims(self.cid), [])

    def test_at_limit_reasons_record(self):
        claim_id = self.create(
            delay_days_reason="x" * LIMIT,
            correction_reason="y" * LIMIT,
        )
        claim = self.store.get_claim(claim_id)
        self.assertEqual(len(claim["delay_days_reason"]), LIMIT)
        self.assertEqual(len(claim["correction_reason"]), LIMIT)

    def test_over_limit_edit_refused_named_draft_unchanged(self):
        claim_id = self.create(delay_days_reason="approved EOT")
        with self.assertRaises(ValueError) as caught:
            self.store.update_claim_quantities(
                claim_id,
                {},
                D(0),
                D(0),
                D(0),
                0,
                correction_reason="z" * (LIMIT + 1),
            )
        self.assertIn("correction reason is 50001 characters", str(caught.exception))
        claim = self.store.get_claim(claim_id)
        self.assertEqual(claim["delay_days_reason"], "approved EOT")
        self.assertEqual(claim["correction_reason"], "")

    def test_edit_not_touching_stored_reason_does_not_rejudge_it(self):
        # A legacy over-limit stored reason (seeded directly, as an
        # old database would hold it) must not block an unrelated
        # quantity edit that leaves the reason alone.
        claim_id = self.create()
        self.store.conn.execute(
            "UPDATE claims SET delay_days_reason=? WHERE id=?",
            ("x" * (LIMIT + 1), claim_id),
        )
        self.store.conn.commit()
        self.store.update_claim_quantities(claim_id, {}, D(0), D(0), D(0), 0)
        claim = self.store.get_claim(claim_id)
        self.assertEqual(len(claim["delay_days_reason"]), LIMIT + 1)


if __name__ == "__main__":
    unittest.main()

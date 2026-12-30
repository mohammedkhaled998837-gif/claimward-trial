"""Advance payment guarantee (SPD GCC 53.1).

Hand calculation: instalments ADV-1 60,000 (2027-01-10) + ADV-2
40,000 (2027-03-10) = advance 100,000.  Two certified claims recover
20,000 + 10,000 = 30,000 cumulative (same figures as sheet 1236), so
the guarantee still required is 100,000 - 30,000 = 70,000.  A recorded
guarantee of 100,000 covers it with 30,000 reducible; cancelling it
and recording 50,000 leaves a named shortfall of 20,000.  A guarantee
expiring 2026-01-01 judged at as_of 2027-04-01 is expired with the
required 70,000 uncovered.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests import test_advance_instalments1236 as _instalments


class AdvanceGuaranteeTest(unittest.TestCase):
    def setUp(self):
        self.helper = _instalments.AdvanceInstalmentsTest("test_recovery_only_from_instalments_due_by_period_end")
        self.helper.setUp()
        self.store: Store = self.helper.store
        self.app: App = self.helper.app
        self.cid = self.helper.cid
        self.post = self.helper.post
        # Instalments 60,000 + 40,000 and certified recovery 30,000.
        self.helper.test_recovery_only_from_instalments_due_by_period_end()
        status, _, payload, _ = self.post("/claims/2/certify", {"certificate_date": ["2027-04-05"]})
        self.assertEqual(status, 303, payload.decode())

    def tearDown(self):
        self.helper.tearDown()

    def page(self, query=""):
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/advance-instalments{query}", {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def add_guarantee(
        self, reference="BG-1325", bank="Bank 1325", amount="100000", issued="2027-01-05", expiry="2027-12-31"
    ):
        return self.post(
            f"/contracts/{self.cid}/advance-guarantees",
            {
                "reference": [reference],
                "bank": [bank],
                "amount": [amount],
                "issue_date": [issued],
                "expiry_date": [expiry],
            },
        )

    def test_required_amount_shortfall_and_reducible_named(self):
        body = self.page()
        self.assertIn("70,000", body)  # required still to cover
        self.assertIn("shortfall", body.lower())
        status, _, payload, _ = self.add_guarantee()
        self.assertEqual(status, 303, payload.decode())
        body = self.page()
        self.assertIn("BG-1325", body)
        self.assertIn("30,000", body)  # reducible excess over required
        gid = self.store.list_advance_guarantees(self.cid)[0]["id"]
        status, _, payload, _ = self.post(
            f"/advance-guarantees/{gid}/cancel", {"reason": ["replaced by smaller guarantee"]}
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.add_guarantee(reference="BG-1325B", amount="50000")
        self.assertEqual(status, 303, payload.decode())
        body = self.page()
        self.assertIn("20,000", body)  # named shortfall 70,000 - 50,000
        # Restore the cancelled one with a reason: coverage returns.
        status, _, payload, _ = self.post(f"/advance-guarantees/{gid}/restore", {"reason": ["bank reissued it"]})
        self.assertEqual(status, 303, payload.decode())
        rows = self.store.list_advance_guarantees(self.cid)
        self.assertEqual([r["status"] for r in rows], ["recorded", "recorded"])
        self.assertIn("bank reissued it", rows[0]["history"])

    def test_duplicate_empty_invalid_refused_nothing_saved(self):
        status, _, payload, _ = self.add_guarantee()
        self.assertEqual(status, 303, payload.decode())
        cases = (
            ({"reference": " bg-1325 "}, "BG-1325"),
            ({"reference": "BG-2", "bank": ""}, "bank"),
            ({"reference": "BG-2", "amount": ""}, "amount"),
            ({"reference": "BG-2", "amount": "-1"}, "amount"),
            ({"reference": "BG-2", "issued": ""}, "issue_date"),
            ({"reference": "BG-2", "expiry": "2027-02-30"}, "expiry_date"),
            ({"reference": "BG-2", "issued": "2027-06-01", "expiry": "2027-01-01"}, "expiry_date"),
        )
        for overrides, named in cases:
            status, _, payload, _ = self.add_guarantee(**overrides)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(named, payload.decode())
        self.assertEqual(len(self.store.list_advance_guarantees(self.cid)), 1)

    def test_expired_guarantee_named_at_as_of(self):
        status, _, payload, _ = self.add_guarantee(expiry="2026-01-01", issued="2025-01-01")
        self.assertEqual(status, 303, payload.decode())
        body = self.page("?as_of=2027-04-01")
        self.assertIn("expired", body.lower())
        self.assertIn("70,000", body)


if __name__ == "__main__":
    unittest.main()

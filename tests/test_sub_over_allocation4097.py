"""Sub cumulative above owner certified: warn, confirm + written reason.

Hand figures: main item 03.01 certified cumulative = 80 (claim 1).
Subcontractor measured/certified quantity = 110 on the same main item.
110 > 80, excess = 30. Certifying must warn with both quantities and
proceed only with the confirm checkbox AND a written reason, saved
(migration 184) and shown on the sub-claim page and in the contract
audit history; otherwise it is refused and nothing is saved.
"""

import sqlite3
import unittest

from claimward.store import Store
from claimward.store_migrations import SCHEMA_VERSION, apply_migrations
from claimward.web import App
from tests import test_subcontractors

REASON = "الاستشاري اعتمد الكمية في الموقع ولسه ما دخلتش مستخلص المالك — consultant approved on site"


class SubOverAllocation4097Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        # Reuse the subcontractor fixture builders on this store/app.
        self.h = test_subcontractors.SubcontractorTest(
            methodName="test_negative_net_carry_forward_and_duplicate_backcharge"
        )
        self.h.store = self.store
        self.h.app = self.app

    def tearDown(self):
        self.store.close()

    def submitted_sub_claim_above_owner(self):
        h = self.h
        cid = h.main_contract()
        # Owner certified cumulative for 03.01 = 80.
        h.main_claim(cid, ("2027-01-01", "2027-01-31"), {"03.02": 0, "04.01": 0, "03.01": 80})
        sub_id = h.add_sub(cid, "SUB-A", "after_certification", 7, 10, "0.00", 0)
        h.add_item(sub_id, "A-01", "m3", 320, "100.00", "03.01")
        status, _, payload, headers = h.post(
            f"/subcontractors/{sub_id}/claims",
            {"period_from": ["2027-01-01"], "period_to": ["2027-01-31"]},
        )
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        item_id = self.store.list_sub_items(sub_id)[0]["id"]
        # Sub quantity 110 > owner certified 80; excess 30 by hand.
        status, _, payload, _ = h.post(
            f"/subclaims/{claim_id}/quantities",
            {f"qty_{item_id}": ["110"], f"sheet_{item_id}": ["MS-A1"]},
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = h.post(f"/subclaims/{claim_id}/submit", {})
        self.assertEqual(status, 303, payload.decode())
        return cid, claim_id

    def certify(self, claim_id, extra=None):
        form = {
            "certified_date": ["2027-02-05"],
            "main_received_date": [""],
            "certifier": ["مهندس المكتب الفني"],
        }
        form.update(extra or {})
        return self.h.post(f"/subclaims/{claim_id}/certify", form)

    def test_page_warns_both_quantities_with_confirm_and_reason(self):
        _, claim_id = self.submitted_sub_claim_above_owner()
        status, text = self.h.get(f"/subclaims/{claim_id}")
        self.assertEqual(status, 200)
        self.assertIn("110", text)
        self.assertIn("80", text)
        self.assertIn(
            "warning: main item 03.01 subcontractor cumulative quantity "
            "would be 110.000, above the owner certified cumulative "
            "quantity 80.000, excess 30.000",
            text,
        )
        self.assertIn("warning", text.lower())
        self.assertIn("confirm_over_allocation", text)
        self.assertIn("over_allocation_reason", text)

    def test_refused_without_confirm_or_reason_nothing_saved(self):
        _, claim_id = self.submitted_sub_claim_above_owner()
        for extra in (
            {},
            {"confirm_over_allocation": ["1"]},
            {"over_allocation_reason": [REASON]},
            {"confirm_over_allocation": ["1"], "over_allocation_reason": ["   "]},
        ):
            status, _, payload, _ = self.certify(claim_id, extra)
            text = payload.decode()
            self.assertEqual(status, 400, text)
            self.assertIn("110", text)
            self.assertIn("80", text)
            self.assertIn(
                "refused: certifying above the owner quantity needs the "
                "confirm_over_allocation checkbox and a written "
                "over_allocation_reason; nothing was saved",
                text,
            )
            self.assertIn("refused", text.lower())
            claim = self.store.get_sub_claim(claim_id)
            self.assertEqual(claim["status"], "submitted")
            self.assertEqual(claim.get("over_allocation_reason") or "", "")

    def test_confirm_and_reason_certifies_and_reason_shown_page_and_history(self):
        cid, claim_id = self.submitted_sub_claim_above_owner()
        status, _, payload, _ = self.certify(
            claim_id,
            {"confirm_over_allocation": ["1"], "over_allocation_reason": [REASON]},
        )
        self.assertEqual(status, 303, payload.decode())
        claim = self.store.get_sub_claim(claim_id)
        self.assertEqual(claim["status"], "certified")
        self.assertEqual(claim["over_allocation_reason"], REASON)
        status, text = self.h.get(f"/subclaims/{claim_id}")
        self.assertEqual(status, 200)
        self.assertIn(REASON, text)
        # History: contract audit trail carries the written reason.
        status, text = self.h.get(f"/contracts/{cid}")
        self.assertEqual(status, 200)
        self.assertIn(REASON, text)

    def test_migration_184_adds_reason_column_to_existing_file(self):
        self.assertGreaterEqual(SCHEMA_VERSION, 184)
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE sub_claims (id INTEGER PRIMARY KEY, status TEXT NOT NULL DEFAULT 'draft')")
        conn.execute("PRAGMA user_version = 183")
        apply_migrations(conn)
        columns = {row[1] for row in conn.execute("PRAGMA table_info(sub_claims)")}
        self.assertIn("over_allocation_reason", columns)
        self.assertGreaterEqual(conn.execute("PRAGMA user_version").fetchone()[0], 184)
        conn.close()


if __name__ == "__main__":
    unittest.main()

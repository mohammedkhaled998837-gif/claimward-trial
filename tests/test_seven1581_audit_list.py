"""Audit trail list must say when it is truncated.

The contract page shows the latest 50 audit entries.  With more
than 50 recorded, the page must name how many are shown out of how
many, so older entries are not silently hidden.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class AuditListTruncationTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def test_audit_list_over_50_names_shown_and_total(self):
        form = dict(CONTRACT_FORM)
        form["csrf_token"] = [self.app.csrf_token]
        status, _, _, headers = self.app.handle("POST", "/contracts", form)
        self.assertEqual(status, 303)
        contract_id = int(headers["Location"].rsplit("/", 1)[1])
        for i in range(60):
            self.store.audit(contract_id, "probe", f"entry-{i}")
        total = self.store.conn.execute(
            "SELECT COUNT(*) FROM audit_trail WHERE contract_id=?", (contract_id,)
        ).fetchone()[0]
        self.assertGreater(total, 50)
        page = self.app.handle("GET", f"/contracts/{contract_id}")[2].decode("utf-8")
        self.assertEqual(page.count("entry-"), 50)
        self.assertIn(f"50 of {total}", page)


if __name__ == "__main__":
    unittest.main()

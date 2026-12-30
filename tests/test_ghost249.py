"""Ghost records: actions on records that do not exist.

Archiving a ghost contract raised a raw FOREIGN KEY IntegrityError
(500), deleting one silently redirected as if it worked, and ghost
claim submit/certify said only "not a draft / submit first" without
naming not-found.  Every ghost action must be a named 404 that
changes nothing; real records keep working.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

GHOST = 99999


class Ghost249Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def audit_rows(self):
        return self.store.conn.execute("SELECT COUNT(*) AS n FROM audit_trail").fetchone()["n"]

    def test_ghost_contract_archive_named_404_nothing_saved(self):
        status, _, payload, _ = self.post(f"/contracts/{GHOST}/archive", {"archived": ["1"], "reason": ["ghost249"]})
        self.assertEqual(status, 404, payload.decode())
        self.assertIn("not found", payload.decode())
        self.assertIn(str(GHOST), payload.decode())
        self.assertEqual(self.audit_rows(), 0)

    def test_ghost_contract_delete_named_404_not_silent_success(self):
        status, _, payload, headers = self.post(f"/contracts/{GHOST}/delete")
        self.assertEqual(status, 404, payload.decode())
        self.assertIn("not found", payload.decode())
        self.assertIn(str(GHOST), payload.decode())
        self.assertNotEqual(headers.get("Location"), "/")

    def test_ghost_claim_submit_and_certify_named_404(self):
        for action, form in (
            ("submit", {"submitted_date": ["2027-03-31"]}),
            ("certify", {"certificate_date": ["2027-03-31"]}),
        ):
            status, _, payload, _ = self.post(f"/claims/{GHOST}/{action}", form)
            self.assertEqual(status, 404, (action, payload.decode()))
            self.assertIn("not found", payload.decode(), action)
            self.assertIn(str(GHOST), payload.decode(), action)

    def test_store_ghost_archive_and_delete_refused_by_name(self):
        with self.assertRaises(ValueError) as ctx:
            self.store.set_archived(GHOST, True, "ghost249")
        self.assertIn("not found", str(ctx.exception))
        with self.assertRaises(ValueError) as ctx:
            self.store.delete_contract(GHOST)
        self.assertIn("not found", str(ctx.exception))
        self.assertEqual(self.audit_rows(), 0)

    def test_real_contract_archive_and_delete_still_work(self):
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(f"/contracts/{cid}/archive", {"archived": ["1"], "reason": ["done249"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertTrue(self.store.get_contract(cid)["archived"])
        status, _, payload, headers = self.post(f"/contracts/{cid}/delete")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(headers.get("Location"), "/")
        self.assertIsNone(self.store.get_contract(cid))


if __name__ == "__main__":
    unittest.main()

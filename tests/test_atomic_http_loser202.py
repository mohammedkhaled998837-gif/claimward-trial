"""HTTP loser of submit/certify race gets 400, not 500.

Deterministic race window: the loser's page checks pass, then the
winner (second Store on same DB file) transitions first, then the
loser's own set_claim_status runs and must surface as a named
400 error page with no duplicate audit row.
"""

import json
import os
import tempfile
import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class HttpLoserTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR"))
        path = os.path.join(self.tmp.name, "claimward.db")
        self.loser_store, self.winner_store = Store(path), Store(path)
        self.app = App(self.loser_store)
        form = dict(CONTRACT_FORM, csrf_token=[self.app.csrf_token])
        status, _, payload, headers = self.app.handle("POST", "/contracts", form, None)
        assert status == 303, payload.decode()
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        self.claim_id = self.loser_store.create_claim(
            self.cid,
            "2027-01-01",
            "2027-01-31",
            False,
            0,
            Decimal("0"),
            Decimal("0"),
            {},
            prepared_by="مهندس المكتب الفني",
            consultant_name="الاستشاري",
        )

    def tearDown(self):
        self.loser_store.close()
        self.winner_store.close()
        self.tmp.cleanup()

    def post_racing(self, path, form, winner):
        done = []
        patched = {}
        for name in ("set_claim_status", "supersede_claim"):
            original = getattr(self.loser_store, name)
            patched[name] = original

            def racing(*args, _orig=original, **kwargs):
                if not done:
                    done.append(1)
                    winner()
                return _orig(*args, **kwargs)

            setattr(self.loser_store, name, racing)
        try:
            form = dict(form, csrf_token=[self.app.csrf_token])
            return self.app.handle("POST", path, form, None)
        finally:
            for name, original in patched.items():
                setattr(self.loser_store, name, original)

    def audit_actions(self):
        return [r["action"] for r in self.winner_store.list_audit(self.cid)]

    def test_submit_and_certify_loser_get_400_named_no_audit(self):
        status, _, payload, _ = self.post_racing(
            f"/claims/{self.claim_id}/submit",
            {"submitted_date": ["2027-02-02"], "confirm_no_work": ["1"]},
            lambda: self.winner_store.set_claim_status(
                self.claim_id,
                "submitted",
                snapshot=self.app.compute_for_claim(self.winner_store.get_claim(self.claim_id))[1],
                submitted_date="2027-02-01",
            ),
        )
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("submitted", text)
        self.assertIn("Nothing was changed", text)
        claim = self.winner_store.get_claim(self.claim_id)
        self.assertEqual(claim["submitted_date"], "2027-02-01")
        self.assertNotIn("claim_submitted", self.audit_actions())

        status, _, payload, _ = self.post_racing(
            f"/claims/{self.claim_id}/certify",
            {"certificate_date": ["2027-02-06"]},
            lambda: self.winner_store.set_claim_status(
                self.claim_id,
                "certified",
                certified_snapshot=json.loads(self.winner_store.get_claim(self.claim_id)["snapshot_json"]),
                certificate_date="2027-02-05",
            ),
        )
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("certified", text)
        self.assertIn("Nothing was changed", text)
        claim = self.winner_store.get_claim(self.claim_id)
        self.assertEqual(claim["certificate_date"], "2027-02-05")
        self.assertNotIn("claim_certified", self.audit_actions())

    def test_supersede_certify_loser_gets_400_winner_kept(self):
        s = self.winner_store

        def post(path, form):
            form = dict(form, csrf_token=[self.app.csrf_token])
            status, _, payload, _ = self.app.handle("POST", path, form, None)
            self.assertEqual(status, 303, payload.decode())

        post(f"/claims/{self.claim_id}/submit", {"submitted_date": ["2027-02-01"], "confirm_no_work": ["1"]})
        post(f"/claims/{self.claim_id}/certify", {"certificate_date": ["2027-02-05"]})
        corrected = s.create_corrected_claim(s.get_claim(self.claim_id), {})
        post(f"/claims/{corrected}/submit", {"submitted_date": ["2027-02-10"], "confirm_no_work": ["1"]})
        audits_before = self.audit_actions().count("claim_certified")
        status, _, payload, _ = self.post_racing(
            f"/claims/{corrected}/certify",
            {"certificate_date": ["2027-02-12"]},
            lambda: s.supersede_claim(
                self.claim_id, corrected, {"summary": {"net_current": "8"}}, certificate_date="2027-02-11"
            ),
        )
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("Nothing was changed", text)
        self.assertEqual(s.get_claim(corrected)["certificate_date"], "2027-02-11")
        self.assertEqual(s.get_claim(self.claim_id)["status"], "superseded")
        self.assertEqual(self.audit_actions().count("claim_certified"), audits_before)


if __name__ == "__main__":
    unittest.main()

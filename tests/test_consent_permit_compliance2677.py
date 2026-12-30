"""Consent/permit compliance register (SPD Appendix B(n)(i)).

Hand figures: CP-1..CP-5, compliant CP-1,2,4,5 (4),
issues CP-3 (1). Standing 5, compliant 4, issues 1.
Cancel CP-5: standing 4, compliant 3, issues 1; restore.
Correct CP-3 to compliant: compliant 5, issues 0, history
keeps issues.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class ConsentPermitCompliance2677Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    def create(self, **over):
        form = {
            "reference": ["CP-1"],
            "reporting_period": ["2027-02"],
            "consent_permit": ["quarry operating permit Q-77"],
            "scope": ["quarry and haul road"],
            "compliance_state": ["compliant"],
            "compliance_statement": ["all permit conditions met in period"],
            "issues_actions": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/consent-permit-compliance", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="CP-2",
                consent_permit="water abstraction consent W-12",
                scope="river intake for works",
                compliance_statement="abstraction within consented limit",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="CP-3",
                consent_permit="batch plant emission permit E-9",
                scope="batch plant",
                compliance_state="issues",
                compliance_statement="",
                issues_actions="dust filter overdue; replacement ordered, fit by 2027-03-05",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="CP-4",
                consent_permit="borrow area restoration consent B-3",
                scope="borrow area",
                compliance_statement="restoration conditions followed",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="CP-5",
                consent_permit="spoil area permit S-21",
                scope="spoil area",
                compliance_statement="disposal only in permitted cells",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/consent-permit-compliance")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.consent_permit_compliance_totals(self.cid)
        return (t["standing"], t["compliant"], t["issues"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 4, 1))
        body = self.page()
        self.assertIn("Appendix B(n)(i)", body)
        self.assertIn("issues against Appendix B(n)(i)", body)
        rows = {r["reference"]: r for r in self.store.list_consent_permit_compliance(self.cid)}
        status, *_ = self.post(
            f"/consent-permit-compliance/{rows['CP-5']['id']}/cancel",
            {"reason": ["duplicate entry"]},
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 3, 1))
        status, *_ = self.post(
            f"/consent-permit-compliance/{rows['CP-5']['id']}/restore",
            {"reason": ["entry stands"]},
        )
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/consent-permit-compliance/{rows['CP-3']['id']}/correct",
            {
                "consent_permit": ["batch plant emission permit E-9"],
                "scope": ["batch plant"],
                "compliance_state": ["compliant"],
                "compliance_statement": ["filter fitted 2027-03-04, emissions within permit"],
                "issues_actions": [""],
                "reason": ["filter fitted, compliance reached"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 5, 0))
        row = self.store.get_consent_permit_compliance(rows["CP-3"]["id"])
        self.assertIn("issues", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "CP-9", "reporting_period": ""},
            {"reference": "CP-9", "consent_permit": ""},
            {"reference": "CP-9", "scope": ""},
            {"reference": "CP-9", "compliance_state": ""},
            {"reference": "CP-9", "compliance_state": "assumed"},
            {"reference": "CP-9", "compliance_statement": ""},
            {"reference": "CP-9", "issues_actions": "cross-state text"},
            {
                "reference": "CP-9",
                "compliance_state": "issues",
                "issues_actions": "",
            },
            {
                "reference": "CP-9",
                "compliance_state": "issues",
                "issues_actions": "issue listed",
            },
            {"reference": " cp-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.consent_permit_compliance_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/consent-permit-compliance",
            {"reference": ["CP-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

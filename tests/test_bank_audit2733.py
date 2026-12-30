"""Bank inspection/audit register (Appendix A 2.2(e)).

Hand figures: BA-1..BA-5, permitted BA-1,2,3,4 (4),
refused BA-5 (1), standing 5. Cancel BA-5: 4/4/0,
restore back. Correct BA-3 to refused: 5/3/2, history
keeps permitted.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class BankAudit2733Test(unittest.TestCase):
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
            "reference": ["BA-1"],
            "requested_on": ["2027-02-10"],
            "auditor": ["Bank-appointed auditor, Audit Firm A"],
            "subject_party": ["Contractor head office"],
            "material_kind": ["accounts"],
            "relation": ["contract_execution"],
            "access_status": ["permitted"],
            "access_details": ["ledgers opened to auditor on site"],
            "refusal_reason": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/bank-audits", form)

    def refused(self, reference):
        return self.create(
            reference=reference,
            material_kind="records",
            relation="procurement",
            access_status="refused",
            access_details="",
            refusal_reason="subcontractor declined to open records",
        )

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.create(reference="BA-2", material_kind="records")[0], 303)
        self.assertEqual(self.create(reference="BA-3", material_kind="other_documents")[0], 303)
        self.assertEqual(self.create(reference="BA-4", relation="selection")[0], 303)
        self.assertEqual(self.refused("BA-5")[0], 303)

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/bank-audits")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.bank_audit_totals(self.cid)
        return (t["standing"], t["permitted"], t["refused"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 4, 1))
        body = self.page()
        self.assertIn("Appendix A", body)
        self.assertIn("2.2(e)", body)
        rows = {r["reference"]: r for r in self.store.list_bank_audits(self.cid)}
        status, *_ = self.post(f"/bank-audits/{rows['BA-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 4, 0))
        status, *_ = self.post(f"/bank-audits/{rows['BA-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/bank-audits/{rows['BA-3']['id']}/correct",
            {
                "requested_on": ["2027-02-10"],
                "auditor": ["Bank-appointed auditor, Audit Firm A"],
                "subject_party": ["Contractor head office"],
                "material_kind": ["other_documents"],
                "relation": ["contract_execution"],
                "access_status": ["refused"],
                "access_details": [""],
                "refusal_reason": ["documents withheld by agent"],
                "reason": ["auditor reported refusal"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 3, 2))
        row = self.store.get_bank_audit(rows["BA-3"]["id"])
        self.assertIn("permitted", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "BA-9", "requested_on": ""},
            {"reference": "BA-9", "auditor": ""},
            {"reference": "BA-9", "subject_party": ""},
            {"reference": "BA-9", "material_kind": ""},
            {"reference": "BA-9", "material_kind": "everything"},
            {"reference": "BA-9", "relation": ""},
            {"reference": "BA-9", "relation": "unrelated"},
            {"reference": "BA-9", "access_status": ""},
            {"reference": "BA-9", "access_status": "assumed"},
            {"reference": "BA-9", "access_details": ""},
            {"reference": "BA-9", "refusal_reason": "typed on permitted"},
            {
                "reference": "BA-9",
                "access_status": "refused",
                "access_details": "",
                "refusal_reason": "",
            },
            {
                "reference": "BA-9",
                "access_status": "refused",
                "access_details": "opened anyway",
                "refusal_reason": "declined",
            },
            {"reference": " ba-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.bank_audit_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/bank-audits",
            {"reference": ["BA-1"]},
            None,
        )
        self.assertEqual(status, 403)

"""C-ESMP/ESIP compliance register (Appendix B(n)(ii)).

Hand figures: CE-1..CE-5, compliant CE-1,2,3 (3),
issues CE-4,5 (2), standing 5. Cancel CE-5: 4/3/1,
restore back. Correct CE-3 to issues: 5/2/3, history
keeps compliant.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class CesmpCompliance2684Test(unittest.TestCase):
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
            "reference": ["CE-1"],
            "reporting_period": ["2027-02"],
            "requirement": ["C-ESMP dust suppression at crusher"],
            "compliance_status": ["compliant"],
            "compliance_statement": ["water bowser running, no complaints"],
            "issues": [""],
            "actions": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/cesmp-compliance", form)

    def issues(self, reference):
        return self.create(
            reference=reference,
            compliance_status="issues",
            compliance_statement="",
            issues="boundary marking missing at borrow area",
            actions="marking crew booked, done next period",
        )

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.create(reference="CE-2")[0], 303)
        self.assertEqual(self.create(reference="CE-3")[0], 303)
        self.assertEqual(self.issues("CE-4")[0], 303)
        self.assertEqual(self.issues("CE-5")[0], 303)

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/cesmp-compliance")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.cesmp_compliance_totals(self.cid)
        return (t["standing"], t["compliant"], t["issues"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 3, 2))
        body = self.page()
        self.assertIn("Appendix B(n)(ii)", body)
        self.assertIn("C-ESMP", body)
        rows = {r["reference"]: r for r in self.store.list_cesmp_compliance(self.cid)}
        status, *_ = self.post(f"/cesmp-compliance/{rows['CE-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 3, 1))
        status, *_ = self.post(f"/cesmp-compliance/{rows['CE-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/cesmp-compliance/{rows['CE-3']['id']}/correct",
            {
                "requirement": ["C-ESMP dust suppression at crusher"],
                "compliance_status": ["issues"],
                "compliance_statement": [""],
                "issues": ["bowser broken two days"],
                "actions": ["hire bowser taken, repair ordered"],
                "reason": ["inspection found gap"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 2, 3))
        row = self.store.get_cesmp_compliance(rows["CE-3"]["id"])
        self.assertIn("compliant", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "CE-9", "reporting_period": ""},
            {"reference": "CE-9", "requirement": ""},
            {"reference": "CE-9", "compliance_status": ""},
            {"reference": "CE-9", "compliance_status": "assumed"},
            {"reference": "CE-9", "compliance_statement": ""},
            {"reference": "CE-9", "issues": "gap typed on compliant"},
            {"reference": "CE-9", "actions": "action typed on compliant"},
            {
                "reference": "CE-9",
                "compliance_status": "issues",
                "compliance_statement": "",
                "issues": "",
                "actions": "crew booked",
            },
            {
                "reference": "CE-9",
                "compliance_status": "issues",
                "compliance_statement": "",
                "issues": "gap",
                "actions": "",
            },
            {
                "reference": "CE-9",
                "compliance_status": "issues",
                "compliance_statement": "all fine",
                "issues": "gap",
                "actions": "crew booked",
            },
            {"reference": " ce-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.cesmp_compliance_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/cesmp-compliance",
            {"reference": ["CE-1"]},
            None,
        )
        self.assertEqual(status, 403)

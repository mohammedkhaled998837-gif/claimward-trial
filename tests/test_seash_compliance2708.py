"""SEA/SH action plan compliance register (Appendix B(n)(iii)).

Hand figures: SS-1..SS-5, compliant SS-1,2,3 (3),
issues SS-4,5 (2), standing 5. Cancel SS-5: 4/3/1,
restore back. Correct SS-3 to issues: 5/2/3, history
keeps compliant.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class SeashCompliance2708Test(unittest.TestCase):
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
            "reference": ["SS-1"],
            "reporting_period": ["2027-02"],
            "requirement": ["SEA/SH code of conduct signed by all crews"],
            "compliance_status": ["compliant"],
            "compliance_statement": ["code signed and induction held, no issues reported"],
            "issues": [""],
            "actions": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/seash-compliance", form)

    def issues(self, reference):
        return self.create(
            reference=reference,
            compliance_status="issues",
            compliance_statement="",
            issues="reporting channel poster missing at camp gate",
            actions="poster printed, installed next period",
        )

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.create(reference="SS-2")[0], 303)
        self.assertEqual(self.create(reference="SS-3")[0], 303)
        self.assertEqual(self.issues("SS-4")[0], 303)
        self.assertEqual(self.issues("SS-5")[0], 303)

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/seash-compliance")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.seash_compliance_totals(self.cid)
        return (t["standing"], t["compliant"], t["issues"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 3, 2))
        body = self.page()
        self.assertIn("Appendix B(n)(iii)", body)
        self.assertIn("SEA/SH", body)
        rows = {r["reference"]: r for r in self.store.list_seash_compliance(self.cid)}
        status, *_ = self.post(f"/seash-compliance/{rows['SS-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 3, 1))
        status, *_ = self.post(f"/seash-compliance/{rows['SS-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/seash-compliance/{rows['SS-3']['id']}/correct",
            {
                "requirement": ["SEA/SH code of conduct signed by all crews"],
                "compliance_status": ["issues"],
                "compliance_statement": [""],
                "issues": ["poster torn down twice"],
                "actions": ["replacement printed, guard briefed"],
                "reason": ["inspection found gap"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 2, 3))
        row = self.store.get_seash_compliance(rows["SS-3"]["id"])
        self.assertIn("compliant", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "SS-9", "reporting_period": ""},
            {"reference": "SS-9", "requirement": ""},
            {"reference": "SS-9", "compliance_status": ""},
            {"reference": "SS-9", "compliance_status": "assumed"},
            {"reference": "SS-9", "compliance_statement": ""},
            {"reference": "SS-9", "issues": "gap typed on compliant"},
            {"reference": "SS-9", "actions": "action typed on compliant"},
            {
                "reference": "SS-9",
                "compliance_status": "issues",
                "compliance_statement": "",
                "issues": "",
                "actions": "crew booked",
            },
            {
                "reference": "SS-9",
                "compliance_status": "issues",
                "compliance_statement": "",
                "issues": "gap",
                "actions": "",
            },
            {
                "reference": "SS-9",
                "compliance_status": "issues",
                "compliance_statement": "all fine",
                "issues": "gap",
                "actions": "crew booked",
            },
            {"reference": " ss-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.seash_compliance_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/seash-compliance",
            {"reference": ["SS-1"]},
            None,
        )
        self.assertEqual(status, 403)

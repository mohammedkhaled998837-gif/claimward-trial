"""Health and Safety Management Plan compliance register
(SPD Appendix B(n)(iv)).

Hand figures: HS-1..HS-5, compliant HS-1,2,3,4 (4),
issues HS-5 (1). Standing 5, compliant 4, issues 1.
Cancel HS-5: standing 4, compliant 4, issues 0; restore
back. Correct HS-3 to issues: compliant 3, issues 2,
history keeps compliant.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class HsmpCompliance2713Test(unittest.TestCase):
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
            "reference": ["HS-1"],
            "reporting_period": ["2027-02"],
            "requirement": ["daily toolbox talks before work starts"],
            "compliance_state": ["compliant"],
            "statement": ["talks held every working day, attendance sheets filed"],
            "issues_actions": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/hsmp-compliance", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="HS-2",
                requirement="permit to work for hot works",
                statement="permits issued and closed for all hot works in period",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="HS-3",
                requirement="scaffold inspection tags current",
                compliance_state="compliant",
                statement="tags checked weekly, all current at period end",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="HS-4",
                requirement="first aid kits stocked at each work front",
                statement="kits inspected 2027-02-05, restocked where used",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="HS-5",
                requirement="edge protection on roof slab openings",
                compliance_state="issues",
                statement="",
                issues_actions=(
                    "two openings unguarded 2027-02-12; barriers fitted same day, daily check added to supervisor round"
                ),
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/hsmp-compliance")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.hsmp_compliance_totals(self.cid)
        return (t["standing"], t["compliant"], t["issues"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        # Hand calc from seed: HS-1,2,3,4 compliant, HS-5 issues.
        self.assertEqual(self.totals(), (5, 4, 1))
        body = self.page()
        self.assertIn("Appendix B(n)(iv)", body)
        self.assertIn("issues against Appendix B(n)(iv)", body)
        rows = {r["reference"]: r for r in self.store.list_hsmp_compliance(self.cid)}
        status, *_ = self.post(
            f"/hsmp-compliance/{rows['HS-5']['id']}/cancel",
            {"reason": ["duplicate entry"]},
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 4, 0))
        status, *_ = self.post(
            f"/hsmp-compliance/{rows['HS-5']['id']}/restore",
            {"reason": ["entry stands"]},
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (5, 4, 1))
        status, _, payload, _ = self.post(
            f"/hsmp-compliance/{rows['HS-3']['id']}/correct",
            {
                "requirement": ["scaffold inspection tags current"],
                "compliance_state": ["issues"],
                "statement": [""],
                "issues_actions": (
                    "three tags expired at 2027-02-18 check; scaffold re-inspected and retagged, weekly check diarised"
                ),
                "reason": ["expired tags found after statement drafted"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 3, 2))
        row = self.store.get_hsmp_compliance(rows["HS-3"]["id"])
        self.assertIn("compliant", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "HS-9", "reporting_period": ""},
            {"reference": "HS-9", "requirement": ""},
            {"reference": "HS-9", "compliance_state": ""},
            {"reference": "HS-9", "compliance_state": "assumed"},
            {"reference": "HS-9", "statement": ""},
            {"reference": "HS-9", "issues_actions": "crossed text"},
            {
                "reference": "HS-9",
                "compliance_state": "issues",
                "issues_actions": "",
            },
            {
                "reference": "HS-9",
                "compliance_state": "issues",
                "issues_actions": "listed",
            },
            {"reference": " hs-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.hsmp_compliance_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/hsmp-compliance",
            {"reference": ["HS-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

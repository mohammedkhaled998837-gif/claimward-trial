"""Unresolved ES issues register (Appendix B(n)(v)).

Hand figures: UI-1..UI-5 kinds violation/equipment/covers/
spill/other, standing 5, named-kind 4, other 1. Cancel
UI-5: 4/4/0, restore back. Correct UI-3 to other+detail:
5/3/2, history keeps vehicle_covers.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class UnresolvedEsIssues2721Test(unittest.TestCase):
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
            "reference": ["UI-1"],
            "reporting_period": ["2027-02"],
            "issue": ["dust violation at crusher still open"],
            "cross_reference": ["Appendix B(m)(i) dust control"],
            "issue_kind": ["continued_violation"],
            "other_detail": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/unresolved-es-issues", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.create(reference="UI-2", issue_kind="equipment_failure")[0], 303)
        self.assertEqual(self.create(reference="UI-3", issue_kind="vehicle_covers")[0], 303)
        self.assertEqual(self.create(reference="UI-4", issue_kind="spill_not_dealt")[0], 303)
        self.assertEqual(
            self.create(
                reference="UI-5",
                issue_kind="other",
                other_detail="night lighting complaint still open",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/unresolved-es-issues")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.unresolved_es_issues_totals(self.cid)
        return (t["standing"], t["named_kind"], t["other"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 4, 1))
        body = self.page()
        self.assertIn("Appendix B(n)(v)", body)
        rows = {r["reference"]: r for r in self.store.list_unresolved_es_issues(self.cid)}
        status, *_ = self.post(f"/unresolved-es-issues/{rows['UI-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 4, 0))
        status, *_ = self.post(f"/unresolved-es-issues/{rows['UI-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/unresolved-es-issues/{rows['UI-3']['id']}/correct",
            {
                "issue": ["covers fitted but tarpaulin tearing"],
                "cross_reference": ["Appendix B(m)(i) dust control"],
                "issue_kind": ["other"],
                "other_detail": ["tarpaulin quality, not missing covers"],
                "reason": ["inspection reclassified"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 3, 2))
        row = self.store.get_unresolved_es_issues(rows["UI-3"]["id"])
        self.assertIn("vehicle_covers", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "UI-9", "reporting_period": ""},
            {"reference": "UI-9", "issue": ""},
            {"reference": "UI-9", "cross_reference": ""},
            {"reference": "UI-9", "issue_kind": ""},
            {"reference": "UI-9", "issue_kind": "assumed"},
            {"reference": "UI-9", "other_detail": "detail typed on named kind"},
            {"reference": "UI-9", "issue_kind": "other", "other_detail": ""},
            {"reference": " ui-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.unresolved_es_issues_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/unresolved-es-issues",
            {"reference": ["UI-1"]},
            None,
        )
        self.assertEqual(status, 403)

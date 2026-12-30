"""Insurance alterations register (SPD GCC 13.3).

Hand figures: IA-1 approved, IA-2 approved, IA-3 not_approved,
IA-4 not_yet, IA-5 not_yet. Standing 5, approved 2,
not_approved 1, not_yet 2. Cancel IA-5: 4/2/1/1, restore
back. Correct IA-4 to approved: approved 3, not_yet 1,
history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class InsuranceAlterations2380Test(unittest.TestCase):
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
            "reference": ["IA-1"],
            "policy_reference": ["POL-7"],
            "alteration": ["deductible raised"],
            "alteration_date": ["2027-02-01"],
            "approval_state": ["approved"],
            "decision_reference": ["PM-31"],
            "decision_date": ["2027-02-10"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/insurance-alterations", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.create(reference="IA-2", policy_reference="POL-8")[0], 303)
        self.assertEqual(
            self.create(
                reference="IA-3",
                approval_state="not_approved",
                decision_reference="PM-32",
            )[0],
            303,
        )
        for ref in ("IA-4", "IA-5"):
            self.assertEqual(
                self.create(
                    reference=ref,
                    approval_state="not_yet",
                    decision_reference="",
                    decision_date="",
                )[0],
                303,
            )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/insurance-alterations")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        totals = self.store.insurance_alteration_totals(self.cid)
        self.assertEqual(
            (totals["standing"], totals["approved"], totals["not_approved"], totals["not_yet"]),
            (5, 2, 1, 2),
        )
        body = self.page()
        self.assertIn("GCC 13.3", body)
        self.assertIn("shall not be made", body)
        rows = {r["reference"]: r for r in self.store.list_insurance_alterations(self.cid)}
        status, *_ = self.post(f"/insurance-alterations/{rows['IA-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        totals = self.store.insurance_alteration_totals(self.cid)
        self.assertEqual(
            (totals["standing"], totals["approved"], totals["not_approved"], totals["not_yet"]),
            (4, 2, 1, 1),
        )
        status, *_ = self.post(f"/insurance-alterations/{rows['IA-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/insurance-alterations/{rows['IA-4']['id']}/correct",
            {
                "approval_state": ["approved"],
                "decision_reference": ["PM-40"],
                "decision_date": ["2027-03-01"],
                "reason": ["PM approved"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.insurance_alteration_totals(self.cid)
        self.assertEqual((totals["approved"], totals["not_yet"]), (3, 1))
        row = self.store.get_insurance_alteration(rows["IA-4"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "IA-9", "policy_reference": ""},
            {"reference": "IA-9", "alteration": ""},
            {"reference": "IA-9", "alteration_date": "01/02/2027"},
            {"reference": "IA-9", "approval_state": ""},
            {"reference": "IA-9", "approval_state": "assumed"},
            {"reference": "IA-9", "decision_reference": ""},
            {"reference": "IA-9", "decision_date": ""},
            {"reference": "IA-9", "decision_date": "2027-01-15"},
            {
                "reference": "IA-9",
                "approval_state": "not_yet",
                "decision_reference": "PM-31",
                "decision_date": "",
            },
            {
                "reference": "IA-9",
                "approval_state": "not_yet",
                "decision_reference": "",
                "decision_date": "2027-02-10",
            },
            {"reference": " ia-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.insurance_alteration_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/insurance-alterations",
            {"reference": ["IA-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

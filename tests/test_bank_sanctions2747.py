"""Bank sanctions/ineligibility register (Appendix A 2.2(d)).

Hand figures: BS-1..BS-5, indefinite BS-1,2 (2), stated
BS-3,4,5 (3), standing 5. Cancel BS-5: 4/2/2, restore
back. Correct BS-3 to indefinite: 5/3/2, history keeps
stated.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class BankSanctions2747Test(unittest.TestCase):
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
            "reference": ["BS-1"],
            "declared_on": ["2027-02-01"],
            "party_name": ["Example Trading Co"],
            "party_kind": ["firm"],
            "practice": ["corrupt"],
            "period_kind": ["indefinite"],
            "stated_period": [""],
            "scope": ["award_benefit"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/bank-sanctions", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(reference="BS-2", party_name="A Person", party_kind="individual", practice="fraudulent")[0],
            303,
        )
        for ref, scope in (
            ("BS-3", "nominated_role"),
            ("BS-4", "loan_proceeds_participation"),
            ("BS-5", "award_benefit"),
        ):
            self.assertEqual(
                self.create(
                    reference=ref,
                    party_name=f"Firm {ref}",
                    practice="collusive",
                    period_kind="stated",
                    stated_period="3 years from declaration",
                    scope=scope,
                )[0],
                303,
            )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/bank-sanctions")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.bank_sanctions_totals(self.cid)
        return (t["standing"], t["indefinite"], t["stated"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 2, 3))
        body = self.page()
        self.assertIn("Appendix A", body)
        self.assertIn("2.2(d)", body)
        rows = {r["reference"]: r for r in self.store.list_bank_sanctions(self.cid)}
        status, *_ = self.post(f"/bank-sanctions/{rows['BS-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 2, 2))
        status, *_ = self.post(f"/bank-sanctions/{rows['BS-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/bank-sanctions/{rows['BS-3']['id']}/correct",
            {
                "party_name": ["Firm BS-3"],
                "party_kind": ["firm"],
                "practice": ["collusive"],
                "period_kind": ["indefinite"],
                "stated_period": [""],
                "scope": ["nominated_role"],
                "reason": ["declaration was indefinite, not stated"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 3, 2))
        row = self.store.get_bank_sanction(rows["BS-3"]["id"])
        self.assertIn("stated", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "BS-9", "declared_on": ""},
            {"reference": "BS-9", "party_name": ""},
            {"reference": "BS-9", "party_kind": ""},
            {"reference": "BS-9", "party_kind": "assumed"},
            {"reference": "BS-9", "practice": ""},
            {"reference": "BS-9", "practice": "rude"},
            {"reference": "BS-9", "period_kind": ""},
            {"reference": "BS-9", "stated_period": "3 years"},
            {"reference": "BS-9", "period_kind": "stated", "stated_period": ""},
            {"reference": "BS-9", "scope": ""},
            {"reference": "BS-9", "scope": "everything"},
            {"reference": " bs-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.bank_sanctions_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/bank-sanctions",
            {"reference": ["BS-1"]},
            None,
        )
        self.assertEqual(status, 403)

"""Ethics requirement register (Appendix A 2.1).

Hand figures: ET-1..ET-5, observed 4, concern 1, standing
5. Cancel ET-5: 4/4/0, restore back. Correct ET-3 to
concern: 5/3/2, history keeps observed.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class EthicsRequirements2777Test(unittest.TestCase):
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
            "reference": ["ET-1"],
            "recorded_on": ["2027-02-10"],
            "party": ["Main contractor site team"],
            "party_kind": ["contractor"],
            "phase": ["contract_execution"],
            "standing_kind": ["observed"],
            "statement": ["highest standard of ethics observed; refrained from Fraud and Corruption"],
            "concern_detail": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/ethics-requirements", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.create(reference="ET-2", party_kind="subcontractor", phase="selection")[0], 303)
        self.assertEqual(self.create(reference="ET-3", party_kind="agent_declared", phase="procurement")[0], 303)
        self.assertEqual(self.create(reference="ET-4", party_kind="personnel")[0], 303)
        self.assertEqual(
            self.create(
                reference="ET-5",
                party_kind="agent_undeclared",
                standing_kind="concern",
                statement="",
                concern_detail="undeclared agent approached supplier for a payment",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/ethics-requirements")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.ethics_requirements_totals(self.cid)
        return (t["standing"], t["observed"], t["concern"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 4, 1))
        body = self.page()
        self.assertIn("Appendix A 2.1", body)
        rows = {r["reference"]: r for r in self.store.list_ethics_requirements(self.cid)}
        status, *_ = self.post(f"/ethics-requirements/{rows['ET-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 4, 0))
        status, *_ = self.post(f"/ethics-requirements/{rows['ET-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/ethics-requirements/{rows['ET-3']['id']}/correct",
            {
                "party": ["Declared agent for permits"],
                "party_kind": ["agent_declared"],
                "phase": ["procurement"],
                "standing_kind": ["concern"],
                "statement": [""],
                "concern_detail": ["agent solicited a facilitation payment"],
                "reason": ["report received after undertaking"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 3, 2))
        row = self.store.get_ethics_requirements(rows["ET-3"]["id"])
        self.assertIn("observed", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "ET-9", "recorded_on": ""},
            {"reference": "ET-9", "party": ""},
            {"reference": "ET-9", "party_kind": ""},
            {"reference": "ET-9", "party_kind": "assumed"},
            {"reference": "ET-9", "phase": ""},
            {"reference": "ET-9", "phase": "assumed"},
            {"reference": "ET-9", "standing_kind": ""},
            {"reference": "ET-9", "standing_kind": "assumed"},
            {"reference": "ET-9", "statement": ""},
            {"reference": "ET-9", "concern_detail": "concern typed on observed"},
            {
                "reference": "ET-9",
                "standing_kind": "concern",
                "statement": "statement typed on concern",
                "concern_detail": "a concern",
            },
            {"reference": "ET-9", "standing_kind": "concern", "statement": "", "concern_detail": ""},
            {"reference": " et-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.ethics_requirements_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/ethics-requirements",
            {"reference": ["ET-1"]},
            None,
        )
        self.assertEqual(status, 403)

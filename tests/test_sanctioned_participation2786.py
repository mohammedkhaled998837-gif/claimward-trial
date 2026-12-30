"""Sanctioned-party participation checks (Appendix A 2.2(d) fn 1).

Hand figures: SP-1..SP-5, barred SP-1..SP-4 (4), cleared
SP-5 (1), standing 5. Cancel SP-5: 4/4/0, restore back.
Correct SP-3 to cleared: 5/3/2, history keeps barred.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class SanctionedParticipation2786Test(unittest.TestCase):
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
            "reference": ["SP-1"],
            "checked_on": ["2027-02-01"],
            "party_name": ["Example Trading Co"],
            "participation": ["prequalification"],
            "outcome": ["barred"],
            "bar_details": ["sanctioned party, ineligible to be awarded"],
            "clearance_basis": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/sanctioned-participation", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        parts = (
            ("SP-2", "expression_of_interest"),
            ("SP-3", "bidding_nominated_subcontractor"),
            ("SP-4", "addendum_material_modification"),
        )
        for ref, part in parts:
            self.assertEqual(
                self.create(reference=ref, party_name=f"Firm {ref}", participation=part)[0],
                303,
            )
        self.assertEqual(
            self.create(
                reference="SP-5",
                party_name="Firm SP-5",
                participation="bidding_direct",
                outcome="cleared",
                bar_details="",
                clearance_basis="not a sanctioned party on the list checked",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/sanctioned-participation")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.sanctioned_participation_totals(self.cid)
        return (t["standing"], t["barred"], t["cleared"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 4, 1))
        body = self.page()
        self.assertIn("Appendix A", body)
        self.assertIn("2.2(d)", body)
        rows = {r["reference"]: r for r in self.store.list_sanctioned_participation(self.cid)}
        status, *_ = self.post(
            f"/sanctioned-participation/{rows['SP-5']['id']}/cancel", {"reason": ["duplicate entry"]}
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 4, 0))
        status, *_ = self.post(f"/sanctioned-participation/{rows['SP-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/sanctioned-participation/{rows['SP-3']['id']}/correct",
            {
                "party_name": ["Firm SP-3"],
                "participation": ["bidding_nominated_subcontractor"],
                "outcome": ["cleared"],
                "bar_details": [""],
                "clearance_basis": ["sanction period had ended before the bid"],
                "reason": ["check re-run against current list"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 3, 2))
        row = self.store.get_sanctioned_participation(rows["SP-3"]["id"])
        self.assertIn("barred", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "SP-9", "checked_on": ""},
            {"reference": "SP-9", "party_name": ""},
            {"reference": "SP-9", "participation": ""},
            {"reference": "SP-9", "participation": "attending"},
            {"reference": "SP-9", "outcome": ""},
            {"reference": "SP-9", "outcome": "maybe"},
            {"reference": "SP-9", "bar_details": ""},
            {"reference": "SP-9", "clearance_basis": "looks fine"},
            {"reference": "SP-9", "outcome": "cleared", "bar_details": "barred anyway"},
            {"reference": "SP-9", "outcome": "cleared", "bar_details": "", "clearance_basis": ""},
            {"reference": " sp-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.sanctioned_participation_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/sanctioned-participation",
            {"reference": ["SP-1"]},
            None,
        )
        self.assertEqual(status, 403)

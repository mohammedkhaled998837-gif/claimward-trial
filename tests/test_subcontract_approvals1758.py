"""Subcontracting & assignment approval register (SPD GCC 7.1-7.2).

Hand figures: SUB-1758 subcontract named in Contract,
submitted 2027-02-01, PM approved 2027-02-05. SUB-1758B
subcontract not named, submitted 2027-02-02, SEA/SH
declaration 2027-02-03, PM approved 2027-02-06. SUB-1758C
subcontract not named, submitted 2027-02-04, no declaration;
approving it refused (GCC 7.2). ASG-1758 assignment
submitted 2027-02-07, Employer rejected in writing
2027-02-10. Standing 4, subcontracts 3, assignments 1,
approved 2, rejected 1, awaiting 1, not-named without
declaration 1; awaiting waited 10 days at as-of 2027-02-14.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class SubcontractApprovals1758Test(unittest.TestCase):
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
            "reference": ["SUB-1758"],
            "kind": ["subcontract"],
            "party_name": ["Delta Piling Co"],
            "work_scope": ["bored piles, grid A-D"],
            "named_in_contract": ["yes"],
            "submitted_date": ["2027-02-01"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/subcontract-approvals", form)

    def declare(self, rid, **over):
        form = {"declaration_date": ["2027-02-03"], "declaration_reference": ["SEA-1758"]}
        form.update(over)
        return self.post(f"/subcontract-approvals/{rid}/declaration", form)

    def decide(self, rid, **over):
        form = {
            "decision": ["approve"],
            "decision_date": ["2027-02-05"],
            "decision_reference": ["PM-APP-1758"],
        }
        form.update(over)
        return self.post(f"/subcontract-approvals/{rid}/decision", form)

    def build(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference=["SUB-1758B"],
                party_name=["Nile Electrical"],
                work_scope=["cabling and containment"],
                named_in_contract=["no"],
                submitted_date=["2027-02-02"],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["SUB-1758C"],
                party_name=["Sahara Scaffolding"],
                work_scope=["access scaffolding"],
                named_in_contract=["no"],
                submitted_date=["2027-02-04"],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["ASG-1758"],
                kind=["assignment"],
                party_name=["United Builders"],
                work_scope=["assignment of the whole Contract"],
                named_in_contract=["no"],
                submitted_date=["2027-02-07"],
            )[0],
            303,
        )
        rows = self.store.list_subcontract_approvals(self.cid)
        self.assertEqual(
            [r["reference"] for r in rows],
            ["SUB-1758", "SUB-1758B", "SUB-1758C", "ASG-1758"],
        )
        self.assertEqual(self.decide(rows[0]["id"])[0], 303)
        self.assertEqual(self.declare(rows[1]["id"])[0], 303)
        self.assertEqual(
            self.decide(
                rows[1]["id"],
                decision_date=["2027-02-06"],
                decision_reference=["PM-APP-1758B"],
            )[0],
            303,
        )
        self.assertEqual(
            self.decide(
                rows[3]["id"],
                decision=["reject"],
                decision_date=["2027-02-10"],
                decision_reference=["EMP-1758"],
            )[0],
            303,
        )
        return rows

    def test_hand_figures_and_page(self):
        rows = self.build()
        # approving a not-named subcontractor without the GCC 7.2
        # declaration is refused named, nothing changes
        status, _, payload, _ = self.decide(rows[2]["id"], decision_date=["2027-02-08"])
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("7.2", payload.decode())
        totals = self.store.subcontract_approval_totals(self.cid)
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(totals["subcontracts"], 3)
        self.assertEqual(totals["assignments"], 1)
        self.assertEqual(totals["approved"], 2)
        self.assertEqual(totals["rejected"], 1)
        self.assertEqual(totals["awaiting_decision"], 1)
        self.assertEqual(totals["unnamed_without_declaration"], 1)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/subcontract-approvals?as_of=2027-02-14")
        self.assertEqual(status, 200)
        text = payload.decode()
        for needle in ("GCC 7.1", "GCC 7.2", "SUB-1758C", "10 days", "Project Manager", "Employer"):
            self.assertIn(needle, text)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/subcontract-approvals")
        self.assertEqual(status, 200)
        self.assertNotIn("10 days", payload.decode())

    def test_refusals_store_nothing(self):
        for over in (
            {"kind": [""]},
            {"named_in_contract": [""]},
            {"party_name": [""]},
            {"work_scope": [""]},
            {"submitted_date": [""]},
            {"reference": [""]},
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.list_subcontract_approvals(self.cid), [])
        self.assertEqual(self.create()[0], 303)
        status, _, payload, _ = self.create(reference=["sub-1758\u2060"])
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(len(self.store.list_subcontract_approvals(self.cid)), 1)

    def test_declaration_decision_refusals_and_undo(self):
        rows = self.build()
        # declaration on an assignment refused (GCC 7.2 is subcontractors)
        self.assertEqual(self.declare(rows[3]["id"])[0], 400)
        # second declaration / second decision refused
        self.assertEqual(self.declare(rows[1]["id"])[0], 400)
        self.assertEqual(self.decide(rows[0]["id"])[0], 400)
        # decision before submission refused
        self.assertEqual(self.decide(rows[2]["id"], decision_date=["2027-02-01"])[0], 400)
        # empty decision / reference refused
        self.assertEqual(self.decide(rows[2]["id"], decision=[""])[0], 400)
        self.assertEqual(self.decide(rows[2]["id"], decision_reference=[""])[0], 400)
        # withdrawing the declaration under a standing approval refused
        status, _, _, _ = self.post(
            f"/subcontract-approvals/{rows[1]['id']}/withdraw-declaration",
            {"reason": ["wrong form"]},
        )
        self.assertEqual(status, 400)
        # withdraw decision with reason: approved falls, history preserved
        status, _, _, _ = self.post(
            f"/subcontract-approvals/{rows[1]['id']}/withdraw-decision",
            {"reason": ["approval letter was for another scope"]},
        )
        self.assertEqual(status, 303)
        totals = self.store.subcontract_approval_totals(self.cid)
        self.assertEqual(totals["approved"], 1)
        self.assertEqual(totals["awaiting_decision"], 2)
        row = self.store.get_subcontract_approval(rows[1]["id"])
        self.assertIn("PM-APP-1758B", row["history"])
        # now the declaration can be withdrawn, and approval refused again
        status, _, _, _ = self.post(
            f"/subcontract-approvals/{rows[1]['id']}/withdraw-declaration",
            {"reason": ["declaration signed by wrong entity"]},
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.store.subcontract_approval_totals(self.cid)["unnamed_without_declaration"], 2)
        self.assertEqual(self.decide(rows[1]["id"], decision_date=["2027-02-12"])[0], 400)
        # cancel / restore with reason
        rid = rows[2]["id"]
        self.assertEqual(
            self.post(f"/subcontract-approvals/{rid}/cancel", {"reason": ["scope dropped"]})[0],
            303,
        )
        self.assertEqual(self.store.subcontract_approval_totals(self.cid)["standing"], 3)
        self.assertEqual(
            self.post(f"/subcontract-approvals/{rid}/restore", {"reason": ["scope back"]})[0],
            303,
        )
        self.assertEqual(self.store.subcontract_approval_totals(self.cid)["standing"], 4)


if __name__ == "__main__":
    unittest.main()

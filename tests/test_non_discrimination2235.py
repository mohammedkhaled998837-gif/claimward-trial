"""Non-discrimination and equal opportunity register (SPD GCC 9.4.18).

Hand figures: ND-1 recruitment inherent proceeded; ND-2
compensation unrelated discrimination not yet remedied; ND-3
training access special measure (women) proceeded; ND-4 promotion
inherent not proceeded; ND-5 disciplinary unrelated discrimination
remedied. Standing 5, proceeded 2, not proceeded 1, discrimination
2, remedied 1, not yet remedied 1, special 1, inherent 2, unrelated
2. Cancel ND-4: standing 4, not proceeded 0, inherent 1; restore
back. Correct ND-2 to remedied: remedied 2, not yet 0, history
keeps discrimination_not_yet_remedied.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class NonDiscrimination2235Test(unittest.TestCase):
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
            "reference": ["ND-1"],
            "personnel": ["Welder applicants, batch A"],
            "aspect": ["recruitment_hiring"],
            "decision": ["Shortlist for welding test"],
            "decision_date": ["2027-01-10"],
            "basis": ["inherent_requirement"],
            "basis_detail": ["Certified welding qualification for the joint type"],
            "special_group": [""],
            "special_group_detail": [""],
            "outcome": ["proceeded"],
            "remedy_date": [""],
            "remedy_action": [""],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/non-discrimination", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/non-discrimination/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def seed(self):
        rows = [
            {},
            {
                "reference": ["ND-2"],
                "personnel": ["Storekeepers"],
                "aspect": ["compensation"],
                "decision": ["Overtime rate set lower for one group"],
                "basis": ["unrelated_characteristic"],
                "basis_detail": ["Place of origin, unrelated to storekeeping"],
                "outcome": ["discrimination_not_yet_remedied"],
            },
            {
                "reference": ["ND-3"],
                "personnel": ["Women trainees"],
                "aspect": ["training_access"],
                "decision": ["Reserved places on safety course"],
                "basis": ["special_measure"],
                "basis_detail": ["Assistance to remedy past exclusion from training"],
                "special_group": ["women"],
            },
            {
                "reference": ["ND-4"],
                "personnel": ["Foreman candidates"],
                "aspect": ["promotion"],
                "decision": ["Promotion round postponed"],
                "basis_detail": ["Supervisory experience required by the role"],
                "outcome": ["not_proceeded"],
            },
            {
                "reference": ["ND-5"],
                "personnel": ["Drivers"],
                "aspect": ["disciplinary"],
                "decision": ["Warning issued to one driver only"],
                "basis": ["unrelated_characteristic"],
                "basis_detail": ["Age, unrelated to the driving offence"],
                "outcome": ["discrimination_remedied"],
                "remedy_date": ["2027-01-20"],
                "remedy_action": ["Warning withdrawn; same rule applied to all"],
            },
        ]
        for row in rows:
            status, _, payload, _ = self.create(**row)
            self.assertEqual(status, 303, payload.decode())

    def totals(self):
        return self.store.non_discrimination_totals(self.cid)

    def test_hand_calc_cancel_restore_correct(self):
        self.seed()
        totals = self.totals()
        self.assertEqual(totals["standing"], 5)
        self.assertEqual(totals["proceeded"], 2)
        self.assertEqual(totals["not_proceeded"], 1)
        self.assertEqual(totals["discrimination_found"], 2)
        self.assertEqual(totals["remedied"], 1)
        self.assertEqual(totals["not_yet_remedied"], 1)
        self.assertEqual(totals["special_measures"], 1)
        self.assertEqual(totals["inherent_requirement"], 2)
        self.assertEqual(totals["unrelated_characteristic"], 2)
        rows = self.store.list_non_discrimination(self.cid)
        by_ref = {r["reference"]: r for r in rows}
        status, _, payload, _ = self.act(by_ref["ND-4"]["id"], "cancel", reason="round re-run")
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual(
            (totals["standing"], totals["not_proceeded"], totals["inherent_requirement"]),
            (4, 0, 1),
        )
        status, _, payload, _ = self.act(by_ref["ND-4"]["id"], "restore", reason="round stands")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals()["standing"], 5)
        status, _, payload, _ = self.act(
            by_ref["ND-2"]["id"],
            "correct",
            outcome="discrimination_remedied",
            remedy_date="2027-02-01",
            remedy_action="Single overtime rate restored and arrears paid",
            reason="remedy done",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual((totals["remedied"], totals["not_yet_remedied"]), (2, 0))
        row = self.store.get_non_discrimination(by_ref["ND-2"]["id"])
        self.assertIn("discrimination_not_yet_remedied", row["history"])
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/non-discrimination")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("GCC 9.4.18", text)
        self.assertIn("ND-2", text)

    def test_refusals_store_nothing(self):
        self.seed()
        cases = [
            {"reference": [" nd-1 "]},
            {"reference": ["ND-9"], "aspect": [""]},
            {"reference": ["ND-9"], "aspect": ["uniforms"]},
            {"reference": ["ND-9"], "basis": [""]},
            {"reference": ["ND-9"], "basis": ["seniority"]},
            {"reference": ["ND-9"], "outcome": [""]},
            {"reference": ["ND-9"], "personnel": [""]},
            {"reference": ["ND-9"], "decision": [""]},
            {"reference": ["ND-9"], "basis_detail": [""]},
            # unrelated characteristic decision that proceeded: refused
            {
                "reference": ["ND-9"],
                "basis": ["unrelated_characteristic"],
                "basis_detail": ["Religion"],
                "outcome": ["proceeded"],
            },
            # discrimination outcome on inherent basis: refused
            {"reference": ["ND-9"], "outcome": ["discrimination_not_yet_remedied"]},
            # discrimination outcome on special measure: deemed not discrimination
            {
                "reference": ["ND-9"],
                "basis": ["special_measure"],
                "special_group": ["women"],
                "outcome": ["discrimination_not_yet_remedied"],
            },
            # special measure without group
            {"reference": ["ND-9"], "basis": ["special_measure"]},
            # other_named without detail
            {
                "reference": ["ND-9"],
                "basis": ["special_measure"],
                "special_group": ["other_named"],
            },
            # special group carried on inherent basis
            {"reference": ["ND-9"], "special_group": ["women"]},
            # remedied without remedy fields
            {
                "reference": ["ND-9"],
                "basis": ["unrelated_characteristic"],
                "outcome": ["discrimination_remedied"],
            },
            # remedy before decision
            {
                "reference": ["ND-9"],
                "basis": ["unrelated_characteristic"],
                "outcome": ["discrimination_remedied"],
                "remedy_date": ["2027-01-01"],
                "remedy_action": ["x"],
            },
            # remedy fields carried on proceeded
            {"reference": ["ND-9"], "remedy_action": ["carried"]},
        ]
        for case in cases:
            status, _, payload, _ = self.create(**case)
            self.assertEqual(status, 400, (case, payload.decode()))
        self.assertEqual(self.totals()["standing"], 5)

    def test_no_token_refused(self):
        status, _, _, _ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/non-discrimination",
            {"reference": ["ND-1"]},
            None,
        )
        self.assertEqual(status, 403)

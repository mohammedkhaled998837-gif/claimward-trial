"""Personnel grievance register (SPD GCC 9.4.19).

Hand figures: GR-1 personnel raised 2027-03-01 feedback
2027-03-05; GR-2 personnel 2027-03-03 informed no, awaiting;
GR-3 workers_organization 2027-03-04 feedback 2027-03-10;
GR-4 personnel 2027-03-06 existing mechanism, awaiting;
GR-5 workers_organization 2027-03-08 feedback same day.
Totals standing 5, awaiting 2, feedback given 3, personnel 3,
workers_organization 2, contract_specific 3, existing 1,
existing_supplemented 1, not informed 1.
Cancel GR-2 -> 4/1/0; restore -> back. Correct GR-4 feedback
2027-03-12 -> awaiting 1, feedback given 4.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Grievances2139Test(unittest.TestCase):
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
            "reference": ["GR-1"],
            "raised_by": ["contractor_personnel"],
            "concern": ["overtime hours not recorded"],
            "raised_date": ["2027-03-01"],
            "feedback_language": ["Arabic"],
            "informed_at_engagement": ["yes"],
            "mechanism_basis": ["contract_specific"],
            "reprisal_protection": ["anonymous box, no names to supervisors"],
            "feedback_date": ["2027-03-05"],
            "outcome": ["hours corrected and paid"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/grievances", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/grievances/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def build(self):
        rows = (
            {},
            {
                "reference": ["GR-2"],
                "concern": ["drinking water point too far"],
                "raised_date": ["2027-03-03"],
                "informed_at_engagement": ["no"],
                "feedback_date": [""],
                "outcome": [""],
            },
            {
                "reference": ["GR-3"],
                "raised_by": ["workers_organization"],
                "concern": ["rest day rota"],
                "raised_date": ["2027-03-04"],
                "feedback_language": ["English"],
                "mechanism_basis": ["existing_supplemented"],
                "feedback_date": ["2027-03-10"],
                "outcome": ["rota republished"],
            },
            {
                "reference": ["GR-4"],
                "concern": ["shade at rest area"],
                "raised_date": ["2027-03-06"],
                "mechanism_basis": ["existing"],
                "feedback_date": [""],
                "outcome": [""],
            },
            {
                "reference": ["GR-5"],
                "raised_by": ["workers_organization"],
                "concern": ["pay slip language"],
                "raised_date": ["2027-03-08"],
                "feedback_date": ["2027-03-08"],
                "outcome": ["slips reissued in Arabic"],
            },
        )
        for over in rows:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())

    def test_totals_cancel_restore_correct(self):
        self.build()
        totals = self.store.grievance_totals(self.cid)
        self.assertEqual(
            totals,
            {
                "standing": 5,
                "awaiting_feedback": 2,
                "feedback_given": 3,
                "contractor_personnel": 3,
                "workers_organization": 2,
                "contract_specific": 3,
                "existing": 1,
                "existing_supplemented": 1,
                "not_informed": 1,
            },
        )
        rows = {r["reference"]: r for r in self.store.list_grievances(self.cid)}
        status, _, payload, _ = self.act(rows["GR-2"]["id"], "cancel", reason="duplicate of GR-1")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.grievance_totals(self.cid)
        self.assertEqual((totals["standing"], totals["awaiting_feedback"], totals["not_informed"]), (4, 1, 0))
        status, _, payload, _ = self.act(rows["GR-2"]["id"], "restore", reason="separate concern after all")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.grievance_totals(self.cid)["standing"], 5)
        status, _, payload, _ = self.act(
            rows["GR-4"]["id"],
            "correct",
            feedback_date="2027-03-12",
            outcome="shade installed",
            reason="feedback given at toolbox talk",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.grievance_totals(self.cid)
        self.assertEqual((totals["awaiting_feedback"], totals["feedback_given"]), (1, 4))
        row = self.store.get_grievance(rows["GR-4"]["id"])
        self.assertIn("awaiting", row["history"])

    def test_page_names_clause_and_awaiting(self):
        self.build()
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/grievances")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("GCC 9.4.19", text)
        self.assertIn("awaiting feedback", text)
        self.assertIn("not informed", text)

    def test_refusals_store_nothing(self):
        self.build()
        bad = (
            {"reference": [" gr-1 "]},  # duplicate identity variant
            {"reference": ["GR-9"], "raised_by": [""]},
            {"reference": ["GR-9"], "feedback_language": [""]},
            {"reference": ["GR-9"], "informed_at_engagement": [""]},
            {"reference": ["GR-9"], "mechanism_basis": ["invented"]},
            {"reference": ["GR-9"], "feedback_date": [""], "outcome": ["done"]},
            {"reference": ["GR-9"], "feedback_date": ["2027-03-09"], "outcome": [""]},
            {"reference": ["GR-9"], "feedback_date": ["2027-02-01"]},
            {"reference": ["GR-9"], "concern": [""]},
            {"reference": ["GR-9"], "reprisal_protection": [""]},
        )
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.grievance_totals(self.cid)["standing"], 5)


if __name__ == "__main__":
    unittest.main()

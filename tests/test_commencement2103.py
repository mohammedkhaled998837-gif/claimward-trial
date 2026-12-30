"""Commencement and approved Program register (SPD GCC 16.1).

Hand figures: CM-1 section A start 2027-01-10 intended
2027-12-20 PRG-1 submitted 2027-01-05 approved APR-1
2027-01-08 commenced 2027-01-10 (on Start Date); CM-2 section B
start 2027-02-01 intended 2027-11-30 PRG-2 submitted
2027-01-25 awaiting approval, not commenced; CM-3 section C
start 2027-03-01 intended 2027-10-31 PRG-3 submitted
2027-02-20 updated-approved APR-3 2027-02-25 commenced
2027-03-11 (10 days after Start Date). Totals standing 3,
commenced 2, not 1, approved 2, awaiting 1, on-start 1,
after-start 1. Cancel CM-3 -> standing 2, commenced 1,
approved 1; restore back. Correct CM-2 to approved APR-2
2027-01-28 and commenced 2027-02-01 -> commenced 3, not 0,
approved 3, awaiting 0, on-start 2.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Commencement2103Test(unittest.TestCase):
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
            "reference": ["CM-1"],
            "section": ["section A"],
            "start_date": ["2027-01-10"],
            "intended_completion_date": ["2027-12-20"],
            "program_reference": ["PRG-1"],
            "program_submitted_date": ["2027-01-05"],
            "program_state": ["approved"],
            "approval_reference": ["APR-1"],
            "approval_date": ["2027-01-08"],
            "commencement": ["commenced"],
            "commenced_date": ["2027-01-10"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/commencement", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/commencement/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def seed(self):
        rows = [
            {},
            {
                "reference": ["CM-2"],
                "section": ["section B"],
                "start_date": ["2027-02-01"],
                "intended_completion_date": ["2027-11-30"],
                "program_reference": ["PRG-2"],
                "program_submitted_date": ["2027-01-25"],
                "program_state": ["submitted"],
                "approval_reference": [""],
                "approval_date": [""],
                "commencement": ["not_commenced"],
                "commenced_date": [""],
            },
            {
                "reference": ["CM-3"],
                "section": ["section C"],
                "start_date": ["2027-03-01"],
                "intended_completion_date": ["2027-10-31"],
                "program_reference": ["PRG-3"],
                "program_submitted_date": ["2027-02-20"],
                "program_state": ["updated_approved"],
                "approval_reference": ["APR-3"],
                "approval_date": ["2027-02-25"],
                "commencement": ["commenced"],
                "commenced_date": ["2027-03-11"],
            },
        ]
        for row in rows:
            status, _, payload, _ = self.create(**row)
            self.assertEqual(status, 303, payload.decode())

    def test_hand_figures(self):
        self.seed()
        totals = self.store.commencement_totals(self.cid)
        self.assertEqual(totals["standing"], 3)
        self.assertEqual(totals["commenced"], 2)
        self.assertEqual(totals["not_commenced"], 1)
        self.assertEqual(totals["program_approved"], 2)
        self.assertEqual(totals["awaiting_approval"], 1)
        self.assertEqual(totals["on_start_date"], 1)
        self.assertEqual(totals["after_start_date"], 1)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/commencement")
        self.assertEqual(status, 200)
        body = payload.decode()
        self.assertIn("GCC 16.1", body)
        self.assertIn("on the Start Date", body)
        self.assertIn("10 days after the Start Date", body)
        self.assertIn("awaiting", body)

    def test_cancel_restore_and_correct(self):
        self.seed()
        rows = self.store.list_commencement(self.cid)
        cm3 = next(r for r in rows if r["reference"] == "CM-3")
        status, _, payload, _ = self.act(cm3["id"], "cancel", reason="section merged")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.commencement_totals(self.cid)
        self.assertEqual(
            (totals["standing"], totals["commenced"], totals["program_approved"]),
            (2, 1, 1),
        )
        status, _, payload, _ = self.act(cm3["id"], "restore", reason="section stands")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.commencement_totals(self.cid)
        self.assertEqual(
            (totals["standing"], totals["commenced"], totals["program_approved"]),
            (3, 2, 2),
        )
        cm2 = next(r for r in rows if r["reference"] == "CM-2")
        status, _, payload, _ = self.act(
            cm2["id"],
            "correct",
            program_state="approved",
            approval_reference="APR-2",
            approval_date="2027-01-28",
            commencement="commenced",
            commenced_date="2027-02-01",
            reason="PM approved and works commenced",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.commencement_totals(self.cid)
        self.assertEqual(totals["commenced"], 3)
        self.assertEqual(totals["not_commenced"], 0)
        self.assertEqual(totals["program_approved"], 3)
        self.assertEqual(totals["awaiting_approval"], 0)
        self.assertEqual(totals["on_start_date"], 2)
        history = self.store.get_commencement(cm2["id"])["history"]
        self.assertIn("submitted", history)
        self.assertIn("not_commenced", history)

    def test_refusals_store_nothing(self):
        self.seed()
        bad = [
            {"reference": ["CM-1\u2060"]},
            {"reference": ["CM-4"], "section": [""]},
            {"reference": ["CM-4"], "program_reference": [""]},
            {"reference": ["CM-4"], "program_state": [""]},
            {"reference": ["CM-4"], "program_state": ["pending"]},
            {"reference": ["CM-4"], "commencement": [""]},
            {"reference": ["CM-4"], "approval_reference": [""]},
            {"reference": ["CM-4"], "approval_date": [""]},
            {"reference": ["CM-4"], "approval_date": ["2027-01-04"]},
            {
                "reference": ["CM-4"],
                "program_state": ["submitted"],
            },
            {"reference": ["CM-4"], "commenced_date": [""]},
            {
                "reference": ["CM-4"],
                "commencement": ["not_commenced"],
            },
            {"reference": ["CM-4"], "commenced_date": ["2027-01-09"]},
            {"reference": ["CM-4"], "intended_completion_date": ["2027-01-10"]},
            {"reference": ["CM-4"], "start_date": ["10/13/2027"]},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.commencement_totals(self.cid)["standing"], 3)


if __name__ == "__main__":
    unittest.main()

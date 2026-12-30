"""Mobilization approval & C-ESMP review register (SPD GCC 16.2).

Hand figures: MOB-1614 mobilization submitted 2027-01-03, PM
approved 2027-01-10, mobilized 2027-01-12. MOB-1614B
additional_msip submitted 2027-02-01, no decision: awaiting PM
approval, 14 days waiting at as-of 2027-02-15. MOB-1614C
cesmp_update submitted 2027-07-01, approved 2027-07-08; next
review due six calendar months after that approval = 2028-01-08,
12 days overdue at as-of 2028-01-20, unjudged without as-of.
MOB-1614D mobilization submitted 2027-03-01, rejected
2027-03-05: recording a mobilization date refused named.
Totals standing 4, awaiting approval 1, approved 2, rejected 1,
mobilized 1, review overdue 1 at that as-of (0 without).
"""

import unittest
from datetime import date

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Mobilization1614Test(unittest.TestCase):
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

    def record(self, **over):
        form = {
            "reference": ["MOB-1614"],
            "kind": ["mobilization"],
            "submitted_date": ["2027-01-03"],
            "description": ["MSIPs and Code of Conduct measures"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/mobilization", form)

    def rows(self):
        return {r["reference"]: r for r in self.store.list_mobilization_submissions(self.cid)}

    def test_register_approval_mobilize_and_review_due(self):
        self.assertEqual(self.record()[0], 303)
        # duplicate identity variant refused, nothing stored
        status, _, payload, _ = self.record(reference=[" mob\u2060-1614 "])
        self.assertEqual(status, 400)
        self.assertIn("MOB-1614", payload.decode())
        self.assertEqual(len(self.rows()), 1)
        # blank kind refused: explicit choice, no default
        status, _, _, _ = self.record(reference=["MOB-X"], kind=[""])
        self.assertEqual(status, 400)
        self.assertEqual(len(self.rows()), 1)

        self.assertEqual(
            self.record(
                reference=["MOB-1614B"],
                kind=["additional_msip"],
                submitted_date=["2027-02-01"],
                description=["Dust control MSIP for earthworks"],
            )[0],
            303,
        )
        self.assertEqual(
            self.record(
                reference=["MOB-1614C"],
                kind=["cesmp_update"],
                submitted_date=["2027-07-01"],
                description=["Six-month C-ESMP review update"],
            )[0],
            303,
        )
        self.assertEqual(
            self.record(
                reference=["MOB-1614D"],
                submitted_date=["2027-03-01"],
                description=["Mobilization measures, second area"],
            )[0],
            303,
        )
        rows = self.rows()

        # mobilization before any approval refused named, nothing stored
        status, _, payload, _ = self.post(
            f"/mobilization/{rows['MOB-1614']['id']}/mobilized",
            {"mobilized_date": ["2027-01-05"]},
        )
        self.assertEqual(status, 400)
        self.assertIn("approval", payload.decode())
        self.assertIsNone(self.rows()["MOB-1614"]["mobilized_date"])

        # blank decision refused; decision before submission refused
        status, _, _, _ = self.post(
            f"/mobilization/{rows['MOB-1614']['id']}/decision",
            {"decision": [""], "decision_date": ["2027-01-10"]},
        )
        self.assertEqual(status, 400)
        status, _, payload, _ = self.post(
            f"/mobilization/{rows['MOB-1614']['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-02"]},
        )
        self.assertEqual(status, 400)
        self.assertIn("2027-01-03", payload.decode())

        # approve MOB-1614, then mobilization before approval date refused
        self.assertEqual(
            self.post(
                f"/mobilization/{rows['MOB-1614']['id']}/decision",
                {"decision": ["approved"], "decision_date": ["2027-01-10"]},
            )[0],
            303,
        )
        status, _, payload, _ = self.post(
            f"/mobilization/{rows['MOB-1614']['id']}/mobilized",
            {"mobilized_date": ["2027-01-09"]},
        )
        self.assertEqual(status, 400)
        self.assertIn("2027-01-10", payload.decode())
        self.assertIsNone(self.rows()["MOB-1614"]["mobilized_date"])
        # mobilized after approval records; second one refused
        self.assertEqual(
            self.post(
                f"/mobilization/{rows['MOB-1614']['id']}/mobilized",
                {"mobilized_date": ["2027-01-12"]},
            )[0],
            303,
        )
        status, _, _, _ = self.post(
            f"/mobilization/{rows['MOB-1614']['id']}/mobilized",
            {"mobilized_date": ["2027-01-13"]},
        )
        self.assertEqual(status, 400)
        # approval cannot be withdrawn while mobilization stands
        status, _, payload, _ = self.post(
            f"/mobilization/{rows['MOB-1614']['id']}/withdraw-decision",
            {"reason": ["approval letter was for another area"]},
        )
        self.assertEqual(status, 400)
        self.assertIn("mobilization", payload.decode())
        self.assertEqual(self.rows()["MOB-1614"]["decision"], "approved")

        # second decision over a recorded one refused
        status, _, _, _ = self.post(
            f"/mobilization/{rows['MOB-1614']['id']}/decision",
            {"decision": ["rejected"], "decision_date": ["2027-01-15"]},
        )
        self.assertEqual(status, 400)

        # approve the C-ESMP update; reject MOB-1614D
        self.assertEqual(
            self.post(
                f"/mobilization/{rows['MOB-1614C']['id']}/decision",
                {"decision": ["approved"], "decision_date": ["2027-07-08"]},
            )[0],
            303,
        )
        self.assertEqual(
            self.post(
                f"/mobilization/{rows['MOB-1614D']['id']}/decision",
                {"decision": ["rejected"], "decision_date": ["2027-03-05"]},
            )[0],
            303,
        )
        # rejected mobilization cannot mobilize; msip cannot mobilize
        status, _, payload, _ = self.post(
            f"/mobilization/{rows['MOB-1614D']['id']}/mobilized",
            {"mobilized_date": ["2027-03-06"]},
        )
        self.assertEqual(status, 400)
        self.assertIn("rejected", payload.decode())
        status, _, _, _ = self.post(
            f"/mobilization/{rows['MOB-1614B']['id']}/mobilized",
            {"mobilized_date": ["2027-02-10"]},
        )
        self.assertEqual(status, 400)

        counts = self.store.mobilization_counts(self.cid, date(2028, 1, 20))
        self.assertEqual(
            counts,
            {
                "standing": 4,
                "awaiting_approval": 1,
                "approved": 2,
                "rejected": 1,
                "mobilized": 1,
                "review_overdue": 1,
            },
        )
        self.assertEqual(self.store.mobilization_counts(self.cid, None)["review_overdue"], 0)
        self.assertEqual(self.store.cesmp_review_due(self.cid), date(2028, 1, 8))

        status, _, payload, _ = self.get(f"/contracts/{self.cid}/mobilization?as_of=2028-01-20")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("2028-01-08", text)
        self.assertIn("12 day(s) overdue", text)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/mobilization?as_of=2027-02-15")
        self.assertIn("14 day(s)", payload.decode())

    def test_withdraw_correct_cancel_restore(self):
        self.assertEqual(self.record()[0], 303)
        row = self.rows()["MOB-1614"]
        self.assertEqual(
            self.post(
                f"/mobilization/{row['id']}/decision",
                {"decision": ["approved"], "decision_date": ["2027-01-10"]},
            )[0],
            303,
        )
        self.assertEqual(
            self.post(f"/mobilization/{row['id']}/mobilized", {"mobilized_date": ["2027-01-12"]})[0],
            303,
        )
        # withdraw mobilization, then the approval can be withdrawn
        self.assertEqual(
            self.post(
                f"/mobilization/{row['id']}/withdraw-mobilized",
                {"reason": ["mobilization date was the letter date"]},
            )[0],
            303,
        )
        self.assertIsNone(self.rows()["MOB-1614"]["mobilized_date"])
        self.assertEqual(
            self.post(
                f"/mobilization/{row['id']}/withdraw-decision",
                {"reason": ["approval letter was for another area"]},
            )[0],
            303,
        )
        self.assertIsNone(self.rows()["MOB-1614"]["decision"])
        self.assertIn("withdrawn", self.rows()["MOB-1614"]["history"])
        # correct description with reason; blank reason refused
        status, _, _, _ = self.post(
            f"/mobilization/{row['id']}/correct",
            {"description": ["Corrected measures"], "reason": [""]},
        )
        self.assertEqual(status, 400)
        self.assertEqual(
            self.post(
                f"/mobilization/{row['id']}/correct",
                {"description": ["Corrected measures"], "reason": ["typo in the measures title"]},
            )[0],
            303,
        )
        self.assertEqual(self.rows()["MOB-1614"]["description"], "Corrected measures")
        # cancel / restore with written reason
        self.assertEqual(
            self.post(f"/mobilization/{row['id']}/cancel", {"reason": ["duplicate submission"]})[0],
            303,
        )
        self.assertEqual(self.store.mobilization_counts(self.cid, None)["standing"], 0)
        status, _, _, _ = self.post(
            f"/mobilization/{row['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-10"]},
        )
        self.assertEqual(status, 400)
        self.assertEqual(
            self.post(f"/mobilization/{row['id']}/restore", {"reason": ["it was the standing one"]})[0],
            303,
        )
        self.assertEqual(self.store.mobilization_counts(self.cid, None)["standing"], 1)

    def test_archived_contract_refuses(self):
        self.assertEqual(self.record()[0], 303)
        row = self.rows()["MOB-1614"]
        self.store.set_archived(self.cid, True, "contract closed")
        status, _, payload, _ = self.record(reference=["MOB-1614Z"])
        self.assertEqual(status, 400)
        self.assertIn("archived", payload.decode())
        status, _, payload, _ = self.post(
            f"/mobilization/{row['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-10"]},
        )
        self.assertEqual(status, 400)
        self.assertIn("archived", payload.decode())
        self.assertEqual(len(self.rows()), 1)
        self.assertIsNone(self.rows()["MOB-1614"]["decision"])

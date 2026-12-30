"""Progress meeting action items: owner, due, overdue, BOQ link, export.

Hand figures: meeting PM-1 held 2027-01-04, BOQ items A and B.
MA-1 owner Sara Haddad, BOQ A, due 2027-01-08, open.
MA-2 owner Omar Nasser, BOQ B, due 2027-01-06, done 2027-01-05.
MA-3 owner Sara Haddad, no BOQ link, due 2027-01-15, open.
At as-of 2027-01-12: open 2, done 1, overdue 1 (MA-1 by 4 days).
Per owner: Sara open 2 / done 0 / overdue 1; Omar open 0 / done 1 /
overdue 0. Correcting MA-1 due 2027-01-08 -> 2027-01-20 with a reason
makes overdue 0 at 2027-01-12 and history keeps old -> new.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class MeetingActions3034Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        self.store.add_items(
            self.cid,
            [
                {"code": "A", "description": "Concrete", "unit": "m3", "qty": 100, "rate": 1000},
                {"code": "B", "description": "Plaster", "unit": "m2", "qty": 200, "rate": 500},
            ],
        )
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/meetings",
            {
                "reference": ["PM-1"],
                "required_by": ["project_manager"],
                "meeting_date": ["2027-01-04"],
                "business": ["Progress and remaining work"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.mid = self.store.list_meetings(self.cid)[0]["id"]

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    def action(self, **over):
        form = {
            "reference": ["MA-1"],
            "action": ["Pour columns grid A"],
            "responsible": ["contractor"],
            "owner_name": ["Sara Haddad"],
            "boq_item_code": ["A"],
            "decided_date": ["2027-01-04"],
            "due_date": ["2027-01-08"],
        }
        form.update(over)
        return self.post(f"/meetings/{self.mid}/actions", form)

    def seed(self):
        self.assertEqual(self.action()[0], 303)
        self.assertEqual(
            self.action(
                reference=["MA-2"],
                action=["=SUM(A1) plaster sample"],
                owner_name=["Omar Nasser"],
                boq_item_code=["B"],
                due_date=["2027-01-06"],
            )[0],
            303,
        )
        self.assertEqual(
            self.action(
                reference=["MA-3"],
                action=["Submit updated programme"],
                boq_item_code=[""],
                due_date=["2027-01-15"],
            )[0],
            303,
        )
        actions = {a["reference"]: a for a in self.store.list_meeting_actions(self.mid)}
        status, _, payload, _ = self.post(
            f"/meeting-actions/{actions['MA-2']['id']}/done", {"done_date": ["2027-01-05"]}
        )
        self.assertEqual(status, 303, payload.decode())
        return actions

    def test_owner_boq_overdue_and_per_owner_counts(self):
        actions = self.seed()
        self.assertEqual(actions["MA-1"]["owner_name"], "Sara Haddad")
        self.assertEqual(actions["MA-1"]["boq_item_code"], "A")
        self.assertIn(actions["MA-3"]["boq_item_code"], ("", None))
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/meetings?as_of=2027-01-12")
        self.assertEqual(status, 200, payload.decode())
        body = payload.decode()
        self.assertIn("open 2", body)
        self.assertIn("done 1", body)
        self.assertIn("overdue 1", body)
        self.assertIn("overdue by 4 day(s)", body)
        self.assertIn("Sara Haddad", body)
        self.assertIn("Omar Nasser", body)
        # per-owner summary lines
        self.assertIn("Sara Haddad: open 2", body)
        self.assertIn("Omar Nasser: open 0", body)
        # no as-of: overdue not counted, no hidden clock
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/meetings")
        self.assertIn("overdue not counted", payload.decode())

    def test_refusals_store_nothing(self):
        self.seed()
        before = len(self.store.list_meeting_actions(self.mid))
        # blank owner refused by name
        status, _, payload, _ = self.action(reference=["MA-4"], owner_name=[""])
        self.assertEqual(status, 400)
        self.assertIn("owner", payload.decode().lower())
        # unknown BOQ code refused by name
        status, _, payload, _ = self.action(reference=["MA-5"], boq_item_code=["ZZ"])
        self.assertEqual(status, 400)
        self.assertIn("ZZ", payload.decode())
        # duplicate reference refused
        status, _, payload, _ = self.action(reference=["ma-1"])
        self.assertEqual(status, 400)
        self.assertEqual(len(self.store.list_meeting_actions(self.mid)), before)

    def test_correct_owner_due_boq_with_reason(self):
        actions = self.seed()
        ma1 = actions["MA-1"]["id"]
        status, _, payload, _ = self.post(
            f"/meeting-actions/{ma1}/correct",
            {
                "owner_name": ["Sara Haddad"],
                "boq_item_code": ["A"],
                "due_date": ["2027-01-20"],
                "reason": ["Pour moved after RFI answer"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_meeting_action(ma1)
        self.assertEqual(row["due_date"], "2027-01-20")
        self.assertIn("2027-01-08", row["history"])
        self.assertIn("2027-01-20", row["history"])
        self.assertIn("Pour moved after RFI answer", row["history"])
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/meetings?as_of=2027-01-12")
        self.assertIn("overdue 0", payload.decode())
        # correction to an unknown BOQ code refused, row unchanged
        status, _, payload, _ = self.post(
            f"/meeting-actions/{ma1}/correct",
            {
                "owner_name": ["Sara Haddad"],
                "boq_item_code": ["ZZ"],
                "due_date": ["2027-01-20"],
                "reason": ["typo"],
            },
        )
        self.assertEqual(status, 400)
        self.assertEqual(self.store.get_meeting_action(ma1)["boq_item_code"], "A")

    def test_csv_export_requires_as_of_and_escapes_formula(self):
        self.seed()
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/meetings.csv")
        self.assertEqual(status, 400)
        self.assertIn("as_of", payload.decode())
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/meetings.csv?as_of=2027-01-12")
        self.assertEqual(status, 200, payload.decode())
        lines = payload.decode().strip().splitlines()
        self.assertEqual(len(lines), 4)  # header + 3 actions
        text = payload.decode()
        self.assertIn("MA-1", text)
        self.assertIn("Sara Haddad", text)
        self.assertIn("2027-01-12", text)
        self.assertNotIn(",=SUM", text)  # formula cell neutralised
        # compact as_of judges the same day, never by string comparison:
        # MA-1 due 01-08 overdue 4 at 01-12, MA-3 due 01-15 still open
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/meetings.csv?as_of=20270112")
        self.assertEqual(status, 200, payload.decode())
        rows = payload.decode().strip().splitlines()[1:]
        ma1 = next(r for r in rows if ",MA-1," in r)
        ma3 = next(r for r in rows if ",MA-3," in r)
        self.assertIn("overdue,4,2027-01-12", ma1)
        self.assertIn(",open,,2027-01-12", ma3)


if __name__ == "__main__":
    unittest.main()

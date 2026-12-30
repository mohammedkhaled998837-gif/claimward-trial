"""Management meeting register (SPD GCC 34).

Hand figures: MM-1456 required by contractor, held 2027-02-10,
record copy provided 2027-02-12. Actions: A1 contractor due
2027-02-20 open; A2 project manager due 2027-02-15 done 2027-02-14;
A3 employer due 2027-03-01 open. At as-of 2027-02-25: open 2,
done 1, overdue 1 (A1 by 5 days). MM-1456B held 2027-02-18 with no
record copy yet: at 2027-02-25 awaiting 7 days.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Meetings1456Test(unittest.TestCase):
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
            "reference": ["MM-1456"],
            "required_by": ["contractor"],
            "meeting_date": ["2027-02-10"],
            "business": ["Remaining foundations plan and EW-9"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/meetings", form)

    def action(self, mid, **over):
        form = {
            "reference": ["A1"],
            "action": ["Submit revised pour sequence"],
            "responsible": ["contractor"],
            "owner_name": ["Site Engineer"],
            "decided_date": ["2027-02-10"],
            "due_date": ["2027-02-20"],
        }
        form.update(over)
        return self.post(f"/meetings/{mid}/actions", form)

    def test_register_record_actions_and_overdue(self):
        status, _, payload, _ = self.record()
        self.assertEqual(status, 303, payload.decode())
        mid = self.store.list_meetings(self.cid)[0]["id"]
        # duplicate identity variant refused, nothing stored
        status, _, payload, _ = self.record(reference=[" mm\u2060-1456 "])
        self.assertEqual(status, 400)
        self.assertIn("MM-1456", payload.decode())
        self.assertEqual(len(self.store.list_meetings(self.cid)), 1)
        # blank required_by refused: no default who required it
        status, _, payload, _ = self.record(reference=["MM-X"], required_by=[""])
        self.assertEqual(status, 400)
        self.assertEqual(len(self.store.list_meetings(self.cid)), 1)
        # record copy before the meeting refused named
        status, _, payload, _ = self.post(f"/meetings/{mid}/record", {"record_provided_date": ["2027-02-09"]})
        self.assertEqual(status, 400)
        self.assertIn("2027-02-10", payload.decode())
        status, _, payload, _ = self.post(f"/meetings/{mid}/record", {"record_provided_date": ["2027-02-12"]})
        self.assertEqual(status, 303, payload.decode())
        # actions A1/A2/A3
        self.assertEqual(self.action(mid)[0], 303)
        self.assertEqual(
            self.action(
                mid,
                reference=["A2"],
                action=["Confirm crane window"],
                responsible=["project_manager"],
                decided_date=["2027-02-11"],
                due_date=["2027-02-15"],
            )[0],
            303,
        )
        self.assertEqual(
            self.action(
                mid,
                reference=["A3"],
                action=["Release laydown area"],
                responsible=["employer"],
                due_date=["2027-03-01"],
            )[0],
            303,
        )
        # duplicate action variant refused
        status, _, payload, _ = self.action(mid, reference=[" a\u20601 "])
        self.assertEqual(status, 400)
        self.assertEqual(len(self.store.list_meeting_actions(mid)), 3)
        # decided before meeting refused
        status, _, _, _ = self.action(mid, reference=["A9"], decided_date=["2027-02-09"])
        self.assertEqual(status, 400)
        self.assertEqual(len(self.store.list_meeting_actions(mid)), 3)
        a2 = [a for a in self.store.list_meeting_actions(mid) if a["reference"] == "A2"][0]
        status, _, payload, _ = self.post(f"/meeting-actions/{a2['id']}/done", {"done_date": ["2027-02-14"]})
        self.assertEqual(status, 303, payload.decode())
        # second meeting without record copy
        self.assertEqual(
            self.record(
                reference=["MM-1456B"],
                required_by=["project_manager"],
                meeting_date=["2027-02-18"],
                business=["Early warning EW-9 follow-up"],
            )[0],
            303,
        )
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/meetings?as_of=2027-02-25")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("open 2", text)
        self.assertIn("done 1", text)
        self.assertIn("overdue 1", text)
        self.assertIn("overdue by 5 day", text)
        self.assertIn("awaiting record copy 7 days", text)
        self.assertIn("2027-02-12", text)

    def test_undo_paths_and_archive_guard(self):
        self.assertEqual(self.record()[0], 303)
        mid = self.store.list_meetings(self.cid)[0]["id"]
        self.assertEqual(self.action(mid)[0], 303)
        aid = self.store.list_meeting_actions(mid)[0]["id"]
        # done then withdraw done with reason, history kept
        self.assertEqual(
            self.post(f"/meeting-actions/{aid}/done", {"done_date": ["2027-02-19"]})[0],
            303,
        )
        status, _, _, _ = self.post(f"/meeting-actions/{aid}/withdraw-done", {"reason": [""]})
        self.assertEqual(status, 400)
        self.assertEqual(
            self.post(
                f"/meeting-actions/{aid}/withdraw-done",
                {"reason": ["Sequence not actually submitted"]},
            )[0],
            303,
        )
        row = self.store.list_meeting_actions(mid)[0]
        self.assertIsNone(row["done_date"])
        self.assertIn("withdrawn", row["history"])
        # cancel action, then meeting; restore both
        self.assertEqual(
            self.post(f"/meeting-actions/{aid}/cancel", {"reason": ["Superseded"]})[0],
            303,
        )
        self.assertEqual(self.post(f"/meetings/{mid}/cancel", {"reason": ["Held twice"]})[0], 303)
        self.assertEqual(
            self.post(f"/meetings/{mid}/restore", {"reason": ["It was the record"]})[0],
            303,
        )
        self.assertEqual(
            self.post(f"/meeting-actions/{aid}/restore", {"reason": ["Still owed"]})[0],
            303,
        )
        # archived contract refuses create and status change
        self.store.set_archived(self.cid, True, "done1456")
        status, _, payload, _ = self.record(reference=["MM-ARCH"])
        self.assertEqual(status, 400)
        status, _, payload, _ = self.post(f"/meetings/{mid}/cancel", {"reason": ["x"]})
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()

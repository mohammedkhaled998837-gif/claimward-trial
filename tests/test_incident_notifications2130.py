"""Incident & allegation notification register (SPD GCC 30.5).

Hand figures: IN-1 accident fatality-or-serious-injury Site
occurred/aware/notified 2027-03-02 (delay 0), full details due
2027-03-09 not supplied. IN-2 incident private property at a
subcontractor's premises occurred 2027-03-05 aware 2027-03-07
notified 2027-03-09 (delay 2), full details supplied 2027-03-12.
IN-3 allegation SEA/SH Site occurred 2027-03-10 aware 2027-03-11
not notified. IN-4 incident environment at a supplier's premises
occurred/aware 2027-03-15 notified 2027-03-16 (delay 1), no
full-details dates. Totals standing 4, notified 3, not yet
notified 1, full details supplied 1, awaiting 3, SEA/SH 1.
As-of 2027-03-20: IN-1 full details overdue. Cancel IN-3:
standing 3, not yet notified 0, SEA/SH 0; restore back. Correct
IN-3 notified 2027-03-12: notified 4, delay 1.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class IncidentNotifications2130Test(unittest.TestCase):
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
            "reference": ["IN-1"],
            "kind": ["accident"],
            "category": ["fatality_serious_injury"],
            "other_category": [""],
            "place": ["site"],
            "premises_party": [""],
            "description": ["worker fell from scaffold level 2"],
            "occurred_date": ["2027-03-02"],
            "aware_date": ["2027-03-02"],
            "notified_date": ["2027-03-02"],
            "full_details_due": ["2027-03-09"],
            "full_details_date": [""],
            "sea_type": [""],
            "sea_gender": [""],
            "sea_age": [""],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/incident-notifications", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/incident-notifications/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def seed(self):
        rows = [
            {},
            {
                "reference": ["IN-2"],
                "kind": ["incident"],
                "category": ["private_property"],
                "place": ["subcontractor_premises"],
                "premises_party": ["Delta Steel yard"],
                "description": ["crane load damaged neighbour fence"],
                "occurred_date": ["2027-03-05"],
                "aware_date": ["2027-03-07"],
                "notified_date": ["2027-03-09"],
                "full_details_due": ["2027-03-14"],
                "full_details_date": ["2027-03-12"],
            },
            {
                "reference": ["IN-3"],
                "kind": ["allegation"],
                "category": ["sea_sh"],
                "description": ["allegation reported to site office"],
                "occurred_date": ["2027-03-10"],
                "aware_date": ["2027-03-11"],
                "notified_date": [""],
                "full_details_due": [""],
                "sea_type": ["sexual_harassment"],
                "sea_gender": ["female"],
                "sea_age": ["24"],
            },
            {
                "reference": ["IN-4"],
                "kind": ["incident"],
                "category": ["environment"],
                "place": ["supplier_premises"],
                "premises_party": ["Nile Aggregates plant"],
                "description": ["fuel spill at loading bay"],
                "occurred_date": ["2027-03-15"],
                "aware_date": ["2027-03-15"],
                "notified_date": ["2027-03-16"],
                "full_details_due": [""],
            },
        ]
        for row in rows:
            status, _, payload, _ = self.create(**row)
            self.assertEqual(status, 303, payload.decode())

    def test_hand_figures_and_totals(self):
        self.seed()
        totals = self.store.incident_notification_totals(self.cid)
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(totals["notified"], 3)
        self.assertEqual(totals["not_notified"], 1)
        self.assertEqual(totals["full_details_supplied"], 1)
        self.assertEqual(totals["full_details_awaiting"], 3)
        self.assertEqual(totals["sea_sh"], 1)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/incident-notifications")
        self.assertEqual(status, 200)
        text = payload.decode()
        for needle in ("GCC 30.5", "IN-1", "IN-3", "not yet notified", "delay 2"):
            self.assertIn(needle, text)
        self.assertNotIn("overdue", text.lower().replace("not overdue", ""))
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/incident-notifications?as_of=2027-03-20")
        self.assertEqual(status, 200)
        self.assertIn("overdue", payload.decode().lower())

    def test_cancel_restore_correct(self):
        self.seed()
        rows = {r["reference"]: r for r in self.store.list_incident_notifications(self.cid)}
        status, _, payload, _ = self.act(rows["IN-3"]["id"], "cancel", reason="duplicate report")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.incident_notification_totals(self.cid)
        self.assertEqual((totals["standing"], totals["not_notified"], totals["sea_sh"]), (3, 0, 0))
        status, _, payload, _ = self.act(rows["IN-3"]["id"], "restore", reason="not a duplicate")
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.act(
            rows["IN-3"]["id"],
            "correct",
            notified_date="2027-03-12",
            full_details_due="",
            full_details_date="",
            reason="PM informed by letter",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.incident_notification_totals(self.cid)
        self.assertEqual((totals["standing"], totals["notified"], totals["not_notified"]), (4, 4, 0))
        row = self.store.get_incident_notification(rows["IN-3"]["id"])
        self.assertIn("not notified", row["history"])

    def test_refusals_store_nothing(self):
        self.seed()
        bad = [
            {"reference": ["IN-9"], "kind": [""]},
            {"reference": ["IN-9"], "category": [""]},
            {"reference": ["IN-9"], "category": ["other"], "other_category": [""]},
            {"reference": ["IN-9"], "place": ["subcontractor_premises"], "premises_party": [""]},
            {"reference": ["IN-9"], "premises_party": ["some yard"]},
            {"reference": ["IN-9"], "aware_date": ["2027-03-01"]},
            {"reference": ["IN-9"], "notified_date": ["2027-03-01"]},
            {"reference": ["IN-9"], "full_details_date": ["2027-03-01"]},
            {"reference": ["IN-9"], "sea_type": ["sexual_abuse"], "sea_gender": ["x"], "sea_age": ["30"]},
            {
                "reference": ["IN-9"],
                "category": ["sea_sh"],
                "sea_type": [""],
                "sea_gender": ["female"],
                "sea_age": ["24"],
            },
            {
                "reference": ["IN-9"],
                "category": ["sea_sh"],
                "sea_type": ["sexual_abuse"],
                "sea_gender": [""],
                "sea_age": [""],
            },
            {"reference": [" in-1 "]},
            {"reference": ["IN-9"], "description": [""]},
            # DD/MM/YYYY is an accepted program format, so the
            # refusal sample uses a format that is not accepted.
            {"reference": ["IN-9"], "occurred_date": ["2027/03/02"]},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.incident_notification_totals(self.cid)["standing"], 4)

    def test_archive_guard(self):
        self.seed()
        rows = self.store.list_incident_notifications(self.cid)
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/archive", {"archived": ["1"], "reason": ["done"]})
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.create(reference=["IN-8"])
        self.assertEqual(status, 400, payload.decode())
        status, _, payload, _ = self.act(rows[0]["id"], "cancel", reason="x")
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.incident_notification_totals(self.cid)["standing"], 4)


if __name__ == "__main__":
    unittest.main()

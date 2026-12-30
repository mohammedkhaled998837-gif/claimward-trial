"""Stakeholder engagement register (SPD GCC 26.1).

Hand figures: SE-1732 information requested 2027-02-01 due
2027-02-10, fulfilled 2027-02-08 (on time). SE-1732B
information requested 2027-02-03 due 2027-02-12, fulfilled
2027-02-15 (3 days late). SE-1732C participation requested
2027-03-01 due 2027-03-20, unfulfilled: due in 5 days at
as-of 2027-03-15. SE-1732D participation requested
2027-03-02 due 2027-03-09, unfulfilled: overdue 6 days at
as-of 2027-03-15. Totals standing 4, information_requests 2,
participations 2, fulfilled 2, fulfilled_late 1, awaiting 2,
overdue 1 at as-of; without as-of overdue 0.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Stakeholders1732Test(unittest.TestCase):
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
            "reference": ["SE-1732"],
            "kind": ["information_request"],
            "requester": ["project_manager"],
            "stakeholder": ["affected"],
            "party": ["Village council"],
            "requested_date": ["2027-02-01"],
            "due_date": ["2027-02-10"],
            "description": ["Traffic management summary for the engagement"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/stakeholders", form)

    def act(self, entry_id, action, **form):
        return self.post(f"/stakeholders/{entry_id}/{action}", {k: [v] for k, v in form.items()})

    def build(self):
        for over in (
            {},
            {
                "reference": ["SE-1732B"],
                "requester": ["employer"],
                "stakeholder": ["interested"],
                "party": ["Traders association"],
                "requested_date": ["2027-02-03"],
                "due_date": ["2027-02-12"],
                "description": ["Dust control measures note"],
            },
            {
                "reference": ["SE-1732C"],
                "kind": ["participation"],
                "party": ["Village council"],
                "requested_date": ["2027-03-01"],
                "due_date": ["2027-03-20"],
                "description": ["Attend the community engagement meeting"],
            },
            {
                "reference": ["SE-1732D"],
                "kind": ["participation"],
                "requester": ["employer"],
                "stakeholder": ["interested"],
                "party": ["Traders association"],
                "requested_date": ["2027-03-02"],
                "due_date": ["2027-03-09"],
                "description": ["Attend the market access briefing"],
            },
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())
        by_ref = {r["reference"]: r for r in self.store.list_stakeholder_requests(self.cid)}
        first, second, third, fourth = (
            by_ref["SE-1732"],
            by_ref["SE-1732B"],
            by_ref["SE-1732C"],
            by_ref["SE-1732D"],
        )
        for entry_id, fulfilled in (
            (first["id"], "2027-02-08"),
            (second["id"], "2027-02-15"),
        ):
            status, _, payload, _ = self.act(entry_id, "fulfil", fulfilled_date=fulfilled)
            self.assertEqual(status, 303, payload.decode())
        return first, second, third, fourth

    def test_totals_and_as_of_standing(self):
        self.build()
        totals = self.store.stakeholder_totals(self.cid, "2027-03-15")
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(totals["information_requests"], 2)
        self.assertEqual(totals["participations"], 2)
        self.assertEqual(totals["fulfilled"], 2)
        self.assertEqual(totals["fulfilled_late"], 1)
        self.assertEqual(totals["awaiting"], 2)
        self.assertEqual(totals["overdue"], 1)
        self.assertEqual(self.store.stakeholder_totals(self.cid)["overdue"], 0)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/stakeholders?as_of=2027-03-15")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("3 days late", text)
        self.assertIn("due in 5 days", text)
        self.assertIn("overdue 6 days", text)
        self.assertIn("GCC 26.1", text)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/stakeholders")
        self.assertEqual(status, 200)
        self.assertIn("as_of", payload.decode())
        self.assertNotIn("overdue 6 days", payload.decode())

    def test_duplicate_variant_blank_and_bad_dates_refused(self):
        self.build()
        status, _, payload, _ = self.create(reference=[" se\u2060-1732 "])
        self.assertEqual(status, 400)
        self.assertIn("SE-1732", payload.decode())
        for over, needle in (
            ({"reference": ["SE-9"], "kind": [""]}, "kind"),
            ({"reference": ["SE-9"], "requester": [""]}, "requester"),
            ({"reference": ["SE-9"], "stakeholder": [""]}, "stakeholder"),
            (
                {
                    "reference": ["SE-9"],
                    "requested_date": ["2027-03-10"],
                    "due_date": ["2027-03-01"],
                },
                "due_date",
            ),
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(needle, payload.decode())
        self.assertEqual(len(self.store.list_stakeholder_requests(self.cid)), 4)

    def test_fulfil_order_second_and_withdraw(self):
        first, _, third, _ = self.build()
        status, _, payload, _ = self.act(third["id"], "fulfil", fulfilled_date="2027-02-20")
        self.assertEqual(status, 400)
        self.assertIn("requested", payload.decode())
        status, _, payload, _ = self.act(first["id"], "fulfil", fulfilled_date="2027-02-09")
        self.assertEqual(status, 400)
        self.assertIn("already", payload.decode())
        status, _, payload, _ = self.act(first["id"], "withdraw-fulfilment", reason="wrong pack sent")
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_stakeholder_request(first["id"])
        self.assertIsNone(row["fulfilled_date"])
        self.assertIn("wrong pack sent", row["history"])
        self.assertIn("2027-02-08", row["history"])
        status, _, payload, _ = self.act(first["id"], "fulfil", fulfilled_date="2027-02-11")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.stakeholder_totals(self.cid)["fulfilled_late"], 2)

    def test_correct_cancel_restore_and_archive_guard(self):
        first, _, _, _ = self.build()
        status, _, payload, _ = self.act(
            first["id"],
            "correct",
            party="Village council and school board",
            description="Traffic and pedestrian safety summary",
            reason="request wording",
        )
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_stakeholder_request(first["id"])
        self.assertEqual(row["party"], "Village council and school board")
        self.assertIn("request wording", row["history"])
        status, _, payload, _ = self.act(first["id"], "cancel", reason="duplicate entry")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.stakeholder_totals(self.cid)["standing"], 3)
        status, _, payload, _ = self.act(first["id"], "restore", reason="was correct")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.stakeholder_totals(self.cid)["standing"], 4)
        self.store.set_archived(self.cid, True, "closed 1732")
        with self.assertRaises(ValueError):
            self.store.create_stakeholder_request(
                self.cid,
                {
                    "reference": "SE-9",
                    "kind": "information_request",
                    "requester": "employer",
                    "stakeholder": "affected",
                    "party": "x",
                    "requested_date": "2027-05-01",
                    "due_date": "2027-05-02",
                    "description": "note",
                },
            )
        with self.assertRaises(ValueError):
            self.store.set_stakeholder_status(first["id"], "cancelled", "no")

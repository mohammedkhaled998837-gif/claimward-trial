"""Other contractors & site sharing register (SPD GCC 8.1-8.2).

Hand figures (schedule days inclusive): OC-1661 schedule
2027-02-01..2027-02-28 = 28 days, started 2027-02-03 (2 days
late), finished 2027-03-04 (4 days past schedule end).
OC-1661B schedule 2027-02-15..2027-03-15 = 29 days, not
started; at as-of 2027-02-20 its schedule began 5 days ago;
overlap with OC-1661 is 2027-02-15..28 = 14 days. OC-1661C
2027-04-01..2027-04-10 modified (notified 2027-03-20) to
2027-04-05..2027-04-14, upcoming at as-of. OC-1661D ES
assessment 2027-02-10, started and finished that day.
Totals standing 4, started 2, finished 2, late_start 1,
overrun 1, modifications 1, awaiting_start 1, upcoming 1 at
as-of, overlapping_pairs 2 (A/B 14 days, A/D 1 day), overlap_days 15.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class OtherContractors1661Test(unittest.TestCase):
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
            "reference": ["OC-1661"],
            "kind": ["other_contractor"],
            "party": ["Roads contractor"],
            "source": ["schedule"],
            "schedule_start": ["2027-02-01"],
            "schedule_end": ["2027-02-28"],
            "facilities": ["water point and access road"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/other-contractors", form)

    def act(self, entry_id, action, **form):
        return self.post(f"/other-contractors/{entry_id}/{action}", {k: [v] for k, v in form.items()})

    def build(self):
        for over in (
            {},
            {
                "reference": ["OC-1661B"],
                "kind": ["utility"],
                "party": ["Water utility"],
                "schedule_start": ["2027-02-15"],
                "schedule_end": ["2027-03-15"],
                "facilities": ["trench crossing, no facilities owed"],
            },
            {
                "reference": ["OC-1661C"],
                "kind": ["public_authority"],
                "party": ["Roads authority"],
                "schedule_start": ["2027-04-01"],
                "schedule_end": ["2027-04-10"],
                "facilities": ["inspection cabin"],
            },
            {
                "reference": ["OC-1661D"],
                "kind": ["es_assessment"],
                "party": ["Employer ES team"],
                "source": ["pm_instruction"],
                "schedule_start": ["2027-02-10"],
                "schedule_end": ["2027-02-10"],
                "facilities": ["escorted walkover"],
            },
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())
        by_ref = {r["reference"]: r for r in self.store.list_other_contractors(self.cid)}
        first, second, third, fourth = (
            by_ref["OC-1661"],
            by_ref["OC-1661B"],
            by_ref["OC-1661C"],
            by_ref["OC-1661D"],
        )
        for entry_id, action, form in (
            (first["id"], "start", {"started_date": "2027-02-03"}),
            (first["id"], "finish", {"finished_date": "2027-03-04"}),
            (
                third["id"],
                "modify",
                {
                    "notified_date": "2027-03-20",
                    "new_start": "2027-04-05",
                    "new_end": "2027-04-14",
                    "description": "Authority moved its window",
                },
            ),
            (fourth["id"], "start", {"started_date": "2027-02-10"}),
            (fourth["id"], "finish", {"finished_date": "2027-02-10"}),
        ):
            status, _, payload, _ = self.act(entry_id, action, **form)
            self.assertEqual(status, 303, payload.decode())
        return first, second, third, fourth

    def test_totals_overlap_and_as_of_standing(self):
        self.build()
        totals = self.store.other_contractor_totals(self.cid, "2027-02-20")
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(totals["started"], 2)
        self.assertEqual(totals["finished"], 2)
        self.assertEqual(totals["late_start"], 1)
        self.assertEqual(totals["overrun"], 1)
        self.assertEqual(totals["modifications"], 1)
        self.assertEqual(totals["awaiting_start"], 1)
        self.assertEqual(totals["upcoming"], 1)
        self.assertEqual(totals["overlapping_pairs"], 2)
        self.assertEqual(totals["overlap_days"], 15)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/other-contractors?as_of=2027-02-20")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("28 days", text)
        self.assertIn("2 days late", text)
        self.assertIn("4 days past", text)
        self.assertIn("5 days ago", text)
        self.assertIn("14 days", text)
        self.assertIn("2027-04-01", text)  # original schedule kept
        self.assertIn("2027-04-05", text)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/other-contractors")
        self.assertEqual(status, 200)
        self.assertIn("as_of", payload.decode())
        self.assertNotIn("5 days ago", payload.decode())

    def test_duplicate_variant_blank_and_bad_schedule_refused(self):
        self.build()
        status, _, payload, _ = self.create(reference=[" oc\u2060-1661 "])
        self.assertEqual(status, 400)
        self.assertIn("OC-1661", payload.decode())
        for over, needle in (
            ({"reference": ["OC-9"], "kind": [""]}, "kind"),
            ({"reference": ["OC-9"], "source": [""]}, "source"),
            (
                {"reference": ["OC-9"], "schedule_start": ["2027-03-10"], "schedule_end": ["2027-03-01"]},
                "schedule_end",
            ),
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(needle, payload.decode())
        self.assertEqual(len(self.store.list_other_contractors(self.cid)), 4)

    def test_order_second_fact_modify_and_withdraw(self):
        first, second, third, _ = self.build()
        status, _, payload, _ = self.act(second["id"], "finish", finished_date="2027-02-20")
        self.assertEqual(status, 400)
        self.assertIn("started", payload.decode())
        status, _, payload, _ = self.act(first["id"], "start", started_date="2027-02-04")
        self.assertEqual(status, 400)
        self.assertIn("already", payload.decode())
        status, _, payload, _ = self.act(
            first["id"],
            "modify",
            notified_date="2027-03-05",
            new_start="2027-03-06",
            new_end="2027-03-20",
            description="too late",
        )
        self.assertEqual(status, 400)
        self.assertIn("finished", payload.decode())
        # Constraint carries: start cannot be withdrawn while finish stands.
        status, _, payload, _ = self.act(first["id"], "withdraw-start", reason="wrong date")
        self.assertEqual(status, 400)
        self.assertIn("finish", payload.decode())
        status, _, payload, _ = self.act(first["id"], "withdraw-finish", reason="still on site")
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.act(first["id"], "withdraw-start", reason="wrong date")
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_other_contractor(first["id"])
        self.assertIsNone(row["started_date"])
        self.assertIn("still on site", row["history"])
        # Withdrawing the modification restores the previous schedule.
        status, _, payload, _ = self.act(third["id"], "withdraw-modification", reason="notice was for another site")
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_other_contractor(third["id"])
        self.assertEqual(row["schedule_start"], "2027-04-01")
        self.assertEqual(row["schedule_end"], "2027-04-10")
        self.assertIn("2027-04-05", row["history"])

    def test_correct_cancel_restore_and_archive_guard(self):
        first, _, _, _ = self.build()
        status, _, payload, _ = self.act(
            first["id"],
            "correct",
            party="Roads and drainage contractor",
            facilities="water point, access road and laydown",
            reason="schedule wording",
        )
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_other_contractor(first["id"])
        self.assertEqual(row["party"], "Roads and drainage contractor")
        self.assertIn("schedule wording", row["history"])
        status, _, payload, _ = self.act(first["id"], "cancel", reason="duplicate entry")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.other_contractor_totals(self.cid)["standing"], 3)
        status, _, payload, _ = self.act(first["id"], "restore", reason="was correct")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.other_contractor_totals(self.cid)["standing"], 4)
        self.store.set_archived(self.cid, True, "closed 1661")
        with self.assertRaises(ValueError):
            self.store.create_other_contractor(
                self.cid,
                {
                    "reference": "OC-9",
                    "kind": "utility",
                    "party": "x",
                    "source": "schedule",
                    "schedule_start": "2027-05-01",
                    "schedule_end": "2027-05-02",
                    "facilities": "none",
                },
            )
        with self.assertRaises(ValueError):
            self.store.set_other_contractor_status(first["id"], "cancelled", "no")

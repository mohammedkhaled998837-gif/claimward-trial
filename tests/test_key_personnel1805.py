"""Key personnel & equipment register (SPD GCC 9.1-9.2).

Hand figures: KP-1805 key personnel identified in Bid,
proposed 2027-01-05, PM approved 2027-01-07. KP-1805B
replacement key personnel proposed 2027-03-01, approved
2027-03-04 with qualifications equal or better. EQ-1805
equipment identified in Bid, approved 2027-01-06.
KP-1805C other personnel proposed 2027-03-05, awaiting PM
decision 10 days at as-of 2027-03-15. KP-1805D key
personnel approved 2027-01-07, removed 2027-02-10 on
ground (d) safety/health/environment with a named
replacement.
Totals standing 5, key_personnel 3, equipment 1,
other_personnel 1, approved 4, rejected 0,
awaiting_decision 1, removed 1, replacements 1.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class KeyPersonnel1805Test(unittest.TestCase):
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
            "reference": ["KP-1805"],
            "kind": ["key_personnel"],
            "name": ["Site agent A"],
            "role": ["Site agent"],
            "source": ["bid"],
            "replaces": [""],
            "proposed_date": ["2027-01-05"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/key-personnel", form)

    def act(self, entry_id, action, **form):
        return self.post(f"/key-personnel/{entry_id}/{action}", {k: [v] for k, v in form.items()})

    def build(self):
        for over in (
            {},
            {
                "reference": ["KP-1805B"],
                "name": ["Site agent B"],
                "source": ["replacement"],
                "replaces": ["Site agent A"],
                "proposed_date": ["2027-03-01"],
            },
            {
                "reference": ["EQ-1805"],
                "kind": ["equipment"],
                "name": ["Tower crane TC-1"],
                "role": ["Lifting"],
                "proposed_date": ["2027-01-05"],
            },
            {
                "reference": ["KP-1805C"],
                "kind": ["other_personnel"],
                "name": ["Surveyor C"],
                "role": ["Surveying"],
                "source": ["pm_approved_other"],
                "proposed_date": ["2027-03-05"],
            },
            {
                "reference": ["KP-1805D"],
                "name": ["Safety officer D"],
                "role": ["Safety officer"],
                "proposed_date": ["2027-01-05"],
            },
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())
        by_ref = {r["reference"]: r for r in self.store.list_key_personnel(self.cid)}
        rows = tuple(by_ref[r] for r in ("KP-1805", "KP-1805B", "EQ-1805", "KP-1805C", "KP-1805D"))
        for entry_id, form in (
            (
                rows[0]["id"],
                {"decision": "approved", "decision_date": "2027-01-07", "qualifications": "not_applicable"},
            ),
            (
                rows[1]["id"],
                {"decision": "approved", "decision_date": "2027-03-04", "qualifications": "equal_or_better"},
            ),
            (
                rows[2]["id"],
                {"decision": "approved", "decision_date": "2027-01-06", "qualifications": "not_applicable"},
            ),
            (
                rows[4]["id"],
                {"decision": "approved", "decision_date": "2027-01-07", "qualifications": "not_applicable"},
            ),
        ):
            status, _, payload, _ = self.act(entry_id, "decision", **form)
            self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.act(
            rows[4]["id"],
            "removal",
            ground="safety_health_environment",
            removal_date="2027-02-10",
            replacement_appropriate="yes",
            replacement="Safety officer E",
            description="persisted in conduct prejudicial to safety",
        )
        self.assertEqual(status, 303, payload.decode())
        return rows

    def test_totals_and_as_of_standing(self):
        self.build()
        totals = self.store.key_personnel_totals(self.cid, "2027-03-15")
        self.assertEqual(totals["standing"], 5)
        self.assertEqual(totals["key_personnel"], 3)
        self.assertEqual(totals["equipment"], 1)
        self.assertEqual(totals["other_personnel"], 1)
        self.assertEqual(totals["approved"], 4)
        self.assertEqual(totals["rejected"], 0)
        self.assertEqual(totals["awaiting_decision"], 1)
        self.assertEqual(totals["removed"], 1)
        self.assertEqual(totals["replacements"], 1)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/key-personnel?as_of=2027-03-15")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("10 days", text)
        self.assertIn("Safety officer E", text)
        self.assertIn("equal or better", text)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/key-personnel")
        self.assertEqual(status, 200)
        self.assertIn("as_of", payload.decode())
        self.assertNotIn("10 days", payload.decode())

    def test_duplicate_variant_and_blank_choices_refused(self):
        self.build()
        status, _, payload, _ = self.create(reference=[" kp\u2060-1805 "])
        self.assertEqual(status, 400)
        self.assertIn("KP-1805", payload.decode())
        for over in ({"reference": ["KP-9"], "kind": [""]}, {"reference": ["KP-9"], "source": [""]}):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, payload.decode())
        # Replacement without naming who it replaces.
        status, _, payload, _ = self.create(reference=["KP-9"], source=["replacement"], replaces=[""])
        self.assertEqual(status, 400)
        self.assertIn("replaces", payload.decode())
        self.assertEqual(len(self.store.list_key_personnel(self.cid)), 5)

    def test_replacement_below_qualifications_cannot_be_approved(self):
        rows = self.build()
        status, _, payload, _ = self.create(
            reference=["KP-1805F"],
            name=["Site agent F"],
            source=["replacement"],
            replaces=["Site agent B"],
            proposed_date=["2027-03-10"],
        )
        self.assertEqual(status, 303, payload.decode())
        entry = [r for r in self.store.list_key_personnel(self.cid) if r["reference"] == "KP-1805F"][0]
        status, _, payload, _ = self.act(
            entry["id"], "decision", decision="approved", decision_date="2027-03-12", qualifications="below"
        )
        self.assertEqual(status, 400)
        self.assertIn("equal", payload.decode())
        self.assertIsNone(self.store.get_key_personnel(entry["id"])["decision"])
        # Rejecting the below-qualifications replacement is a recorded fact.
        status, _, payload, _ = self.act(
            entry["id"], "decision", decision="rejected", decision_date="2027-03-12", qualifications="below"
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.key_personnel_totals(self.cid)["rejected"], 1)
        # Second decision over a recorded one.
        status, _, payload, _ = self.act(
            rows[0]["id"],
            "decision",
            decision="rejected",
            decision_date="2027-03-13",
            qualifications="not_applicable",
        )
        self.assertEqual(status, 400)
        self.assertIn("already", payload.decode())

    def test_removal_guards_and_withdraw(self):
        rows = self.build()
        # Equipment cannot be removed under GCC 9.2 (persons only).
        status, _, payload, _ = self.act(
            rows[2]["id"],
            "removal",
            ground="misconduct",
            removal_date="2027-02-01",
            replacement_appropriate="no",
            replacement="",
            description="crane",
        )
        self.assertEqual(status, 400)
        self.assertIn("equipment", payload.decode())
        # Awaiting-decision person is not employed yet.
        status, _, payload, _ = self.act(
            rows[3]["id"],
            "removal",
            ground="misconduct",
            removal_date="2027-03-10",
            replacement_appropriate="no",
            replacement="",
            description="too soon",
        )
        self.assertEqual(status, 400)
        self.assertIn("approved", payload.decode())
        # Blank ground refused, nothing stored.
        status, _, payload, _ = self.act(
            rows[0]["id"],
            "removal",
            ground="",
            removal_date="2027-03-10",
            replacement_appropriate="no",
            replacement="",
            description="no ground",
        )
        self.assertEqual(status, 400)
        self.assertIn("ground", payload.decode())
        self.assertIsNone(self.store.get_key_personnel(rows[0]["id"])["removal_date"])
        # Decision cannot be withdrawn while removal stands on it.
        status, _, payload, _ = self.act(rows[4]["id"], "withdraw-decision", reason="wrong entry")
        self.assertEqual(status, 400)
        self.assertIn("removal", payload.decode())
        status, _, payload, _ = self.act(rows[4]["id"], "withdraw-removal", reason="removal was another person")
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_key_personnel(rows[4]["id"])
        self.assertIsNone(row["removal_date"])
        self.assertIn("another person", row["history"])
        self.assertEqual(self.store.key_personnel_totals(self.cid)["removed"], 0)

    def test_correct_cancel_restore_and_archive_guard(self):
        rows = self.build()
        status, _, payload, _ = self.act(
            rows[0]["id"], "correct", name="Site agent A senior", role="Site agent", reason="name as in Bid"
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.get_key_personnel(rows[0]["id"])["name"], "Site agent A senior")
        status, _, payload, _ = self.act(rows[0]["id"], "cancel", reason="duplicate entry")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.key_personnel_totals(self.cid)["standing"], 4)
        status, _, payload, _ = self.act(rows[0]["id"], "restore", reason="was correct")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.key_personnel_totals(self.cid)["standing"], 5)
        self.store.set_archived(self.cid, True, "closed 1805")
        with self.assertRaises(ValueError):
            self.store.create_key_personnel(
                self.cid,
                {
                    "reference": "KP-9",
                    "kind": "key_personnel",
                    "name": "x",
                    "role": "y",
                    "source": "bid",
                    "replaces": "",
                    "proposed_date": "2027-05-01",
                },
            )
        with self.assertRaises(ValueError):
            self.store.set_key_personnel_status(rows[0]["id"], "cancelled", "no")

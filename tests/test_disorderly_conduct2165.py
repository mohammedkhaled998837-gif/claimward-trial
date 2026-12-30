"""Disorderly conduct prevention register (SPD GCC 9.4.5).

Hand figures: DC-1 disorderly reviewed, no incident; DC-2
unlawful not reviewed, no incident; DC-3 riotous reviewed,
incident occurred; DC-4 disorderly not reviewed, incident
occurred; DC-5 unlawful reviewed, no incident.
Totals standing 5, unlawful 2, riotous 1, disorderly 2,
reviewed 3, not reviewed 2, no incident 3, occurred 2.
Cancel DC-4 -> 4/1/1/1; restore -> back. Correct DC-2 to
reviewed -> reviewed 4, not reviewed 1.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class DisorderlyConduct2165Test(unittest.TestCase):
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
            "reference": ["DC-1"],
            "conduct_type": ["disorderly"],
            "measure": ["toolbox talk and site rules signed at induction"],
            "personnel_group": ["steel fixers"],
            "place": ["main gate and laydown area"],
            "responsible": ["site agent"],
            "effective_date": ["2027-03-01"],
            "review_state": ["reviewed"],
            "review_date": ["2027-03-15"],
            "review_result": ["rules understood, no breaches"],
            "incident_state": ["none"],
            "incident_date": [""],
            "incident_description": [""],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/disorderly-conduct", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/disorderly-conduct/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def build(self):
        rows = (
            {},
            {
                "reference": ["DC-2"],
                "conduct_type": ["unlawful"],
                "measure": ["no alcohol on site, bags checked at gate"],
                "personnel_group": ["all personnel"],
                "effective_date": ["2027-03-02"],
                "review_state": ["not_yet"],
                "review_date": [""],
                "review_result": [""],
            },
            {
                "reference": ["DC-3"],
                "conduct_type": ["riotous"],
                "measure": ["pay-day queue marshals and staggered release"],
                "personnel_group": ["day labor"],
                "place": ["pay office"],
                "effective_date": ["2027-03-03"],
                "review_date": ["2027-03-20"],
                "review_result": ["queue orderly after marshals added"],
                "incident_state": ["occurred"],
                "incident_date": ["2027-03-10"],
                "incident_description": ["crowd pushed at pay window, nobody hurt"],
            },
            {
                "reference": ["DC-4"],
                "measure": ["night lighting and patrol of accommodation"],
                "personnel_group": ["accommodation residents"],
                "place": ["labor camp"],
                "effective_date": ["2027-03-04"],
                "review_state": ["not_yet"],
                "review_date": [""],
                "review_result": [""],
                "incident_state": ["occurred"],
                "incident_date": ["2027-03-12"],
                "incident_description": ["loud argument after hours, dispersed by patrol"],
            },
            {
                "reference": ["DC-5"],
                "conduct_type": ["unlawful"],
                "measure": ["tool store issue log and lock-up"],
                "personnel_group": ["store crew"],
                "place": ["tool store"],
                "effective_date": ["2027-03-05"],
                "review_date": ["2027-03-19"],
                "review_result": ["log complete"],
            },
        )
        for over in rows:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())

    def test_totals_cancel_restore_correct(self):
        self.build()
        totals = self.store.disorderly_conduct_totals(self.cid)
        self.assertEqual(
            totals,
            {
                "standing": 5,
                "unlawful": 2,
                "riotous": 1,
                "disorderly": 2,
                "reviewed": 3,
                "not_reviewed": 2,
                "no_incident": 3,
                "incident_occurred": 2,
            },
        )
        rows = {r["reference"]: r for r in self.store.list_disorderly_conduct(self.cid)}
        status, _, payload, _ = self.act(rows["DC-4"]["id"], "cancel", reason="camp closed")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.disorderly_conduct_totals(self.cid)
        self.assertEqual(
            (totals["standing"], totals["disorderly"], totals["not_reviewed"], totals["incident_occurred"]),
            (4, 1, 1, 1),
        )
        status, _, payload, _ = self.act(rows["DC-4"]["id"], "restore", reason="camp reopened")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.disorderly_conduct_totals(self.cid)["standing"], 5)
        status, _, payload, _ = self.act(
            rows["DC-2"]["id"],
            "correct",
            review_state="reviewed",
            review_date="2027-03-22",
            review_result="gate checks working",
            incident_state="none",
            incident_date="",
            incident_description="",
            reason="first review done",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.disorderly_conduct_totals(self.cid)
        self.assertEqual((totals["reviewed"], totals["not_reviewed"]), (4, 1))
        row = self.store.get_disorderly_conduct(rows["DC-2"]["id"])
        self.assertIn("not yet reviewed", row["history"])

    def test_page_names_clause_and_states(self):
        self.build()
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/disorderly-conduct")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("GCC 9.4.5", text)
        self.assertIn("not yet reviewed", text)
        self.assertIn("incident occurred", text)

    def test_refusals_store_nothing(self):
        self.build()
        bad = (
            {"reference": [" dc-1 "]},  # duplicate identity variant
            {"reference": ["DC-9"], "conduct_type": [""]},
            {"reference": ["DC-9"], "conduct_type": ["rude"]},
            {"reference": ["DC-9"], "measure": [""]},
            {"reference": ["DC-9"], "responsible": [""]},
            {"reference": ["DC-9"], "review_state": [""]},
            {"reference": ["DC-9"], "review_state": ["not_yet"]},  # carries date+result
            {"reference": ["DC-9"], "review_date": ["2027-02-01"]},  # before effective
            {"reference": ["DC-9"], "incident_state": ["occurred"]},  # no date/description
            {"reference": ["DC-9"], "incident_date": ["2027-03-09"]},  # date with none
        )
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.disorderly_conduct_totals(self.cid)["standing"], 5)


if __name__ == "__main__":
    unittest.main()

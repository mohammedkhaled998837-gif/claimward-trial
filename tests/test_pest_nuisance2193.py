"""Insect and pest nuisance register (SPD GCC 9.4.10).

Hand figures: PN-1 insect reviewed, insecticide used; PN-2
pest not reviewed, not used; PN-3 pest reviewed, used; PN-4
insect not reviewed, not used; PN-5 insect reviewed, used.
Totals standing 5, insect 3, pest 2, reviewed 3, not reviewed
2, insecticide used 3, not used 2. Cancel PN-4 -> 4/2/1/2;
restore -> back. Correct PN-2 to reviewed and used ->
reviewed 4, not reviewed 1, used 4, not used 1.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class PestNuisance2193Test(unittest.TestCase):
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
            "reference": ["PN-1"],
            "nuisance_type": ["insect"],
            "precaution": ["screens on accommodation windows and nets issued"],
            "personnel_group": ["accommodation residents"],
            "place": ["labor camp"],
            "responsible": ["camp manager"],
            "health_regulation": ["municipal health circular 12/2026 as typed"],
            "effective_date": ["2027-03-01"],
            "review_state": ["reviewed"],
            "review_date": ["2027-03-15"],
            "review_result": ["screens intact, bites down"],
            "insecticide_state": ["used"],
            "insecticide_name": ["approved residual spray as labelled"],
            "insecticide_date": ["2027-03-02"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/pest-nuisance", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/pest-nuisance/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def build(self):
        rows = (
            {},
            {
                "reference": ["PN-2"],
                "nuisance_type": ["pest"],
                "precaution": ["sealed food store and traps at doors"],
                "personnel_group": ["canteen crew"],
                "place": ["canteen"],
                "effective_date": ["2027-03-02"],
                "review_state": ["not_yet"],
                "review_date": [""],
                "review_result": [""],
                "insecticide_state": ["not_used"],
                "insecticide_name": [""],
                "insecticide_date": [""],
            },
            {
                "reference": ["PN-3"],
                "nuisance_type": ["pest"],
                "precaution": ["waste bins lidded and emptied daily"],
                "place": ["waste area"],
                "effective_date": ["2027-03-03"],
                "review_date": ["2027-03-20"],
                "review_result": ["no droppings seen"],
                "insecticide_date": ["2027-03-04"],
            },
            {
                "reference": ["PN-4"],
                "precaution": ["standing water drained after rain"],
                "place": ["laydown area"],
                "effective_date": ["2027-03-04"],
                "review_state": ["not_yet"],
                "review_date": [""],
                "review_result": [""],
                "insecticide_state": ["not_used"],
                "insecticide_name": [""],
                "insecticide_date": [""],
            },
            {
                "reference": ["PN-5"],
                "precaution": ["long sleeves and repellent at dusk shifts"],
                "personnel_group": ["night crew"],
                "place": ["batching plant"],
                "effective_date": ["2027-03-05"],
                "review_date": ["2027-03-19"],
                "review_result": ["repellent stock full"],
                "insecticide_date": ["2027-03-06"],
            },
        )
        for over in rows:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())

    def test_totals_cancel_restore_correct(self):
        self.build()
        totals = self.store.pest_nuisance_totals(self.cid)
        self.assertEqual(
            totals,
            {
                "standing": 5,
                "insect": 3,
                "pest": 2,
                "reviewed": 3,
                "not_reviewed": 2,
                "insecticide_used": 3,
                "insecticide_not_used": 2,
            },
        )
        rows = {r["reference"]: r for r in self.store.list_pest_nuisance(self.cid)}
        status, _, payload, _ = self.act(rows["PN-4"]["id"], "cancel", reason="area paved")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.pest_nuisance_totals(self.cid)
        self.assertEqual(
            (totals["standing"], totals["insect"], totals["not_reviewed"], totals["insecticide_not_used"]),
            (4, 2, 1, 1),
        )
        status, _, payload, _ = self.act(rows["PN-4"]["id"], "restore", reason="ponding returned")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.pest_nuisance_totals(self.cid)["standing"], 5)
        status, _, payload, _ = self.act(
            rows["PN-2"]["id"],
            "correct",
            review_state="reviewed",
            review_date="2027-03-22",
            review_result="traps checked, store sealed",
            insecticide_state="used",
            insecticide_name="approved bait stations as labelled",
            insecticide_date="2027-03-21",
            reason="first review done",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.pest_nuisance_totals(self.cid)
        self.assertEqual(
            (totals["reviewed"], totals["not_reviewed"], totals["insecticide_used"], totals["insecticide_not_used"]),
            (4, 1, 4, 1),
        )
        row = self.store.get_pest_nuisance(rows["PN-2"]["id"])
        self.assertIn("not yet reviewed", row["history"])
        self.assertIn("insecticide not used", row["history"])

    def test_page_names_clause_and_states(self):
        self.build()
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/pest-nuisance")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("GCC 9.4.10", text)
        self.assertIn("not yet reviewed", text)
        self.assertIn("insecticide not used", text)

    def test_refusals_store_nothing(self):
        self.build()
        bad = (
            {"reference": [" pn-1 "]},
            {"reference": ["PN-9"], "nuisance_type": [""]},
            {"reference": ["PN-9"], "nuisance_type": ["rodent"]},
            {"reference": ["PN-9"], "precaution": [""]},
            {"reference": ["PN-9"], "health_regulation": [""]},
            {"reference": ["PN-9"], "review_state": [""]},
            {"reference": ["PN-9"], "review_state": ["not_yet"]},
            {"reference": ["PN-9"], "review_date": ["2027-02-01"]},
            {"reference": ["PN-9"], "insecticide_state": [""]},
            {"reference": ["PN-9"], "insecticide_name": [""]},
            {"reference": ["PN-9"], "insecticide_state": ["not_used"]},
        )
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.pest_nuisance_totals(self.cid)["standing"], 5)


if __name__ == "__main__":
    unittest.main()

"""Forced labor register (SPD GCC 9.4.14).

Hand figures: FL-1 contractor reviewed no incident, FL-2
subcontractor reviewed none, FL-3 contractor not yet reviewed
none, FL-4 subcontractor not yet reviewed trafficking incident,
FL-5 contractor reviewed forced-labor incident. Standing 5,
reviewed 3, not yet 2, incidents 2, none 3, contractor 3,
subcontractor 2. Cancel FL-4 -> standing 4, incidents 1, not
yet 1; restore back. Correct FL-3 to reviewed -> reviewed 4,
not yet 1, history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class ForcedLabor2213Test(unittest.TestCase):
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
            "reference": ["FL-1"],
            "employer": ["contractor"],
            "work_group": ["direct site labor gangs"],
            "place": ["main site"],
            "control_measure": ["contracts checked voluntary, no document retention, wages paid direct"],
            "effective_date": ["2027-03-01"],
            "review_state": ["reviewed"],
            "review_date": ["2027-03-15"],
            "review_outcome": ["no forced labor indicators found"],
            "incident_state": ["none"],
            "incident_form": [""],
            "incident_date": [""],
            "incident_description": [""],
            "incident_action": [""],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/forced-labor", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/forced-labor/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def build(self):
        rows = (
            {},
            {"reference": ["FL-2"], "employer": ["subcontractor"], "work_group": ["rebar subcontractor crews"]},
            {
                "reference": ["FL-3"],
                "work_group": ["night security contractor staff"],
                "review_state": ["not_yet"],
                "review_date": [""],
                "review_outcome": [""],
            },
            {
                "reference": ["FL-4"],
                "employer": ["subcontractor"],
                "work_group": ["labor supply agency workers"],
                "review_state": ["not_yet"],
                "review_date": [""],
                "review_outcome": [""],
                "incident_state": ["occurred"],
                "incident_form": ["trafficking"],
                "incident_date": ["2027-03-20"],
                "incident_description": ["agency charged recruitment fees and held passports"],
                "incident_action": ["agency suspended, passports returned, workers interviewed"],
            },
            {
                "reference": ["FL-5"],
                "work_group": ["earthworks gangs"],
                "incident_state": ["occurred"],
                "incident_form": ["forced_labor"],
                "incident_date": ["2027-03-18"],
                "incident_description": ["overtime exacted under threat of wage withholding"],
                "incident_action": ["practice stopped, withheld wages paid"],
            },
        )
        for row in rows:
            status, _, payload, _ = self.create(**row)
            self.assertEqual(status, 303, payload.decode())

    def test_totals_cancel_restore_correct(self):
        self.build()
        totals = self.store.forced_labor_totals(self.cid)
        self.assertEqual(totals["standing"], 5)
        self.assertEqual(totals["reviewed"], 3)
        self.assertEqual(totals["not_yet"], 2)
        self.assertEqual(totals["incidents"], 2)
        self.assertEqual(totals["none"], 3)
        self.assertEqual(totals["contractor"], 3)
        self.assertEqual(totals["subcontractor"], 2)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/forced-labor")
        self.assertEqual(status, 200)
        self.assertIn("GCC 9.4.14", payload.decode())
        fl4 = [r for r in self.store.list_forced_labor(self.cid) if r["reference"] == "FL-4"][0]
        status, _, payload, _ = self.act(fl4["id"], "cancel", reason="duplicate of agency file")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.forced_labor_totals(self.cid)
        self.assertEqual((totals["standing"], totals["incidents"], totals["not_yet"]), (4, 1, 1))
        status, _, payload, _ = self.act(fl4["id"], "restore", reason="agency file is separate")
        self.assertEqual(status, 303, payload.decode())
        fl3 = [r for r in self.store.list_forced_labor(self.cid) if r["reference"] == "FL-3"][0]
        status, _, payload, _ = self.act(
            fl3["id"],
            "correct",
            review_state="reviewed",
            review_date="2027-04-01",
            review_outcome="interviews confirm voluntary engagement",
            reason="review completed",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.forced_labor_totals(self.cid)
        self.assertEqual((totals["reviewed"], totals["not_yet"]), (4, 1))
        row = self.store.get_forced_labor(fl3["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        cases = (
            {"reference": [""]},
            {"employer": [""]},
            {"employer": ["agency"]},
            {"work_group": [""]},
            {"place": [""]},
            {"control_measure": [""]},
            {"effective_date": [""]},
            {"effective_date": ["01/03/2027"]},
            {"review_state": [""]},
            {"review_date": [""]},
            {"review_outcome": [""]},
            {"review_date": ["2027-02-01"]},
            {"incident_state": [""]},
            {"incident_form": ["forced_labor"]},
            {
                "incident_state": ["occurred"],
                "incident_form": [""],
                "incident_date": ["2027-03-20"],
                "incident_description": ["x"],
                "incident_action": ["y"],
            },
            {
                "incident_state": ["occurred"],
                "incident_form": ["slavery"],
                "incident_date": ["2027-03-20"],
                "incident_description": ["x"],
                "incident_action": ["y"],
            },
            {
                "incident_state": ["occurred"],
                "incident_form": ["forced_labor"],
                "incident_date": ["2027-02-01"],
                "incident_description": ["x"],
                "incident_action": ["y"],
            },
        )
        for over in cases:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.forced_labor_totals(self.cid)["standing"], 0)
        status, _, payload, _ = self.create()
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.create(reference=[" fl-1 "])
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.forced_labor_totals(self.cid)["standing"], 1)

    def test_contract_page_links_register(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}")
        self.assertEqual(status, 200)
        self.assertIn(f"/contracts/{self.cid}/forced-labor", payload.decode())


if __name__ == "__main__":
    unittest.main()

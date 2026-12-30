"""Spill clean-ups register (Appendix B(m)(v)).

Hand figures: SP-1..SP-5, contamination water SP-1,2 (2),
soil SP-3 (1), water_and_soil SP-4 (1), no_contamination
SP-5 (1), standing 5. Cancel SP-5: 4/2/1/1/0, restore
back. Correct SP-5 to soil: 5/2/2/1/0, history keeps
no_contamination.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class SpillCleanups2647Test(unittest.TestCase):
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
            "reference": ["SP-1"],
            "reporting_period": ["2027-02"],
            "material_spilled": ["diesel"],
            "location": ["fuel store bund"],
            "amount": ["about 40 litres"],
            "actions_taken": ["bund pumped out, absorbent pads laid"],
            "material_disposal": ["contaminated pads to licensed waste contractor"],
            "contamination": ["water"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/spill-cleanups", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.create(reference="SP-2")[0], 303)
        self.assertEqual(self.create(reference="SP-3", contamination="soil")[0], 303)
        self.assertEqual(self.create(reference="SP-4", contamination="water_and_soil")[0], 303)
        self.assertEqual(self.create(reference="SP-5", contamination="no_contamination")[0], 303)

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/spill-cleanups")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.spill_cleanups_totals(self.cid)
        return (
            t["standing"],
            t["water"],
            t["soil"],
            t["water_and_soil"],
            t["no_contamination"],
        )

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 2, 1, 1, 1))
        body = self.page()
        self.assertIn("Appendix B(m)(v)", body)
        self.assertIn("spill", body.lower())
        rows = {r["reference"]: r for r in self.store.list_spill_cleanups(self.cid)}
        status, *_ = self.post(f"/spill-cleanups/{rows['SP-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 2, 1, 1, 0))
        status, *_ = self.post(f"/spill-cleanups/{rows['SP-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/spill-cleanups/{rows['SP-5']['id']}/correct",
            {
                "material_spilled": ["hydraulic oil"],
                "location": ["grader park"],
                "amount": ["about 5 litres"],
                "actions_taken": ["soil scraped and bagged"],
                "material_disposal": ["bagged soil to licensed waste contractor"],
                "contamination": ["soil"],
                "reason": ["inspection found soil contamination"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 2, 2, 1, 0))
        row = self.store.get_spill_cleanups(rows["SP-5"]["id"])
        self.assertIn("no_contamination", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "SP-9", "reporting_period": ""},
            {"reference": "SP-9", "material_spilled": ""},
            {"reference": "SP-9", "location": ""},
            {"reference": "SP-9", "amount": ""},
            {"reference": "SP-9", "actions_taken": ""},
            {"reference": "SP-9", "material_disposal": ""},
            {"reference": "SP-9", "contamination": ""},
            {"reference": "SP-9", "contamination": "assumed"},
            {"reference": " sp-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.spill_cleanups_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/spill-cleanups",
            {"reference": ["SP-1"]},
            None,
        )
        self.assertEqual(status, 403)

"""Environment protection register (SPD GCC 18.3).

Hand figures: ENV-1894 emission on site measured 120 over
limit 100 mg/m3 (specification) = exceedance; ENV-1894B
effluent off site 40 within 50 mg/L (applicable law);
ENV-1894C surface discharge on site not measured; ENV-1894D
damage/nuisance off site not measured; ENV-1894E other
pollutant on site 10 equal to limit 10 = within. Totals
standing 5, on_site 3, off_site 2, exceedances 1, within 2,
not_measured 2, awaiting_agreement 5. Agreeing remedy for
ENV-1894D due 2027-03-01: awaiting 4, agreed 1, overdue 1
at as_of 2027-03-15. Completing 2027-03-10 with PM
satisfied: done 1, agreed 0, overdue 0.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Environment1894Test(unittest.TestCase):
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
            "reference": ["ENV-1894"],
            "kind": ["emission"],
            "location": ["on_site"],
            "observed_date": ["2027-02-01"],
            "description": ["dust emission at batching plant"],
            "measured_value": ["120"],
            "limit_value": ["100"],
            "unit": ["mg/m3"],
            "limit_basis": ["specification"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/environment", form)

    def act(self, entry_id, action, **form):
        return self.post(f"/environment/{entry_id}/{action}", {k: [v] for k, v in form.items()})

    def build(self):
        for over in (
            {},
            {
                "reference": ["ENV-1894B"],
                "kind": ["effluent"],
                "location": ["off_site"],
                "observed_date": ["2027-02-03"],
                "description": ["effluent at outfall"],
                "measured_value": ["40"],
                "limit_value": ["50"],
                "unit": ["mg/L"],
                "limit_basis": ["applicable_law"],
            },
            {
                "reference": ["ENV-1894C"],
                "kind": ["surface_discharge"],
                "observed_date": ["2027-02-05"],
                "description": ["surface discharge seen, not measured"],
                "measured_value": [""],
                "limit_value": [""],
                "unit": [""],
                "limit_basis": [""],
            },
            {
                "reference": ["ENV-1894D"],
                "kind": ["damage_nuisance"],
                "location": ["off_site"],
                "observed_date": ["2027-02-07"],
                "description": ["noise nuisance to neighbours"],
                "measured_value": [""],
                "limit_value": [""],
                "unit": [""],
                "limit_basis": [""],
            },
            {
                "reference": ["ENV-1894E"],
                "kind": ["other_pollutant"],
                "observed_date": ["2027-02-09"],
                "description": ["pollutant at limit"],
                "measured_value": ["10"],
                "limit_value": ["10"],
                "unit": ["dB"],
            },
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())

    def test_hand_figures_and_remedy(self):
        self.build()
        totals = self.store.environment_totals(self.cid)
        self.assertEqual(totals["standing"], 5)
        self.assertEqual(totals["on_site"], 3)
        self.assertEqual(totals["off_site"], 2)
        self.assertEqual(totals["exceedances"], 1)
        self.assertEqual(totals["within_limit"], 2)
        self.assertEqual(totals["not_measured"], 2)
        self.assertEqual(totals["awaiting_agreement"], 5)
        self.assertEqual(totals["remedy_agreed"], 0)
        self.assertEqual(totals["remedy_done"], 0)
        self.assertIsNone(totals["overdue"])
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/environment")
        self.assertEqual(status, 200)
        self.assertIn("GCC 18.3", payload.decode())
        self.assertIn("exceeds", payload.decode())
        rows = {r["reference"]: r for r in self.store.list_environment(self.cid)}
        entry = rows["ENV-1894D"]["id"]
        status, _, payload, _ = self.act(
            entry, "agree-remedy", agreed_actions="fit silencers", remedy_due_date="2027-03-01"
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.environment_totals(self.cid, as_of="2027-03-15")
        self.assertEqual(totals["awaiting_agreement"], 4)
        self.assertEqual(totals["remedy_agreed"], 1)
        self.assertEqual(totals["overdue"], 1)
        # completing without PM satisfaction refused, nothing changes
        status, _, payload, _ = self.act(entry, "complete-remedy", remedy_date="2027-03-10", pm_satisfied="no")
        self.assertEqual(status, 400)
        self.assertIn("satisfaction", payload.decode())
        self.assertEqual(self.store.environment_totals(self.cid)["remedy_done"], 0)
        status, _, payload, _ = self.act(entry, "complete-remedy", remedy_date="2027-03-10", pm_satisfied="yes")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.environment_totals(self.cid, as_of="2027-03-15")
        self.assertEqual(totals["remedy_done"], 1)
        self.assertEqual(totals["remedy_agreed"], 0)
        self.assertEqual(totals["overdue"], 0)
        # second completion refused
        status, _, _, _ = self.act(entry, "complete-remedy", remedy_date="2027-03-11", pm_satisfied="yes")
        self.assertEqual(status, 400)

    def test_refusals_store_nothing(self):
        self.build()
        for over in (
            {"reference": [" env-1894⁠ "]},  # invisible/case/space duplicate
            {"reference": ["ENV-1894X"], "kind": [""]},
            {"reference": ["ENV-1894X"], "location": [""]},
            {"reference": ["ENV-1894X"], "description": [""]},
            {"reference": ["ENV-1894X"], "measured_value": ["-1"]},
            {"reference": ["ENV-1894X"], "limit_value": [""]},  # partial trio
            {"reference": ["ENV-1894X"], "unit": [""]},
            {"reference": ["ENV-1894X"], "limit_basis": [""]},
            {"reference": ["ENV-1894X"], "observed_date": [""]},
        ):
            status, _, _, _ = self.create(**over)
            self.assertEqual(status, 400, over)
        self.assertEqual(self.store.environment_totals(self.cid)["standing"], 5)

    def test_withdraw_correct_cancel_restore(self):
        self.build()
        rows = {r["reference"]: r for r in self.store.list_environment(self.cid)}
        entry = rows["ENV-1894"]["id"]
        status, _, payload, _ = self.act(
            entry, "agree-remedy", agreed_actions="spray water", remedy_due_date="2027-02-20"
        )
        self.assertEqual(status, 303, payload.decode())
        # correct while remedy agreed refused
        status, _, _, _ = self.act(
            entry,
            "correct",
            description="dust",
            measured_value="90",
            limit_value="100",
            unit="mg/m3",
            limit_basis="specification",
            reason="re-measured",
        )
        self.assertEqual(status, 400)
        status, _, payload, _ = self.act(entry, "withdraw-agreement", reason="PM asked for another plan")
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.act(
            entry,
            "correct",
            description="dust emission re-measured",
            measured_value="90",
            limit_value="100",
            unit="mg/m3",
            limit_basis="specification",
            reason="re-measured",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.environment_totals(self.cid)
        self.assertEqual(totals["exceedances"], 0)
        self.assertEqual(totals["within_limit"], 3)
        status, _, _, _ = self.act(entry, "cancel", reason="")
        self.assertEqual(status, 400)
        status, _, payload, _ = self.act(entry, "cancel", reason="entered twice in error")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.environment_totals(self.cid)["standing"], 4)
        status, _, payload, _ = self.act(entry, "restore", reason="it was real")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.environment_totals(self.cid)["standing"], 5)

    def test_archived_contract_refuses_create_and_remedy(self):
        self.build()
        rows = {r["reference"]: r for r in self.store.list_environment(self.cid)}
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/archive", {"archived": ["1"], "reason": ["archive 1894"]}
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.create(reference=["ENV-1894Z"])
        self.assertEqual(status, 400)
        self.assertIn("archived", payload.decode())
        status, _, payload, _ = self.act(
            rows["ENV-1894D"]["id"], "agree-remedy", agreed_actions="x", remedy_due_date="2027-03-01"
        )
        self.assertEqual(status, 400)
        self.assertIn("archived", payload.decode())
        self.assertEqual(self.store.environment_totals(self.cid)["standing"], 5)
        self.assertEqual(self.store.environment_totals(self.cid)["awaiting_agreement"], 5)


if __name__ == "__main__":
    unittest.main()

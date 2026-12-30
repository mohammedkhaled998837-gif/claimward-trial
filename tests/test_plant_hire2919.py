"""Plant hire register: on/off hire, idle days, user rates.

Hand calculation: EX-1 on 2027-01-04 off 2027-01-08 inclusive
5 days, idle 1, working 4, 4x3000 + 1x1000 = 13,000. CR-1 on
2027-01-05 still on hire at 2027-01-07 inclusive 3 days, idle
0, 3x5000 = 15,000. Totals 8/7/1 days, 28,000.00.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

D = Decimal

# Arabic plant names below are user-entered data, kept as written.
EX = {
    "reference": ["EX-1"],
    "plant_name": ["حفار Excavator"],
    "hirer": ["Plant Co"],
    "on_hire": ["2027-01-04"],
    "off_hire": ["2027-01-08"],
    "as_of": ["2027-01-08"],
    "idle_days": ["1"],
    "daily_rate": ["3000"],
    "idle_daily_rate": ["1000"],
}
CR = {
    "reference": ["CR-1"],
    "plant_name": ["ونش Crane"],
    "hirer": ["Plant Co"],
    "on_hire": ["2027-01-05"],
    "off_hire": [""],
    "as_of": ["2027-01-07"],
    "idle_days": ["0"],
    "daily_rate": ["5000"],
    "idle_daily_rate": ["0"],
}


class PlantHireTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form)

    def test_register_totals_export_and_refusals(self):
        for form in (EX, CR):
            status, _, payload, _ = self.post(f"/contracts/{self.cid}/plant-hire", form)
            self.assertEqual(status, 303, payload.decode())
        totals = self.store.plant_hire_totals(self.cid)
        self.assertEqual(totals["standing"], 2)
        self.assertEqual(totals["hire_days"], 8)
        self.assertEqual(totals["working_days"], 7)
        self.assertEqual(totals["idle_days"], D("1"))
        self.assertEqual(totals["cost"], D("28000.00"))

        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/plant-hire")
        self.assertEqual(status, 200)
        self.assertIn("28,000.00", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/plant-hire.csv")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("EX-1", text)
        self.assertIn("13000.00", text)
        self.assertIn("28000.00", text)

        # Duplicate reference, off before on, idle over period,
        # blank rate: each refused, totals unchanged.
        bad = [
            dict(EX),
            dict(EX, reference=["EX-2"], off_hire=["2027-01-03"]),
            dict(EX, reference=["EX-3"], idle_days=["6"]),
            dict(EX, reference=["EX-4"], daily_rate=[""]),
        ]
        for form in bad:
            status, _, payload, _ = self.post(f"/contracts/{self.cid}/plant-hire", form)
            self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.plant_hire_totals(self.cid)["cost"], D("28000.00"))
        self.assertEqual(len(self.store.list_plant_hire(self.cid)), 2)

        # Cancel with reason drops the cost; restore brings it back.
        ex = next(r for r in self.store.list_plant_hire(self.cid) if r["reference"] == "EX-1")
        status, _, payload, _ = self.post(f"/plant-hire/{ex['id']}/cancel", {"reason": ["wrong contract"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.plant_hire_totals(self.cid)["cost"], D("15000.00"))
        status, _, payload, _ = self.post(f"/plant-hire/{ex['id']}/restore", {"reason": ["right contract"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.plant_hire_totals(self.cid)["cost"], D("28000.00"))

    def test_archived_contract_refuses_correct_and_cancel(self):
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/plant-hire", EX)
        self.assertEqual(status, 303, payload.decode())
        ex = self.store.list_plant_hire(self.cid)[0]
        self.store.set_archived(self.cid, True, "contract closed")
        corr = {k: v for k, v in EX.items() if k != "reference"}
        corr["daily_rate"] = ["9999"]
        corr["reason"] = ["probe"]
        status, _, payload, _ = self.post(f"/plant-hire/{ex['id']}/correct", corr)
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.get_plant_hire(ex["id"])["daily_rate"], "3000")
        status, _, payload, _ = self.post(f"/plant-hire/{ex['id']}/cancel", {"reason": ["probe"]})
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.get_plant_hire(ex["id"])["status"], "standing")


if __name__ == "__main__":
    unittest.main()

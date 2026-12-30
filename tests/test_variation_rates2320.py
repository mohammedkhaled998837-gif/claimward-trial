"""Variation rate basis register (SPD GCC 42.6).

Hand figures in sheet 2320: standing 5, boq 3, new 2,
EGP 2780, USD 80; cancel VR-4 EGP 2750; correct VR-2 to
boq 5x200=1000 gives boq 4, new 1, EGP 2530.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class VariationRates2320Test(unittest.TestCase):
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
            "reference": ["VR-1"],
            "variation": ["Extra blockwork wall"],
            "basis_state": ["boq_rate"],
            "boq_item": ["Item 3.2 blockwork 200mm"],
            "pm_opinion": ["Quantity and timing do not change unit cost"],
            "cause": [""],
            "quotation_reference": [""],
            "quantity": ["10"],
            "unit": ["m2"],
            "rate": ["100"],
            "currency": ["EGP"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/variation-rates", form)

    def new_rates(self, **over):
        base = {
            "basis_state": "new_rates",
            "boq_item": "",
            "pm_opinion": "",
            "cause": "unit_cost_changes",
            "quotation_reference": "Q-77",
        }
        base.update(over)
        return self.create(**base)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.new_rates(reference="VR-2", variation="Night concreting", quantity="5", rate="250")[0], 303
        )
        self.assertEqual(
            self.create(reference="VR-3", variation="Imported valves", quantity="2", rate="40", currency="USD")[0],
            303,
        )
        self.assertEqual(
            self.new_rates(
                reference="VR-4",
                variation="Special coating",
                cause="nature_timing_not_correspond",
                quantity="3",
                rate="10",
            )[0],
            303,
        )
        self.assertEqual(self.create(reference="VR-5", variation="Extra door", quantity="1", rate="500")[0], 303)

    def totals(self):
        return self.store.variation_rates_totals(self.cid)

    def test_hand_figures_cancel_correct(self):
        self.seed()
        t = self.totals()
        self.assertEqual((t["standing"], t["boq_rate"], t["new_rates"]), (5, 3, 2))
        self.assertEqual(t["value_by_currency"], {"EGP": Decimal("2780"), "USD": Decimal("80")})
        rows = {r["reference"]: r for r in self.store.list_variation_rates(self.cid)}
        self.assertEqual(
            self.post(f"/variation-rates/{rows['VR-4']['id']}/cancel", {"reason": ["duplicate entry"]})[0], 303
        )
        t = self.totals()
        self.assertEqual((t["standing"], t["new_rates"]), (4, 1))
        self.assertEqual(t["value_by_currency"]["EGP"], Decimal("2750"))
        self.assertEqual(
            self.post(f"/variation-rates/{rows['VR-4']['id']}/restore", {"reason": ["not a duplicate"]})[0], 303
        )
        form = {
            "basis_state": ["boq_rate"],
            "boq_item": ["Item 2.1 concrete"],
            "pm_opinion": ["Timing does not change unit cost"],
            "cause": [""],
            "quotation_reference": [""],
            "quantity": ["5"],
            "unit": ["m3"],
            "rate": ["200"],
            "currency": ["EGP"],
            "reason": ["PM opinion recorded"],
        }
        self.assertEqual(self.post(f"/variation-rates/{rows['VR-2']['id']}/correct", form)[0], 303)
        t = self.totals()
        self.assertEqual((t["boq_rate"], t["new_rates"]), (4, 1))
        self.assertEqual(t["value_by_currency"]["EGP"], Decimal("2530"))
        row = self.store.get_variation_rates(rows["VR-2"]["id"])
        self.assertIn("new_rates", row["history"])
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/variation-rates")
        self.assertEqual(status, 200)
        self.assertIn("GCC 42.6", payload.decode())

    def test_refusals(self):
        self.seed()
        bad = [
            {"reference": "VR-9", "variation": ""},
            {"reference": " vr-1 ", "variation": "copy"},
            {"reference": "VR-9", "basis_state": ""},
            {"reference": "VR-9", "basis_state": "guess"},
            {"reference": "VR-9", "boq_item": ""},
            {"reference": "VR-9", "pm_opinion": ""},
            {"reference": "VR-9", "cause": "unit_cost_changes"},
            {"reference": "VR-9", "quotation_reference": "Q-1"},
            {"reference": "VR-9", "quantity": "0"},
            {"reference": "VR-9", "quantity": "-2"},
            {"reference": "VR-9", "rate": "abc"},
            {"reference": "VR-9", "currency": ""},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        for over in [
            {"reference": "VR-9", "cause": ""},
            {"reference": "VR-9", "cause": "cheaper"},
            {"reference": "VR-9", "quotation_reference": ""},
            {"reference": "VR-9", "boq_item": "Item 1"},
            {"reference": "VR-9", "pm_opinion": "no change"},
        ]:
            status, _, payload, _ = self.new_rates(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.totals()["standing"], 5)
        status, _, _, _ = self.app.handle(
            "POST", f"/contracts/{self.cid}/variation-rates", {"reference": ["VR-9"]}, None
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

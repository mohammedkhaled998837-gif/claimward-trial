"""Compensation events register (SPD GCC 46.1-46.4).

Hand figures: CE-1 kind (c) PM-ordered delay, cost+time, early
warning given, contractor forecast, PM decided EGP 120000.50 price
increase + 5 extension days. CE-2 kind (f) adverse ground, cost
only, no early warning (46.4 named), PM own forecast, decided
EGP 30000 + 0 days. CE-3 kind (i) delayed advance, time only,
warning given, forecast not provided, pending. CE-4 kind (d) test
with no Defect, neither effect, warning given, contractor forecast,
decided EGP 0 + 0 days. Totals: standing 4, decided 3, pending 1,
warning not given 1, effects 1 each, EGP increase 150000.50,
extension 5. Cancel CE-2: standing 3, EGP 120000.50, warning 0;
restore back. Correct CE-1 to 125000.50: EGP 155000.50, history
keeps 120000.50.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class CompensationEvents2085Test(unittest.TestCase):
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
            "reference": ["CE-1"],
            "kind": ["pm_delay_or_late_instruction"],
            "event_date": ["2027-01-10"],
            "description": ["PM ordered delay of culvert works"],
            "effect": ["cost_and_time"],
            "early_warning": ["given"],
            "warning_reference": ["EW-1"],
            "warning_date": ["2027-01-09"],
            "forecast_basis": ["contractor_forecast"],
            "forecast_reference": ["FC-1"],
            "decision": ["decided"],
            "decision_reference": ["PMD-1"],
            "decision_date": ["2027-01-20"],
            "price_increase": ["120000.50"],
            "currency": ["EGP"],
            "extension_days": ["5"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/compensation-events", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/compensation-events/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def build(self):
        rows = [
            {},
            {
                "reference": ["CE-2"],
                "kind": ["adverse_ground_conditions"],
                "event_date": ["2027-01-12"],
                "description": ["Rock where boreholes showed clay"],
                "effect": ["cost_only"],
                "early_warning": ["not_given"],
                "warning_reference": [""],
                "warning_date": [""],
                "forecast_basis": ["pm_forecast"],
                "forecast_reference": ["PMF-2"],
                "decision_reference": ["PMD-2"],
                "decision_date": ["2027-01-22"],
                "price_increase": ["30000"],
                "extension_days": ["0"],
            },
            {
                "reference": ["CE-3"],
                "kind": ["advance_payment_delayed"],
                "event_date": ["2027-01-15"],
                "description": ["Advance paid three weeks late"],
                "effect": ["time_only"],
                "warning_reference": ["EW-3"],
                "warning_date": ["2027-01-14"],
                "forecast_basis": ["not_provided"],
                "forecast_reference": [""],
                "decision": ["pending"],
                "decision_reference": [""],
                "decision_date": [""],
                "price_increase": [""],
                "currency": [""],
                "extension_days": [""],
            },
            {
                "reference": ["CE-4"],
                "kind": ["test_no_defect"],
                "event_date": ["2027-01-18"],
                "description": ["Uncover test found no defect"],
                "effect": ["neither"],
                "warning_reference": ["EW-4"],
                "warning_date": ["2027-01-17"],
                "forecast_reference": ["FC-4"],
                "decision_reference": ["PMD-4"],
                "decision_date": ["2027-01-25"],
                "price_increase": ["0"],
                "extension_days": ["0"],
            },
        ]
        for over in rows:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())

    def test_hand_figures(self):
        self.build()
        totals = self.store.compensation_event_totals(self.cid)
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(totals["decided"], 3)
        self.assertEqual(totals["pending"], 1)
        self.assertEqual(totals["warning_not_given"], 1)
        self.assertEqual(totals["cost_and_time"], 1)
        self.assertEqual(totals["cost_only"], 1)
        self.assertEqual(totals["time_only"], 1)
        self.assertEqual(totals["neither"], 1)
        self.assertEqual(totals["increase_by_currency"], {"EGP": Decimal("150000.50")})
        self.assertEqual(totals["extension_days"], 5)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/compensation-events")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("GCC 46.4", text)
        self.assertIn("150000.50", text)

    def test_cancel_restore_correct(self):
        self.build()
        rows = {r["reference"]: r for r in self.store.list_compensation_events(self.cid)}
        status, _, payload, _ = self.act(rows["CE-2"]["id"], "cancel", reason="recorded twice")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.compensation_event_totals(self.cid)
        self.assertEqual(totals["standing"], 3)
        self.assertEqual(totals["increase_by_currency"], {"EGP": Decimal("120000.50")})
        self.assertEqual(totals["warning_not_given"], 0)
        status, _, payload, _ = self.act(rows["CE-2"]["id"], "restore", reason="it stands")
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.act(
            rows["CE-1"]["id"],
            "correct",
            effect="cost_and_time",
            early_warning="given",
            warning_reference="EW-1",
            warning_date="2027-01-09",
            forecast_basis="contractor_forecast",
            forecast_reference="FC-1",
            decision="decided",
            decision_reference="PMD-1",
            decision_date="2027-01-20",
            price_increase="125000.50",
            currency="EGP",
            extension_days="5",
            reason="PM revised figure",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.compensation_event_totals(self.cid)
        self.assertEqual(totals["increase_by_currency"], {"EGP": Decimal("155000.50")})
        row = self.store.get_compensation_event(rows["CE-1"]["id"])
        self.assertIn("120000.50", row["history"])

    def test_refusals_store_nothing(self):
        self.build()
        bad = [
            {"reference": [" ce-1 "]},
            {"reference": ["CE-9"], "kind": [""]},
            {"reference": ["CE-9"], "kind": ["weather"]},
            {"reference": ["CE-9"], "event_date": ["2027-13-01"]},
            {"reference": ["CE-9"], "description": [""]},
            {"reference": ["CE-9"], "effect": [""]},
            {"reference": ["CE-9"], "early_warning": [""]},
            {"reference": ["CE-9"], "warning_reference": [""]},
            {"reference": ["CE-9"], "early_warning": ["not_given"]},
            {"reference": ["CE-9"], "forecast_basis": [""]},
            {"reference": ["CE-9"], "forecast_reference": [""]},
            {"reference": ["CE-9"], "decision": [""]},
            {"reference": ["CE-9"], "decision_reference": [""]},
            {"reference": ["CE-9"], "price_increase": ["-1"]},
            {"reference": ["CE-9"], "extension_days": ["1.5"]},
            {"reference": ["CE-9"], "effect": ["neither"]},
            {
                "reference": ["CE-9"],
                "forecast_basis": ["not_provided"],
                "forecast_reference": [""],
            },
            {
                "reference": ["CE-9"],
                "decision": ["pending"],
            },
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.compensation_event_totals(self.cid)["standing"], 4)


if __name__ == "__main__":
    unittest.main()

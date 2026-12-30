"""GCC 52.1 early-completion bonus, hand calculation.

Amount 1,000,000; bonus 0.05%/day original = 500/day; cap 2% = 20,000.
Intended 2027-03-31, certificate 2027-03-11: 20 early days, less 5 paid
acceleration days = 15 eligible days; bonus 15 x 500 = 7,500.
"""

import unittest
from decimal import Decimal

from claimward.domain import ZERO_PREVIOUS, compute_claim
from claimward.store import Store
from claimward.web import App

D = Decimal
CONTRACT = {
    "contract_amount": "1000000",
    "retention_pct": "5",
    "retention_release_mode": "half_at_completion",
    "advance_kind": "percent",
    "advance_value": "10",
    "advance_recovery_method": "percent_of_gross",
    "advance_recovery_value": "10",
    "ld_rate_kind": "amount_per_day",
    "ld_rate_value": "1000",
    "ld_cap_kind": "percent",
    "ld_cap_value": "10",
    "ld_cap_basis": "original",
    "bonus_rate_kind": "percent_per_day",
    "bonus_rate_value": "0.05",
    "bonus_cap_kind": "percent",
    "bonus_cap_value": "2",
    "bonus_cap_basis": "original",
    "rounding_rule": "line_half_up_2",
}
LINE = [
    {
        "code": "A",
        "description": "A",
        "unit": "m",
        "rate": D("1000"),
        "boq_qty": D("100"),
        "prev_cum_qty": D(0),
        "prev_amount": D(0),
        "cum_qty": D("100"),
    }
]


class BonusDomainTest(unittest.TestCase):
    def test_hand_calculation_and_no_double_pay(self):
        result = compute_claim(
            CONTRACT,
            LINE,
            dict(ZERO_PREVIOUS),
            is_final=True,
            early_days_cumulative=D(20),
            acceleration_days_paid=D(5),
        )
        summary = result["summary"]
        self.assertEqual(summary["bonus_eligible_days"], D(15))
        self.assertEqual(summary["bonus_rate_per_day"], D("500.00"))
        self.assertEqual(summary["bonus_cap"], D("20000.00"))
        self.assertEqual(summary["bonus_this"], D("7500.00"))
        self.assertEqual(summary["bonus_paid_cum"], D("7500.00"))
        # Gross 100,000; retention released 0 (none held); advance balance
        # recovered in final 100,000; bonus is the only positive movement.
        self.assertEqual(summary["gross_current"], D("100000.00"))
        self.assertEqual(summary["net_current"], D("7500.00"))

        previous = {key: summary[key] for key in ZERO_PREVIOUS}
        again = compute_claim(
            CONTRACT,
            [dict(LINE[0], prev_cum_qty=D(100), prev_amount=D("100000"))],
            previous,
            is_final=True,
            early_days_cumulative=D(20),
            acceleration_days_paid=D(5),
        )
        self.assertEqual(again["summary"]["bonus_this"], D("0.00"))

    def test_cap_and_acceleration_validation(self):
        capped = compute_claim(
            CONTRACT,
            LINE,
            dict(ZERO_PREVIOUS),
            is_final=True,
            early_days_cumulative=D(100),
            acceleration_days_paid=D(0),
        )
        self.assertEqual(capped["summary"]["bonus_paid_cum"], D("20000.00"))
        with self.assertRaisesRegex(ValueError, "acceleration"):
            compute_claim(
                CONTRACT,
                LINE,
                dict(ZERO_PREVIOUS),
                is_final=True,
                early_days_cumulative=D(20),
                acceleration_days_paid=D(21),
            )


class BonusScreenTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        self.token = getattr(self.app, "csrf_token", "")

    def tearDown(self):
        self.store.close()

    def post(self, path, form):
        form = dict(form)
        if self.token:
            form.setdefault("csrf_token", [self.token])
        return self.app.handle("POST", path, form, None)

    def contract_form(self, **extra):
        form = {
            "name": ["Bonus1222"],
            "currency": ["EGP"],
            "country": ["مصر"],
            "rule_set": ["World Bank SPD Small Works (September 2025)"],
            "contract_amount": ["1000000"],
            "completion_date": ["2027-03-31"],
            "retention_pct": ["5"],
            "retention_release_mode": ["half_at_completion"],
            "advance_kind": ["none"],
            "advance_value": [""],
            "advance_recovery_method": ["manual"],
            "advance_recovery_value": [""],
            "ld_rate_kind": ["none"],
            "ld_rate_value": [""],
            "ld_cap_kind": ["none"],
            "ld_cap_value": [""],
            "ld_cap_basis": ["original"],
            "rounding_rule": ["line_half_up_2"],
            "defects_liability_months": ["12"],
            "payment_due_days": ["28"],
            "rerate_mode": ["no_adjustment"],
            "rerate_qty_threshold_pct": [""],
            "rerate_value_threshold_pct": [""],
            "fiscal_year_start_month": ["1"],
        }
        form.update(extra)
        return form

    def test_unrecorded_bonus_blocks_early_final_until_explicit_choice(self):
        status, _, payload, headers = self.post("/contracts", self.contract_form())
        self.assertEqual(status, 303, payload.decode())
        contract_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/claims",
            {
                "period_from": ["2027-03-01"],
                "period_to": ["2027-03-31"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["yes"],
                "completion_certificate_date": ["2027-03-11"],
            },
        )
        self.assertIn(status, (400, 200))
        self.assertIn("bonus", payload.decode().lower())
        self.assertEqual(self.store.list_claims(contract_id), [])

    def test_explicit_bonus_requires_acceleration_and_shows_pack_csv(self):
        status, _, payload, headers = self.post(
            "/contracts",
            self.contract_form(
                bonus_rate_kind=["percent_per_day"],
                bonus_rate_value=["0.05"],
                bonus_cap_kind=["percent"],
                bonus_cap_value=["2"],
                bonus_cap_basis=["original"],
            ),
        )
        self.assertEqual(status, 303, payload.decode())
        contract_id = int(headers["Location"].rsplit("/", 1)[1])
        base = {
            "period_from": ["2027-03-01"],
            "period_to": ["2027-03-31"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["yes"],
            "completion_certificate_date": ["2027-03-11"],
        }
        status, _, payload, _ = self.post(f"/contracts/{contract_id}/claims", base)
        self.assertIn("acceleration", payload.decode().lower())
        self.assertEqual(self.store.list_claims(contract_id), [])
        status, _, payload, headers = self.post(
            f"/contracts/{contract_id}/claims", dict(base, acceleration_days_paid=["5"])
        )
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.app.handle("GET", f"/claims/{claim_id}", {}, None)
        self.assertEqual(status, 200)
        self.assertIn("7,500.00", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/claims/{claim_id}/export.csv", {}, None)
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("bonus_this,7500.00", payload.decode())


if __name__ == "__main__":
    unittest.main()

"""Price adjustment tests (design: docs/price-claims-payment.md).

Fixture: fixtures/price-claims/** — Pc 1.0775, adjusted 2155000.00,
retention 107750.00, net 1947250.00, correction delta -10000.00,
interest 5917.81 + 3234.90 = 9152.71.
"""

import unittest
from decimal import Decimal

from claimward import domain
from claimward.money import Rounding

INPUTS = [
    {"name": "Steel", "coefficient_b": "0.50", "base_index_io": "100", "current_index_im": "112"},
    {"name": "Labour", "coefficient_b": "0.35", "base_index_io": "200", "current_index_im": "210"},
]


class PriceFactorTest(unittest.TestCase):
    def test_pc_exact(self):
        self.assertEqual(domain.price_factor("0.15", INPUTS), Decimal("1.0775"))

    def test_coefficients_must_sum_to_one(self):
        with self.assertRaises(ValueError):
            domain.price_factor("0.10", INPUTS)

    def test_empty_index_refused_naming_row(self):
        bad = [dict(INPUTS[0], current_index_im=""), INPUTS[1]]
        with self.assertRaises(ValueError) as ctx:
            domain.price_factor("0.15", bad)
        self.assertIn("Steel", str(ctx.exception))

    def test_zero_base_index_refused(self):
        bad = [dict(INPUTS[0], base_index_io="0"), INPUTS[1]]
        with self.assertRaises(ValueError):
            domain.price_factor("0.15", bad)


class AdjustmentMoneyTest(unittest.TestCase):
    def test_fixture_totals(self):
        contract = {"price_adjustment_basis": "spd-gcc49-formula", "rounding_rule": "line_half_up_2"}
        out = domain.price_adjustment(contract, Decimal("2000000.00"), "0.15", INPUTS)
        self.assertEqual(out["pc"], Decimal("1.0775"))
        self.assertEqual(out["adjusted"], Decimal("2155000.00"))
        self.assertEqual(out["adjustment"], Decimal("155000.00"))

    def test_off_means_no_adjustment_and_says_so(self):
        contract = {"price_adjustment_basis": "off", "rounding_rule": "line_half_up_2"}
        out = domain.price_adjustment(contract, Decimal("2000000.00"), None, [])
        self.assertEqual(out["adjustment"], Decimal("0.00"))
        self.assertIn("no price adjustment", out["label"])

    def test_index_correction_delta_next_certificate(self):
        rnd = Rounding("line_half_up_2")
        delta = domain.index_correction_delta(Decimal("2000000.00"), Decimal("1.0775"), Decimal("1.0725"), rnd)
        self.assertEqual(delta, Decimal("-10000.00"))


class InterestAndNoticeTest(unittest.TestCase):
    def test_interest_exact_per_payment_line(self):
        rnd = Rounding("line_half_up_2")
        a = domain.late_interest(Decimal("1500000.00"), Decimal("12"), 12, "actual/365", rnd)
        b = domain.late_interest(Decimal("447250.00"), Decimal("12"), 22, "actual/365", rnd)
        self.assertEqual(a, Decimal("5917.81"))
        self.assertEqual(b, Decimal("3234.90"))
        self.assertEqual(a + b, Decimal("9152.71"))

    def test_notice_elapsed_days_statement(self):
        text = domain.notice_statement("2027-02-01", "2027-02-08", 10, "elapsed-days")
        self.assertIn("7 elapsed days (day 8) of 10", text)
        self.assertIn("in time", text)

    def test_late_notice_named(self):
        text = domain.notice_statement("2027-02-01", "2027-02-20", 10, "elapsed-days")
        self.assertIn("late", text)


if __name__ == "__main__":
    unittest.main()


class ComputeClaimPriceTest(unittest.TestCase):
    def test_fixture_net_through_compute_claim(self):
        contract = {
            "price_adjustment_basis": "spd-gcc49-formula",
            "price_fixed_a": "0.15",
            "price_inputs": INPUTS,
            "price_retention_base": "adjusted_certified",
            "rounding_rule": "line_half_up_2",
            "retention_pct": "5",
            "retention_release_mode": "half_at_completion",
            "advance_kind": "amount",
            "advance_value": "100000",
            "advance_recovery_method": "manual",
            "advance_recovery_value": None,
            "ld_rate_kind": "none",
            "ld_rate_value": None,
            "ld_cap_kind": "none",
            "ld_cap_value": None,
            "ld_cap_basis": "original",
            "contract_amount": "10000000",
            "rerate_mode": "no_adjustment",
        }
        lines = [
            {
                "code": "1",
                "description": "works",
                "unit": "lot",
                "rate": "1",
                "boq_qty": "3000000",
                "prev_cum_qty": "0",
                "prev_amount": "0",
                "cum_qty": "2000000",
            }
        ]
        out = domain.compute_claim(contract, lines, domain.ZERO_PREVIOUS, advance_recovery_manual=Decimal("100000"))
        s = out["summary"]
        self.assertEqual(s["price_pc"], Decimal("1.0775"))
        self.assertEqual(s["gross_before_adjustment"], Decimal("2000000.00"))
        self.assertEqual(s["price_adjustment"], Decimal("155000.00"))
        self.assertEqual(s["retention_withheld"], Decimal("107750.00"))
        self.assertEqual(s["net_current"], Decimal("1947250.00"))


class PriceScreenTest(unittest.TestCase):
    def test_fixture_through_screen_and_payments(self):
        from claimward.store import Store
        from claimward.web import App

        store = Store(":memory:")
        app = App(store)

        def post(path, form=None, files=None):
            form = dict(form or {})
            form.setdefault("csrf_token", [app.csrf_token])
            return app.handle("POST", path, form, files)

        form = {
            "name": ["Price contract"],
            "project": ["P"],
            "owner": ["O"],
            "consultant": ["C"],
            "engineer": ["E"],
            "currency": ["EGP"],
            "country": ["مصر"],
            "rule_set": ["World Bank SPD Small Works (September 2025)"],
            "contract_amount": ["10000000"],
            "completion_date": ["2027-12-31"],
            "retention_pct": ["5"],
            "retention_release_mode": ["half_at_completion"],
            "advance_kind": ["amount"],
            "advance_value": ["100000"],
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
            "fiscal_year_start_month": ["7"],
            "price_adjustment_basis": ["spd-gcc49-formula"],
            "price_fixed_a": ["0.15"],
            "price_retention_base": ["adjusted_certified"],
            "price_inputs": [
                "حديد | Steel | 0.50 | 100 | 112 | Publisher | "
                "Bulletin 2027-03 | 2027-03\n"
                "عمالة | Labour | 0.35 | 200 | 210 | Publisher | "
                "Bulletin 2027-03 | 2027-03"
            ],
            "interest_enabled": ["yes"],
            "interest_rate_pct": ["12"],
            "interest_day_count": ["actual/365"],
        }
        status, _, payload, headers = post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        cid = int(headers["Location"].rsplit("/", 1)[1])
        boq = b"code,description,unit,qty,rate\nA,works,lot,3000000,1\n"
        status, _, payload, _ = post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", boq)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, _, _ = post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
        self.assertEqual(status, 303)
        item = store.list_items(cid)[0]
        status, _, payload, headers = post(
            f"/contracts/{cid}/claims",
            {
                "period_from": ["2027-03-01"],
                "period_to": ["2027-03-31"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["100000"],
                "is_final": ["no"],
                f"current_{item['id']}": ["2000000"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = app.handle("GET", f"/claims/{claim_id}")
        text = payload.decode()
        self.assertIn("Pc=1.0775", text)
        self.assertIn("1,947,250.00", text)
        post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-03-31"]})
        post(f"/claims/{claim_id}/certify", {"certificate_date": ["2027-03-31"]})
        for ref, paid, amount in (
            ("PAY-2027-0510", "2027-05-10", "1500000"),
            ("PAY-2027-0520", "2027-05-20", "447250"),
        ):
            status, _, payload, _ = post(
                f"/contracts/{cid}/payments",
                {"reference": [ref], "date_paid": [paid], "amount": [amount], f"alloc_{claim_id}": [amount]},
            )
            self.assertEqual(status, 303, payload.decode())
        # Same reference again: refused, totals unchanged.
        status, _, payload, _ = post(
            f"/contracts/{cid}/payments",
            {
                "reference": ["PAY-2027-0510"],
                "date_paid": ["2027-05-10"],
                "amount": ["1500000"],
                f"alloc_{claim_id}": ["1500000"],
            },
        )
        self.assertNotEqual(status, 303)
        status, _, payload, _ = app.handle("GET", f"/contracts/{cid}")
        text = payload.decode()
        self.assertIn("5,917.81", text)
        self.assertIn("3,234.90", text)
        store.close()

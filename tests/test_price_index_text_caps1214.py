"""Price-index identity text caps (engineer month, price adjustment)."""

import unittest

from claimward.store import Store
from claimward.web import App


def contract_form(app: App, lengths: tuple[int, int, int, int]) -> dict[str, list[str]]:
    name_ar, name, source, reference = ("ح" * lengths[0], "S" * lengths[1], "P" * lengths[2], "R" * lengths[3])
    return {
        "csrf_token": [app.csrf_token],
        "name": ["Index cap contract"],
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
        "price_inputs": [f"{name_ar} | {name} | 0.85 | 100 | 112 | {source} | {reference} | 2027-03"],
        "interest_enabled": ["no"],
        "interest_rate_pct": [""],
        "interest_day_count": [""],
    }


class PriceIndexTextCapsTest(unittest.TestCase):
    def test_over_cap_fields_named_all_at_once_and_nothing_saved(self) -> None:
        store = Store(":memory:")
        app = App(store)
        status, _, payload, _ = app.handle("POST", "/contracts", contract_form(app, (301, 302, 303, 304)))
        text = payload.decode()
        self.assertEqual(status, 400, text)
        for field, length in (
            ("name_ar", 301),
            ("name", 302),
            ("index_source", 303),
            ("index_reference", 304),
        ):
            self.assertIn(field, text)
            self.assertIn(str(length), text)
        self.assertIn("300", text)
        self.assertEqual(store.list_contracts(), [])

    def test_at_cap_fields_record(self) -> None:
        store = Store(":memory:")
        app = App(store)
        status, _, payload, _ = app.handle("POST", "/contracts", contract_form(app, (300, 300, 300, 300)))
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(store.list_contracts()), 1)


if __name__ == "__main__":
    unittest.main()

"""Form allocation ids beyond int64, and history settings completeness.

A payment allocation field naming a claim id beyond SQLite's int64
range (alloc_99999999999999999999) used to reach the database lookup
and drop the connection with an unhandled OverflowError instead of
the named refusal an ordinary ghost allocation gets; nothing was
saved either way, but the user saw a dead page, not a reason.

The fiscal-year start month, the rule set and the rerate rule are
also settings the frozen history is read under: the fiscal month
groups certified claims into report years, the rule set names the
source the certified figures were produced under, and the rerate
thresholds decide whether a quantity change reprices.  Changing any
of them after submitted/certified claims or recorded payments
relabels that history, so they need the same explicit
confirm_settings_history_change decision as the money settings.
"""

import json
import unittest
from decimal import Decimal

from claimward.domain import to_jsonable
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

D = Decimal
HUGE = "99999999999999999999"


def make_contract(store, name):
    return store.create_contract(
        {
            "name": name,
            "currency": "EGP",
            "country": "مصر",
            "rule_set": "spd-small-works",
            "contract_amount": "300000",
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
            "rounding_rule": "line_half_up_2",
            "rerate_mode": "adjustment_decision",
            "rerate_qty_threshold_pct": "25",
            "rerate_value_threshold_pct": "1",
            "fiscal_year_start_month": 7,
        }
    )


def add_certified(store, cid):
    # Hand figures: gross 70000, retention 5% = 3500, advance
    # recovery 7000, net 59500.
    summary = {
        "gross_cum": D("70000"),
        "gross_current": D("70000"),
        "retention_held_cum": D("3500"),
        "retention_released_cum": D(0),
        "advance_recovered_cum": D("7000"),
        "advance_balance": D("23000"),
        "ld_deducted_cum": D(0),
        "net_current": D("59500"),
        "net_paid_cum": D("59500"),
    }
    cur = store.conn.execute(
        "INSERT INTO claims (contract_id, number, period_from,"
        " period_to, status, certified_snapshot_json, certificate_date)"
        " VALUES (?, 1, '2027-01-01', '2027-01-31', 'certified', ?,"
        " '2027-02-10')",
        (cid, json.dumps(to_jsonable({"lines": [], "summary": summary}))),
    )
    store.conn.commit()
    return cur.lastrowid


class HugeAllocFieldTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        form = {k: list(v) for k, v in CONTRACT_FORM.items()}
        form["csrf_token"] = [self.app.csrf_token]
        status, _, _, headers = self.app.handle("POST", "/contracts", form)
        self.assertEqual(status, 303)
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        self.claim_id = add_certified(self.store, self.cid)

    def tearDown(self):
        self.store.close()

    def post_payment(self, **fields):
        form = {
            "reference": ["PAY624"],
            "date_paid": ["2027-03-01"],
            "amount": ["59500"],
            "csrf_token": [self.app.csrf_token],
        }
        form.update({k: [v] for k, v in fields.items()})
        status, _, payload, _ = self.app.handle("POST", f"/contracts/{self.cid}/payments", form)
        return status, payload.decode("utf-8")

    def test_huge_alloc_id_refused_by_name_nothing_saved(self):
        status, text = self.post_payment(**{f"alloc_{HUGE}": "59500"})
        self.assertEqual(status, 400, text)
        self.assertIn(f"alloc_{HUGE}", text)
        self.assertIn("does not exist", text)
        self.assertIn("nothing was saved", text)
        self.assertEqual(self.store.list_payments(self.cid), [])

    def test_blank_huge_alloc_field_stays_harmless(self):
        status, text = self.post_payment(**{f"alloc_{self.claim_id}": "59500", f"alloc_{HUGE}": ""})
        self.assertEqual(status, 303, text)
        payments = self.store.list_payments(self.cid)
        self.assertEqual(len(payments), 1)
        self.assertEqual(payments[0]["amount"], "59500")


class HistorySettingsCompletenessTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.cid = make_contract(self.store, "Alloc624 history")
        self.other_cid = make_contract(self.store, "Alloc624 no history")
        claim_id = add_certified(self.store, self.cid)
        self.store.record_payment(self.cid, "PAY624", "2027-03-01", D("59500"), [(claim_id, D("59500"))])

    def tearDown(self):
        self.store.close()

    def test_each_relabeling_setting_needs_confirm_after_history(self):
        attacks = [
            ("fiscal_year_start_month", 1),
            ("rule_set", "other"),
            ("rerate_mode", "no_adjustment"),
            ("rerate_qty_threshold_pct", "99"),
            ("rerate_value_threshold_pct", "9"),
        ]
        for field, value in attacks:
            before = self.store.get_contract(self.cid)[field]
            with self.assertRaises(ValueError) as ctx:
                self.store.update_contract_settings(self.cid, {field: value})
            msg = str(ctx.exception)
            for named in (field, str(value), "confirm_settings_history_change", "Nothing was saved"):
                self.assertIn(named, msg)
            self.assertEqual(self.store.get_contract(self.cid)[field], before)

    def test_all_named_at_once_and_confirm_saves(self):
        fields = {"fiscal_year_start_month": 1, "rule_set": "other", "rerate_qty_threshold_pct": "99"}
        with self.assertRaises(ValueError) as ctx:
            self.store.update_contract_settings(self.cid, fields)
        msg = str(ctx.exception)
        for field in fields:
            self.assertIn(field, msg)
        contract = self.store.get_contract(self.cid)
        self.assertEqual(contract["fiscal_year_start_month"], 7)
        self.assertEqual(contract["rule_set"], "spd-small-works")
        self.store.update_contract_settings(self.cid, dict(fields, confirm_settings_history_change="1"))
        contract = self.store.get_contract(self.cid)
        self.assertEqual(contract["fiscal_year_start_month"], 1)
        self.assertEqual(contract["rule_set"], "other")
        self.assertEqual(contract["rerate_qty_threshold_pct"], "99")

    def test_unchanged_and_no_history_need_no_confirm(self):
        self.store.update_contract_settings(
            self.cid,
            {"fiscal_year_start_month": 7, "rule_set": "spd-small-works", "rerate_qty_threshold_pct": D("25.00")},
        )
        self.store.update_contract_settings(
            self.other_cid, {"fiscal_year_start_month": 1, "rule_set": "other", "rerate_qty_threshold_pct": "99"}
        )
        contract = self.store.get_contract(self.other_cid)
        self.assertEqual(contract["fiscal_year_start_month"], 1)
        self.assertEqual(contract["rule_set"], "other")

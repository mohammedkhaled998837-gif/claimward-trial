"""Money-bearing contract settings after certified/paid history.

Certified claims and recorded payments are frozen figures computed
from the contract amount, completion date, retention, advance and
delay-damages settings.  Changing any of those afterwards relabels
that history (the portfolio prints the settings amount as the
original contract value), so the correction stays possible from the
screen only as an explicit named decision, like the currency guard.
Without it nothing is saved; before any history, and for unchanged
values, correction is ordinary.
"""

import json
import unittest
from decimal import Decimal

from claimward.domain import to_jsonable
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

D = Decimal


def make_contract(store, name):
    return store.create_contract(
        {
            "name": name,
            "currency": "EGP",
            "country": "مصر",
            "rule_set": "spd-small-works",
            "contract_amount": "100000",
            "retention_pct": "10",
            "retention_release_mode": "half_at_completion",
            "advance_kind": "percent",
            "advance_value": "0",
            "advance_recovery_method": "percent_of_gross",
            "advance_recovery_value": "0",
            "ld_rate_kind": "none",
            "ld_rate_value": "0",
            "ld_cap_kind": "none",
            "ld_cap_value": "0",
            "ld_cap_basis": "original",
            "rounding_rule": "line_half_up_2",
            "fiscal_year_start_month": 7,
        }
    )


def add_certified(store, cid, number, cert_date, summary):
    summary = dict(
        summary, retention_released_cum=D(0), advance_recovered_cum=D(0), advance_balance=D(0), ld_deducted_cum=D(0)
    )
    cur = store.conn.execute(
        "INSERT INTO claims (contract_id, number, period_from,"
        " period_to, status, certified_snapshot_json, certificate_date)"
        " VALUES (?,?, '2027-01-01', '2027-01-31', 'certified', ?, ?)",
        (cid, number, json.dumps(to_jsonable({"lines": [], "summary": summary})), cert_date),
    )
    store.conn.commit()
    return cur.lastrowid


class SettingsHistoryStoreTest(unittest.TestCase):
    # Hand figures: gross 70000/30000, retention 10%, nets
    # 63000/27000, one payment of 50000 split 35000 + 15000.
    def setUp(self):
        self.store = Store(":memory:")
        self.cid = make_contract(self.store, "Settings history")
        self.other_cid = make_contract(self.store, "No history")
        self.cl1 = add_certified(
            self.store,
            self.cid,
            1,
            "2027-01-10",
            {
                "gross_cum": D("70000"),
                "gross_current": D("70000"),
                "retention_held_cum": D("7000"),
                "net_current": D("63000"),
                "net_paid_cum": D("63000"),
            },
        )
        self.cl2 = add_certified(
            self.store,
            self.cid,
            2,
            "2027-02-10",
            {
                "gross_cum": D("100000"),
                "gross_current": D("30000"),
                "retention_held_cum": D("10000"),
                "net_current": D("27000"),
                "net_paid_cum": D("90000"),
            },
        )
        self.store.record_payment(
            self.cid, "PAY-1", "2027-03-01", D("50000"), [(self.cl1, D("35000")), (self.cl2, D("15000"))]
        )

    def tearDown(self):
        self.store.close()

    def test_each_money_setting_needs_confirm_after_history(self):
        attacks = [
            ("contract_amount", "999540"),
            ("completion_date", "2099-01-01"),
            ("retention_pct", "50"),
            ("advance_value", "90"),
            ("ld_rate_value", "77777"),
        ]
        for field, value in attacks:
            with self.assertRaises(ValueError) as ctx:
                self.store.update_contract_settings(self.cid, {field: value})
            msg = str(ctx.exception)
            for named in (
                field,
                value,
                "2 submitted/certified",
                "1 recorded payment",
                "confirm_settings_history_change",
                "Nothing was saved",
            ):
                self.assertIn(named, msg)
            self.assertNotEqual(str(self.store.get_contract(self.cid)[field]), value)

    def test_all_changes_named_at_once_and_confirm_saves(self):
        fields = {
            "contract_amount": "999540",
            "completion_date": "2099-01-01",
            "retention_pct": "50",
            "advance_value": "90",
            "ld_rate_kind": "amount_per_day",
            "ld_rate_value": "77777",
        }
        with self.assertRaises(ValueError) as ctx:
            self.store.update_contract_settings(self.cid, fields)
        msg = str(ctx.exception)
        for field in fields:
            self.assertIn(field, msg)
        contract = self.store.get_contract(self.cid)
        self.assertEqual(contract["contract_amount"], "100000")
        self.assertEqual(contract["retention_pct"], "10")
        self.store.update_contract_settings(self.cid, dict(fields, confirm_settings_history_change="1"))
        contract = self.store.get_contract(self.cid)
        self.assertEqual(contract["contract_amount"], "999540")
        self.assertEqual(contract["retention_pct"], "50")
        self.assertEqual(contract["completion_date"], "2099-01-01")

    def test_unchanged_values_and_names_need_no_confirm(self):
        # Same value in another spelling is not a change.
        self.store.update_contract_settings(self.cid, {"retention_pct": D("10.00"), "contract_amount": D("100000.00")})
        self.store.update_contract_settings(self.cid, {"name": "Payalloc renamed 540"})
        self.assertEqual(self.store.get_contract(self.cid)["name"], "Payalloc renamed 540")

    def test_no_history_no_confirm_needed(self):
        self.store.update_contract_settings(self.other_cid, {"contract_amount": "999540", "retention_pct": "50"})
        contract = self.store.get_contract(self.other_cid)
        self.assertEqual(contract["contract_amount"], "999540")
        self.assertEqual(contract["retention_pct"], "50")


class SettingsHistoryScreenTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        form = dict(CONTRACT_FORM)
        form["csrf_token"] = [self.app.csrf_token]
        status, _, _, headers = self.app.handle("POST", "/contracts", form)
        self.assertEqual(status, 303)
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        summary = {
            "gross_cum": D("70000"),
            "gross_current": D("70000"),
            "retention_held_cum": D("3500"),
            "retention_released_cum": D(0),
            "advance_recovered_cum": D(0),
            "advance_balance": D(0),
            "ld_deducted_cum": D(0),
            "net_current": D("66500"),
            "net_paid_cum": D("66500"),
        }
        cur = self.store.conn.execute(
            "INSERT INTO claims (contract_id, number, period_from,"
            " period_to, status, certified_snapshot_json,"
            " certificate_date) VALUES (?, 1, '2027-01-01',"
            " '2027-01-31', 'certified', ?, '2027-02-10')",
            (self.cid, json.dumps(to_jsonable({"lines": [], "summary": summary}))),
        )
        self.store.conn.commit()
        self.store.record_payment(self.cid, "PAY540", "2027-03-01", D("66500"), [(cur.lastrowid, D("66500"))])

    def tearDown(self):
        self.store.close()

    def post_settings(self, **overrides):
        form = {k: list(v) for k, v in CONTRACT_FORM.items()}
        form.update({k: [v] for k, v in overrides.items()})
        form["csrf_token"] = [self.app.csrf_token]
        status, _, payload, _ = self.app.handle("POST", f"/contracts/{self.cid}/settings", form)
        return status, payload.decode("utf-8")

    def test_screen_offers_unchecked_confirm_and_enforces_it(self):
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/settings")
        self.assertEqual(status, 200)
        text = payload.decode("utf-8")
        self.assertIn("name='confirm_settings_history_change'", text)
        self.assertNotIn("name='confirm_settings_history_change' value='1' checked", text)
        status, text = self.post_settings(contract_amount="999540")
        self.assertEqual(status, 400, text)
        for named in ("contract_amount", "300000", "999540", "confirm_settings_history_change"):
            self.assertIn(named, text)
        self.assertEqual(self.store.get_contract(self.cid)["contract_amount"], "300000")
        status, text = self.post_settings(contract_amount="999540", confirm_settings_history_change="1")
        self.assertEqual(status, 200, text)
        self.assertEqual(self.store.get_contract(self.cid)["contract_amount"], "999540")
        audit = self.store.list_audit(self.cid)
        details = " ".join(row["details"] or "" for row in audit)
        self.assertIn("contract_amount 300000 -> 999540", details)
        self.assertIn("confirm_settings_history_change", details)

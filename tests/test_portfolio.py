"""Multi-contract portfolio/workload: fixture exact (EGP overdue 223750)."""

import csv
import json
import unittest
from decimal import Decimal
from pathlib import Path

from claimward.domain import to_jsonable
from claimward.store import Store
from claimward.web import App

FIX = Path(__file__).parent.parent / "fixtures" / "multi-contract"
D = Decimal


def rows(name):
    with open(FIX / name, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


class PortfolioTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        self.contracts = {}
        self.claims = {}
        for c in rows("contracts.csv"):
            cid = self.store.create_contract(
                {
                    "name": c["name_en"],
                    "owner": c["owner"],
                    "consultant": c["consultant"],
                    "project": "",
                    "currency": c["currency"],
                    "country": "مصر" if c["currency"] == "EGP" else "United States",
                    "rule_set": c["rule_set"],
                    "contract_amount": c["original_amount"],
                    "retention_pct": c["retention_pct"],
                    "retention_release_mode": "half_completion_half_defects",
                    "advance_kind": "percent",
                    "advance_value": c["advance_pct"],
                    "advance_recovery_method": "percent_of_gross",
                    "advance_recovery_value": "10",
                    "ld_rate_kind": "amount",
                    "ld_rate_value": "0",
                    "ld_cap_kind": "amount",
                    "ld_cap_value": "0",
                    "ld_cap_basis": "original",
                    "completion_date": "",
                    "rounding_rule": "line_half_up_2",
                    "contract_number": c["contract_code"],
                    "contractor": "",
                    "contractor_address": "",
                    "payee": "",
                    "contact": "",
                    "defects_liability_months": "12",
                    "payment_due_days": c["payment_due_days"],
                    "rerate_mode": "no_adjustment",
                    "engineer": c["engineer"],
                    "fiscal_year_start_month": int(c["fiscal_year_start_month"]),
                }
            )
            self.contracts[c["contract_code"]] = cid
            if D(c["approved_vo_amount"]):
                vo = self.store.create_variation(
                    cid,
                    "VO-01",
                    "approved",
                    True,
                    "2026-01-01",
                    "ref",
                    [
                        {
                            "code": "VO1",
                            "description": "vo",
                            "unit": "lot",
                            "qty_delta": "1",
                            "rate": c["approved_vo_amount"],
                        }
                    ],
                )
                self.store.apply_variation(vo)
        cum = {}
        for r in rows("claims.csv"):
            code = r["contract_code"]
            s = cum.setdefault(code, dict(gross=D(0), held=D(0), adv=D(0), ld=D(0), net=D(0)))
            s["gross"] += D(r["certified_gross_period"])
            s["held"] += D(r["retention_withheld_period"]) - D(r["retention_released_period"])
            s["adv"] += D(r["advance_recovered_period"])
            s["ld"] += D(r["delay_damages_period"])
            s["net"] += D(r["net_payable_period"])
            contract = self.store.get_contract(self.contracts[code])
            adv_total = D(contract["contract_amount"]) * D("0.10")
            summary = {
                "gross_cum": s["gross"],
                "gross_current": D(r["certified_gross_period"]),
                "retention_held_cum": s["held"],
                "retention_released_cum": D(0),
                "advance_recovered_cum": s["adv"],
                "advance_balance": adv_total - s["adv"],
                "ld_deducted_cum": s["ld"],
                "net_current": D(r["net_payable_period"]),
                "net_paid_cum": s["net"],
            }
            cur = self.store.conn.execute(
                "INSERT INTO claims (contract_id, number, period_from,"
                " period_to, is_final, status, certified_snapshot_json,"
                " certificate_date, completion_certificate_date)"
                " VALUES (?,?,?,?,?,'certified',?,?,?)",
                (
                    self.contracts[code],
                    int(r["claim_no"]),
                    "2026-01-01",
                    r["certificate_date"],
                    1 if r["kind"] == "final" else 0,
                    json.dumps(to_jsonable({"lines": [], "summary": summary})),
                    r["certificate_date"],
                    "2027-02-28" if r["kind"] == "final" else "",
                ),
            )
            self.claims[(code, int(r["claim_no"]))] = cur.lastrowid
        self.store.conn.commit()
        for o in rows("open-claims.csv"):
            if o["status"] == "none":
                continue
            status = "submitted" if o["status"] == "awaiting_certification" else "draft"
            snap = json.dumps(to_jsonable({"lines": [], "summary": {"gross_current": D(o["claimed_gross"])}}))
            self.store.conn.execute(
                "INSERT INTO claims (contract_id, number, period_from,"
                " period_to, status, snapshot_json, submitted_date)"
                " VALUES (?,?,?,?,?,?,?)",
                (
                    self.contracts[o["contract_code"]],
                    int(o["claim_no"]),
                    "2027-04-01",
                    "2027-04-30",
                    status,
                    snap,
                    o["submitted_date"],
                ),
            )
        self.store.conn.commit()
        allocs = {}
        for a in rows("payment-allocations.csv"):
            allocs.setdefault((a["contract_code"], a["payment_ref"]), []).append(
                (self.claims[(a["contract_code"], int(a["claim_no"]))], D(a["allocated_amount"]))
            )
        for p in rows("payments.csv"):
            date = p["date_paid"]
            if "/" in date:
                dd, mm, yy = date.split("/")
                date = f"{yy}-{mm}-{dd}"
            self.store.record_payment(
                self.contracts[p["contract_code"]],
                p["payment_ref"],
                date,
                D(p["amount"]),
                allocs[(p["contract_code"], p["payment_ref"])],
            )

    def tearDown(self):
        self.store.close()

    def get(self, path):
        status, _, payload, _ = self.app.handle("GET", path)
        return status, payload.decode("utf-8")

    def test_portfolio_fixture_exact(self):
        status, text = self.get("/portfolio?as_of=2027-05-15")
        self.assertEqual(status, 200, text)
        for figure in (
            "2,120,000.00",
            "150,000.00",
            "700,000.00",
            "873,750.00",
            "73,750.00",
            "223,750.00",
            "76.19",
            "90.48",
            "180,000.00",
        ):
            self.assertIn(figure, text)
        self.assertNotIn("3,693,750", text)  # no EGP+USD total
        status, csv_text = self.get("/portfolio.csv?as_of=2027-05-15")
        self.assertEqual(status, 200)
        self.assertIn("223750.00", csv_text)
        self.assertNotIn("3693750", csv_text)

    def test_empty_as_of_asks(self):
        status, text = self.get("/portfolio")
        self.assertEqual(status, 200)
        self.assertNotIn("223,750.00", text)

    def test_tranche_boundary(self):
        data = self.store.portfolio("2027-04-01")
        a = next(r for r in data["contracts"] if r["contract"]["name"] == "Nile School")
        tranche = next(t for t in a["tranches"] if t["claim_number"] == 3)
        self.assertEqual(tranche["days_overdue"], 0)
        data = self.store.portfolio("2027-04-02")
        a = next(r for r in data["contracts"] if r["contract"]["name"] == "Nile School")
        tranche = next(t for t in a["tranches"] if t["claim_number"] == 3)
        self.assertEqual(tranche["days_overdue"], 1)

    def test_payment_refusals_nothing_saved(self):
        cid = self.contracts["A"]
        before = len(self.store.list_payments(cid))
        bad = [
            ("PAY-A-01", "2027-05-01", D("1"), [(self.claims[("A", 3)], D("1"))]),  # duplicate ref
            ("PAY-X", "2027-05-01", D("10"), [(self.claims[("A", 3)], D("9"))]),  # alloc != amount
            ("PAY-Y", "2027-05-01", D("999999"), [(self.claims[("A", 3)], D("999999"))]),  # over claim net
            ("PAY-Z", "2027-05-01", D("1"), [(self.claims[("B", 1)], D("1"))]),  # other contract
            ("PAY-W", "2027-05-01", D("0"), []),  # zero
            ("", "2027-05-01", D("1"), [(self.claims[("A", 3)], D("1"))]),  # empty ref
        ]
        for ref, date, amount, alloc in bad:
            with self.assertRaises(ValueError, msg=ref):
                self.store.record_payment(cid, ref, date, amount, alloc)
        self.assertEqual(len(self.store.list_payments(cid)), before)

    def test_reverse_and_correct_allocation(self):
        cid = self.contracts["A"]
        pid = self.store.record_payment(
            cid, "PAY-NEW", "2027-05-10", D("150000"), [(self.claims[("A", 3)], D("150000"))]
        )
        data = self.store.portfolio("2027-05-15")
        a = next(r for r in data["contracts"] if r["contract"]["name"] == "Nile School")
        self.assertEqual(a["overdue"], D("0"))
        self.store.reverse_payment(pid, "wrong account", "2027-05-12")
        data = self.store.portfolio("2027-05-15")
        a = next(r for r in data["contracts"] if r["contract"]["name"] == "Nile School")
        self.assertEqual(a["overdue"], D("150000"))
        with self.assertRaises(ValueError):
            self.store.reverse_payment(pid, "again", "2027-05-12")

    def test_workload(self):
        status, text = self.get("/workload?as_of=2027-05-15")
        self.assertEqual(status, 200, text)
        self.assertIn("Sara Adel", text)
        self.assertIn("Omar Fathy", text)
        data = self.store.workload("2027-05-15")
        sara = next(r for r in data if r["name"] == "Sara Adel" and r["role"] == "engineer")
        self.assertEqual(sara["contracts_carried"], 2)
        self.assertEqual(sara["awaiting_certification"], 1)
        self.assertEqual(sara["oldest_waiting_days"], 14)
        self.assertEqual(sara["overdue_tranches_owned"], 2)


class ContractOptionalSettingsTest(unittest.TestCase):
    def test_omitted_price_settings_are_not_recorded_not_null(self):
        # A contract created before/without the price-adjustment settings
        # (as in the multi-contract fixture) must store the schema's
        # "not recorded" values, not crash on NOT NULL and not guess a
        # basis: '' means nothing was adjusted (see domain).
        store = Store(":memory:")
        try:
            cid = store.create_contract(
                {
                    "name": "No price settings",
                    "currency": "EGP",
                    "country": "مصر",
                    "rule_set": "spd-small-works",
                    "contract_amount": "1000",
                    "retention_pct": "5",
                    "retention_release_mode": "half_completion_half_defects",
                    "advance_kind": "percent",
                    "advance_value": "10",
                    "advance_recovery_method": "percent_of_gross",
                    "advance_recovery_value": "10",
                    "ld_rate_kind": "amount",
                    "ld_rate_value": "0",
                    "ld_cap_kind": "amount",
                    "ld_cap_value": "0",
                    "ld_cap_basis": "original",
                    "rounding_rule": "line_half_up_2",
                    "fiscal_year_start_month": 7,
                }
            )
            contract = store.get_contract(cid)
            self.assertEqual(contract["price_adjustment_basis"], "")
            self.assertEqual(contract["price_inputs_json"], "[]")
            self.assertEqual(contract["price_retention_base"], "")
            self.assertEqual(contract["interest_enabled"], "")
            self.assertEqual(contract["interest_day_count"], "")
        finally:
            store.close()


if __name__ == "__main__":
    unittest.main()

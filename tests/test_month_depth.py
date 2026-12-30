"""A hand-computed year driven through the web routes —
12 consecutive claims, returned claim 6 reworked, people changing,
parallel FAR contract, quarterly/annual report reconciling to the
listed certified claims.  Figures must match the hand calculation
exactly; if they do not, the program is fixed, never this test."""

import json
import unittest
from decimal import Decimal

from claimward.domain import from_jsonable
from claimward.store import Store
from claimward.web import App

D = Decimal

BOQ = (
    b"code,description,unit,qty,rate\n"
    b"A1,Earthworks,m3,1000,100\n"
    b"A2,Concrete,m3,500,1000\n"
    b"A3,Steel,t,100,5000\n"
    b"A4,Finishes,m2,1000,100\n"
)

CONTRACT_A = {
    "name": ["Year Contract A"],
    "project": ["School"],
    "owner": ["Owner"],
    "consultant": ["Nile Consulting"],
    "engineer": ["Sara Adel"],
    "currency": ["EGP"],
    "country": ["مصر"],
    "rule_set": ["World Bank SPD Small Works (September 2025)"],
    "contract_amount": ["1200000"],
    "completion_date": ["2027-08-31"],
    "retention_pct": ["5"],
    "retention_release_mode": ["half_at_completion"],
    "advance_kind": ["percent"],
    "advance_value": ["10"],
    "advance_recovery_method": ["percent_of_gross"],
    "advance_recovery_value": ["10"],
    "ld_rate_kind": ["amount_per_day"],
    "ld_rate_value": ["1000"],
    "ld_cap_kind": ["percent"],
    "ld_cap_value": ["5"],
    "ld_cap_basis": ["original"],
    "rounding_rule": ["line_half_up_2"],
    "defects_liability_months": ["6"],
    "payment_due_days": ["28"],
    "rerate_mode": ["adjustment_decision"],
    "rerate_qty_threshold_pct": ["25"],
    "rerate_value_threshold_pct": ["1"],
    "fiscal_year_start_month": ["7"],
}

CONTRACT_B = {
    "name": ["FAR Contract B"],
    "project": ["Depot"],
    "owner": ["Owner B"],
    "consultant": ["USACE District"],
    "engineer": ["John Reed"],
    "currency": ["USD"],
    "country": ["United States"],
    "rule_set": ["FAR construction clauses (52.232-5 / 52.232-27)"],
    "contract_amount": ["1200000"],
    "completion_date": ["2027-12-31"],
    "retention_pct": ["10"],
    "retention_release_mode": ["full_at_final"],
    "advance_kind": ["none"],
    "advance_value": [""],
    "advance_recovery_method": ["manual"],
    "advance_recovery_value": [""],
    "ld_rate_kind": ["none"],
    "ld_rate_value": [""],
    "ld_cap_kind": ["none"],
    "ld_cap_value": [""],
    "ld_cap_basis": ["original"],
    "rounding_rule": ["total_half_up_0"],
    "defects_liability_months": ["0"],
    "payment_due_days": ["14"],
    "rerate_mode": ["no_adjustment"],
    "rerate_qty_threshold_pct": [""],
    "rerate_value_threshold_pct": [""],
    "fiscal_year_start_month": ["1"],
}

# current quantities per claim, hand-computed year
YEAR = [
    {"A1": 150, "A2": 50, "A3": 10, "A4": 0},
    {"A1": 150, "A2": 50, "A3": 10, "A4": 0},
    {"A1": 150, "A2": 50, "A3": 10, "A4": 0, "A5": 50},
    {"A1": 150, "A2": 50, "A3": 10, "A4": 0, "A5": 50},
    {"A1": 150, "A2": 50, "A3": 10, "A4": 125, "A5": 50},
    {"A1": 150, "A2": 50, "A3": 10, "A4": 150, "A5": 50},  # v1, returned
    {"A1": 150, "A2": 50, "A3": 10, "A4": 125, "A5": 0},
    {"A1": 150, "A2": 50, "A3": 10, "A4": 125, "A5": 0},
    {"A1": 100, "A2": 50, "A3": 10, "A4": 125, "A5": 0, "A6": 50},
    {"A1": 0, "A2": -20, "A3": 10, "A4": 125, "A5": 0, "A6": 50},
    {"A1": 50, "A2": 40, "A3": 0, "A4": 125, "A5": 0, "A6": 0},
    {"A1": 50, "A2": 30, "A3": 0, "A4": 125, "A5": 0, "A6": 0},
]
NETS = [
    "97750",
    "97750",
    "106250",
    "103750",
    "116875",
    "116875",
    "108375",
    "108375",
    "96875",
    "19375",
    "44625",
    "79062.50",
]
DELAY = [0, 0, 0, 0, 0, 0, 0, 0, 20, 50, 80, 122]


def text(response):
    return response[2].decode("utf-8")


class MonthDepthTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def get(self, path):
        return self.app.handle("GET", path)

    def create_contract(self, form):
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, text((status, None, payload, None)))
        return int(headers["Location"].rsplit("/", 1)[1].split("?")[0])

    def import_boq(self, contract_id):
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{contract_id}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303, payload.decode())

    def item_ids(self, contract_id):
        return {i["code"]: i["id"] for i in self.store.list_items(contract_id)}

    def add_vo(self, contract_id, number, approved, line):
        form = {
            "number": [number],
            "title": [number],
            "approved": ["yes" if approved else "no"],
            "approval_date": ["2027-02-10"] if approved else [""],
            "approval_ref": [f"REF-{number}"] if approved else [""],
            "lines": [line],
        }
        status, _, payload, _ = self.post(f"/contracts/{contract_id}/variations", form)
        self.assertEqual(status, 303, payload.decode())

    def approve_vo(self, contract_id, number):
        vo = next(v for v in self.store.list_variations(contract_id) if v["number"] == number)
        status, _, payload, _ = self.post(
            f"/variations/{vo['id']}/approve", {"approval_date": ["2027-08-20"], "approval_ref": [f"REF-{number}"]}
        )
        self.assertEqual(status, 303, payload.decode())

    def create_claim(
        self,
        contract_id,
        month,
        current,
        delay=0,
        final="no",
        engineer="Sara Adel",
        consultant="Nile Consulting",
        extra=None,
        period=None,
    ):
        ids = self.item_ids(contract_id)
        if period is None:
            period = (f"2027-{month:02d}-01", f"2027-{month:02d}-28")
        form = {
            "period_from": [period[0]],
            "period_to": [period[1]],
            "delay_days": [str(delay)],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": [final],
            "prepared_by": [engineer],
            "consultant_name": [consultant],
        }
        for code, item_id in ids.items():
            form[f"current_{item_id}"] = [str(current.get(code, 0))]
        form.update(extra or {})
        status, _, payload, headers = self.post(f"/contracts/{contract_id}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1].split("?")[0])

    def submit_certify(self, claim_id, month, deduction=None):
        status, _, payload, _ = self.post(f"/claims/{claim_id}/submit", {"submitted_date": [f"2027-{month:02d}-28"]})
        self.assertEqual(status, 303, payload.decode())
        if deduction:
            status, _, payload, _ = self.post(
                f"/claims/{claim_id}/deductions",
                {
                    "item_id": [""],
                    "qty_deducted": ["0"],
                    "amount_deducted": [deduction],
                    "reason": ["Damaged finishes to be redone"],
                },
            )
            self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", {"certificate_date": [f"2027-{month:02d}-28"]})
        self.assertEqual(status, 303, payload.decode())

    def certified_summary(self, claim_id):
        claim = self.store.get_claim(claim_id)
        snapshot = from_jsonable(json.loads(claim["certified_snapshot_json"]))
        return snapshot["summary"]

    def test_fiscal_year_setting_is_asked_not_assumed(self):
        form = dict(CONTRACT_A)
        del form["fiscal_year_start_month"]
        status, _, payload, _ = self.post("/contracts", form)
        self.assertEqual(status, 400)
        self.assertIn("fiscal", payload.decode().lower())
        self.assertEqual(self.store.list_contracts(), [])

    def test_return_needs_date_and_reason_and_can_be_undone(self):
        contract_id = self.create_contract(CONTRACT_A)
        self.import_boq(contract_id)
        claim = self.create_claim(contract_id, 1, YEAR[0])
        self.post(f"/claims/{claim}/submit", {"submitted_date": ["2027-01-28"]})
        status, _, payload, _ = self.post(f"/claims/{claim}/return", {"return_date": [""], "return_reason": [""]})
        self.assertEqual(status, 400)
        self.assertEqual(self.store.get_claim(claim)["status"], "submitted")
        status, _, payload, _ = self.post(
            f"/claims/{claim}/return", {"return_date": ["2027-02-03"], "return_reason": ["Measurement sheets rejected"]}
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.get_claim(claim)["status"], "returned")
        # Undo the return: back to submitted, correction in the record.
        status, _, payload, _ = self.post(f"/claims/{claim}/undo-return")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.get_claim(claim)["status"], "submitted")

    def test_year_sequence_parallel_contract_and_report(self):
        a = self.create_contract(CONTRACT_A)
        b = self.create_contract(CONTRACT_B)
        # Same BOQ file bytes into both contracts: isolation, not a
        # duplicate-file rejection across contracts.
        self.import_boq(a)
        self.import_boq(b)
        # Same VO number on both contracts.
        self.add_vo(b, "VO-01", True, "A5, Waterproofing, m2, 200, 200")

        # Parallel FAR claims Jan-Mar.
        b_claims = []
        for month, current in ((1, {"A1": "10.005"}), (2, {"A1": 10}), (3, {"A5": 10})):
            claim = self.create_claim(b, month, current, engineer="John Reed", consultant="USACE District")
            self.submit_certify(claim, month)
            b_claims.append(claim)
        self.assertEqual([self.store.get_claim(c)["number"] for c in b_claims], [1, 2, 3])
        self.assertEqual([self.certified_summary(c)["net_current"] for c in b_claims], [D("901"), D("900"), D("1800")])

        claim_ids = []
        for month in range(1, 13):
            if month == 3:
                self.add_vo(a, "VO-01", True, "A5, Waterproofing, m2, 200, 200")
            if month == 5:
                self.add_vo(a, "VO-02", False, "A7, Extra, item, 10, 9999")
            if month == 8:
                self.add_vo(a, "VO-03", False, "A6, External works, m2, 100, 300")
                # Unapproved VO-03 has no claimable line and is out of
                # the revised value; the draft expectation is corrected.
                self.assertNotIn("A6", self.item_ids(a))
                contract = self.store.get_contract(a)
                self.assertEqual(self.store.revised_contract_value(contract), D("1240000"))
            if month == 9:
                self.approve_vo(a, "VO-03")
            engineer = "Sara Adel" if month <= 6 else "Omar Fathy"
            consultant = "Nile Consulting" if month <= 4 else "Delta Review"
            extra = {}
            if month == 10:
                extra["correction_reason"] = ["Concrete quantity double-counted in claim 9; reduced under GCC 44.6"]
            if month == 12:
                extra["completion_certificate_date"] = ["2027-12-31"]
            claim = self.create_claim(
                a,
                month,
                YEAR[month - 1],
                delay=DELAY[month - 1],
                final="yes" if month == 12 else "no",
                engineer=engineer,
                consultant=consultant,
                extra=extra,
            )
            if month == 6:
                # Returned, reworked as version 2, resubmitted.
                self.post(f"/claims/{claim}/submit", {"submitted_date": ["2027-06-28"]})
                status, _, payload, _ = self.post(
                    f"/claims/{claim}/return",
                    {"return_date": ["2027-07-03"], "return_reason": ["Measurement sheets for two items rejected"]},
                )
                self.assertEqual(status, 303, payload.decode())
                returned = self.store.get_claim(claim)
                self.assertEqual(returned["status"], "returned")
                claimed = from_jsonable(json.loads(returned["snapshot_json"]))
                self.assertEqual(claimed["summary"]["gross_current"], D("140000"))
                status, _, payload, headers = self.post(f"/claims/{claim}/rework")
                self.assertEqual(status, 303, payload.decode())
                rework = int(headers["Location"].rsplit("/", 1)[1].split("?")[0])
                # Undoing the return is refused while a rework exists.
                status, _, _, _ = self.post(f"/claims/{claim}/undo-return")
                self.assertEqual(status, 400)
                ids = self.item_ids(a)
                form = {
                    "delay_days": ["0"],
                    "retention_release": ["0"],
                    "advance_recovery": ["0"],
                    "is_final": ["no"],
                    "prepared_by": ["Sara Adel"],
                    "consultant_name": ["Delta Review"],
                }
                for code, qty in (("A1", 150), ("A2", 50), ("A3", 10), ("A4", 125), ("A5", 50)):
                    form[f"current_{ids[code]}"] = [str(qty)]
                status, _, payload, _ = self.post(f"/claims/{rework}/quantities", form)
                self.assertEqual(status, 303, payload.decode())
                self.submit_certify(rework, 6)
                claim_ids.append(rework)
                # Returned version still readable, unchanged.
                page = text(self.get(f"/claims/{claim}/claimed"))
                self.assertIn("140,000.00", page)
                self.assertIn("Measurement sheets for two items rejected", text(self.get(f"/claims/{claim}")))
                continue
            self.submit_certify(claim, month, deduction="2500" if month == 4 else None)
            claim_ids.append(claim)
            if month == 8:
                snapshot = from_jsonable(json.loads(self.store.get_claim(claim)["certified_snapshot_json"]))
                line = next(line for line in snapshot["lines"] if line["code"] == "A1")
                self.assertFalse(line["gcc41_flag"])
            if month == 9:
                snapshot = from_jsonable(json.loads(self.store.get_claim(claim)["certified_snapshot_json"]))
                line = next(line for line in snapshot["lines"] if line["code"] == "A1")
                self.assertTrue(line["gcc41_flag"])

        # Every net matches the hand calculation.
        self.assertEqual([self.certified_summary(c)["net_current"] for c in claim_ids], [D(n) for n in NETS])
        final = self.certified_summary(claim_ids[-1])
        self.assertEqual(final["gross_cum"], D("1310000"))
        self.assertEqual(final["retention_held_cum"], D("31562.50"))
        self.assertEqual(final["advance_balance"], D("0"))
        self.assertEqual(final["ld_deducted_cum"], D("60000"))
        self.assertEqual(final["ld_this"], D("0"))
        # Advance finished in claim 10, damages hit cap in claim 11.
        self.assertEqual(self.certified_summary(claim_ids[9])["advance_recovery"], D("5250"))
        self.assertEqual(self.certified_summary(claim_ids[10])["ld_this"], D("10000"))

        # Retention release after the defects period.
        release = self.create_claim(
            a,
            7,
            {},
            delay=122,
            final="retention_release",
            engineer="Omar Fathy",
            consultant="Delta Review",
            period=("2028-07-01", "2028-07-31"),
        )
        self.post(f"/claims/{release}/submit", {"submitted_date": ["2028-07-15"], "confirm_no_work": ["1"]})
        status, _, payload, _ = self.post(f"/claims/{release}/certify", {"certificate_date": ["2028-07-20"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.certified_summary(release)["net_current"], D("31562.50"))

        # Names frozen per claim even after contract names change.
        page1 = text(self.get(f"/claims/{claim_ids[0]}"))
        self.assertIn("Sara Adel", page1)
        self.assertIn("Nile Consulting", page1)
        page7 = text(self.get(f"/claims/{claim_ids[6]}"))
        self.assertIn("Omar Fathy", page7)
        self.assertIn("Delta Review", page7)
        settings = dict(CONTRACT_A, engineer=["New Engineer"], consultant=["New Consultant"])
        status, _, payload, _ = self.post(f"/contracts/{a}/settings", settings)
        self.assertEqual(status, 200, payload.decode())
        page1_after = text(self.get(f"/claims/{claim_ids[0]}"))
        self.assertIn("Sara Adel", page1_after)
        self.assertNotIn("New Engineer", page1_after)

        # Quarterly / annual report reconciles to listed claims.
        report = text(self.get("/report?fy=2026&period=q3"))
        self.assertIn("355,000.00", report)
        self.assertIn("301,750.00", report)
        report = text(self.get("/report?fy=2026&period=q4"))
        self.assertIn("400,000.00", report)
        self.assertIn("2,500.00", report)
        self.assertIn("337,500.00", report)
        self.assertNotIn("140,000.00", report)  # returned v1 excluded
        report = text(self.get("/report?fy=2027&period=annual"))
        self.assertIn("555,000.00", report)
        self.assertIn("456,687.50", report)
        self.assertIn("31,562.50", report)  # retention held
        self.assertIn("60,000.00", report)  # damages to date
        for number in (7, 8, 9, 10, 11, 12):
            self.assertIn(f"Claim {number}</a>", report)
        # Combined report: currencies side by side, never added.
        report = text(self.get("/report?fy=2027&period=q1"))
        self.assertIn("392,500.00", report)  # A FY2027 Q1 EGP
        self.assertIn("4,001", report)  # B FY2027 Q1 USD
        self.assertIn("3,601", report)
        self.assertIn("EGP", report)
        self.assertIn("USD", report)


if __name__ == "__main__":
    unittest.main()

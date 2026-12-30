"""The hand-computed fixture project, driven through the web
routes from the fixture files themselves.  Every headline figure
must match exactly; if it does not, the program is fixed, never the test.
"""

import unittest
from decimal import Decimal
from pathlib import Path

from claimward.store import Store
from claimward.web import App

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
D = Decimal

CONTRACT_FORM = {
    "name": ["Fixture Contract - Small Building Works"],
    "project": [""],
    "owner": [""],
    "consultant": ["Fixture Consultant"],
    "currency": ["EGP"],
    "country": ["مصر"],
    "rule_set": ["World Bank SPD Small Works (September 2025)"],
    "contract_amount": ["5965638.25"],
    "completion_date": ["2027-03-31"],
    "retention_pct": ["5"],
    "retention_release_mode": ["half_at_completion"],
    "advance_kind": ["percent"],
    "advance_value": ["10"],
    "advance_recovery_method": ["percent_of_gross"],
    "advance_recovery_value": ["10"],
    "ld_rate_kind": ["amount_per_day"],
    "ld_rate_value": ["3000"],
    "ld_cap_kind": ["percent"],
    "ld_cap_value": ["10"],
    "ld_cap_basis": ["original"],
    "rounding_rule": ["line_half_up_2"],
    "defects_liability_months": ["12"],
    "payment_due_days": ["28"],
    "rerate_mode": ["adjustment_decision"],
    "rerate_qty_threshold_pct": ["25"],
    "rerate_value_threshold_pct": ["1"],
    "engineer": ["مهندس المكتب الفني"],
    "fiscal_year_start_month": ["7"],
}


class HandCalculationTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        self.token = getattr(self.app, "csrf_token", "")

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        # Browser forms now carry the recorded submission/certificate
        # dates; the test client fills them like the screen does.
        # Chronology guard (dates209): submitted on/after the claim
        # period start, certificate on/after submitted -- so fill from
        # this claim's own period, never a hardcoded date.
        if path.endswith(("/submit", "/certify")):
            claim = self.store.get_claim(int(path.split("/")[2]))
            period_to = claim["period_to"] if claim else "2027-02-01"
            if path.endswith("/submit"):
                form.setdefault("submitted_date", [period_to])
            else:
                submitted = (claim.get("submitted_date") or "") if claim else ""
                form.setdefault("certificate_date", [max(period_to, submitted)])
        if self.token:
            form.setdefault("csrf_token", [self.token])
        return self.app.handle("POST", path, form, files)

    def fixture(self, name):
        return (name, (FIXTURES / name).read_bytes())

    def import_boq(self, contract_id, name):
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": self.fixture(name)}
        )
        self.assertEqual(status, 200, payload.decode("utf-8"))
        text = payload.decode("utf-8")
        self.assertIn("5,965,638.25", text)
        preview_id = text.split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{contract_id}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303, payload.decode("utf-8"))

    def create_claim(self, contract_id, period, delay="0", final="no", extra=None):
        form = {
            "period_from": [period[0]],
            "period_to": [period[1]],
            "delay_days": [delay],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": [final],
        }
        form.update(extra or {})
        status, _, payload, headers = self.post(f"/contracts/{contract_id}/claims", form)
        self.assertEqual(status, 303, payload.decode("utf-8"))
        return int(headers["Location"].rsplit("/", 1)[1])

    def import_measurements(self, claim_id, name):
        status, _, payload, _ = self.post(
            f"/claims/{claim_id}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": self.fixture(name)},
        )
        self.assertEqual(status, 303, payload.decode("utf-8"))

    def certify(self, claim_id):
        status, _, payload, _ = self.post(f"/claims/{claim_id}/submit", {"confirm_no_work": ["1"]})
        self.assertEqual(status, 303, payload.decode("utf-8"))
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify")
        self.assertEqual(status, 303, payload.decode("utf-8"))
        claim = self.store.get_claim(claim_id)
        _, snapshot = self.store.last_certified(claim["contract_id"], before_number=claim["number"] + 1)
        return snapshot["summary"]

    def test_hand_computed_project_exactly(self):
        status, _, payload, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303, payload.decode("utf-8"))
        contract_id = int(headers["Location"].rsplit("/", 1)[1])
        self.import_boq(contract_id, "boq-clean.xlsx")
        self.assertEqual(len(self.store.list_items(contract_id)), 8)

        # Claim 1 — January 2027.
        claim1 = self.create_claim(contract_id, ("2027-01-01", "2027-01-31"))
        self.import_measurements(claim1, "measurements-claim1.csv")
        s = self.certify(claim1)
        self.assertEqual(s["gross_current"], D("1514869.02"))
        self.assertEqual(s["retention_withheld"], D("75743.45"))
        self.assertEqual(s["advance_total"], D("596563.83"))
        self.assertEqual(s["advance_recovery"], D("151486.90"))
        self.assertEqual(s["advance_balance"], D("445076.93"))
        self.assertEqual(s["net_current"], D("1287638.67"))

        # Approved VO-01 from its file.
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/import-variation",
            {"encoding": ["utf-8"]},
            files={"variation_file": self.fixture("variation-order-vo01.csv")},
        )
        self.assertEqual(status, 303, payload.decode("utf-8"))
        contract = self.store.get_contract(contract_id)
        self.assertEqual(self.store.revised_contract_value(contract), D("6134238.25"))

        # Claim 2 — claimed, then consultant deduction, then certified.
        claim2 = self.create_claim(contract_id, ("2027-02-01", "2027-02-28"))
        self.import_measurements(claim2, "measurements-claim2.csv")
        status, *_ = self.post(f"/claims/{claim2}/submit", {"confirm_no_work": ["1"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/claims/{claim2}/deductions",
            {"encoding": ["utf-8"]},
            files={"deductions_file": self.fixture("consultant-deduction-claim2.csv")},
        )
        self.assertEqual(status, 303, payload.decode("utf-8"))
        status, _, payload, _ = self.post(f"/claims/{claim2}/certify")
        self.assertEqual(status, 303, payload.decode("utf-8"))
        _, snapshot = self.store.last_certified(contract_id)
        s = snapshot["summary"]
        # Hand calc, cumulative-rounding rule: cumulative amount per
        # item = round(cumulative qty x rate), current = cumulative
        # minus previous certified. Claim 1 certified cumulative
        # 1,514,869.02 (steel 18.275 x 36,750.25 = 671,610.81875 ->
        # 671,610.82; other lines exact: 53,010 + 5,430 + 228,060 +
        # 556,758.20). Claim 2 certified cumulative by item:
        # 01.01 1,000x85.50=85,500; 01.02 450x45.25=20,362.50;
        # 02.01 120x2,850.75=342,090; 02.02 305.75x4,620.40=
        # 1,412,687.30; 02.03 42.775x36,750.25=1,571,991.94375 ->
        # 1,571,991.94; 03.01 210x1,150.60=241,626; 03.02 certified
        # 1,400x185.35=259,490 (claimed 1,500, deduction 100);
        # 05.01 500x210.75=105,375. Sum = 4,039,122.74, so current
        # = 4,039,122.74 - 1,514,869.02 = 2,524,253.72. Steel
        # current = 1,571,991.94 - 671,610.82 = 900,381.12;
        # rounding this claim's steel alone (24.5 x 36,750.25 =
        # 900,381.125 -> 900,381.13) was the old .73. Net =
        # 2,524,253.72 - 126,212.69 retention (5% = 126,212.686)
        # - 252,425.37 advance (10% = 252,425.372) = 2,145,615.66.
        self.assertEqual(s["gross_current"], D("2524253.72"))
        self.assertEqual(s["gross_cum"], D("4039122.74"))
        self.assertEqual(s["retention_withheld"], D("126212.69"))
        self.assertEqual(s["retention_held_cum"], D("201956.14"))
        self.assertEqual(s["advance_recovery"], D("252425.37"))
        self.assertEqual(s["advance_balance"], D("192651.56"))
        self.assertEqual(s["net_current"], D("2145615.66"))
        plaster = [line for line in snapshot["lines"] if line["code"] == "03.02"][0]
        self.assertEqual(plaster["cum_qty"], D("1400"))

        # Claim 3 — starts from certified plaster 1,400; concrete over BOQ.
        claim3 = self.create_claim(contract_id, ("2027-03-01", "2027-03-31"))
        self.import_measurements(claim3, "measurements-claim3.csv")
        s = self.certify(claim3)
        # Hand calc claim 3 cumulative, round(cumulative qty x
        # rate) per item: 85,500 + 600x45.25=27,150 + 342,090 +
        # 468.5x4,620.40=2,164,657.40 + 65x36,750.25=2,388,766.25
        # + 320x1,150.60=368,192 + 2,350x185.35=435,572.50 +
        # 1,800x95.80=172,440 + 800x210.75=168,600 = 6,152,968.15;
        # current = 6,152,968.15 - 4,039,122.74 = 2,113,845.41
        # (unchanged: both cumulatives moved 0.01).
        self.assertEqual(s["gross_current"], D("2113845.41"))
        self.assertEqual(s["gross_cum"], D("6152968.15"))
        self.assertEqual(s["retention_withheld"], D("105692.27"))
        self.assertEqual(s["retention_held_cum"], D("307648.41"))
        self.assertEqual(s["advance_recovery"], D("192651.56"))
        self.assertEqual(s["advance_balance"], D("0.00"))
        self.assertEqual(s["net_current"], D("1815501.58"))
        _, snapshot = self.store.last_certified(contract_id)
        concrete = [line for line in snapshot["lines"] if line["code"] == "02.02"][0]
        self.assertEqual(concrete["cum_qty"], D("468.5"))
        self.assertEqual(concrete["over_boq_qty"], D("18.5"))

        # Final claim — 9 days late, first half of retention released.
        final = self.create_claim(
            contract_id,
            ("2027-04-01", "2027-04-09"),
            delay="",
            final="yes",
            extra={"completion_certificate_date": ["2027-04-09"]},
        )
        self.import_measurements(final, "measurements-final.csv")
        s = self.certify(final)
        # Hand calc final cumulative: claim-3 cumulative
        # 6,152,968.15 + plaster 50x185.35=9,267.50 (cumulative
        # 2,400x185.35=444,840) + paint 600x95.80=57,480
        # (cumulative 2,400x95.80=229,920) = 6,219,715.65.
        # Net paid cumulative below = claim nets 1,287,638.67 +
        # 2,145,615.66 + 1,815,501.58 + 193,571.71 = 5,442,327.62.
        self.assertEqual(s["gross_current"], D("66747.50"))
        self.assertEqual(s["gross_cum"], D("6219715.65"))
        self.assertEqual(s["retention_withheld"], D("0.00"))
        self.assertEqual(s["retention_released"], D("153824.21"))
        self.assertEqual(s["retention_held_cum"], D("153824.20"))
        self.assertEqual(s["advance_recovery"], D("0.00"))
        self.assertEqual(s["ld_this"], D("27000.00"))
        self.assertEqual(s["ld_cap"], D("596563.83"))
        self.assertEqual(s["net_current"], D("193571.71"))
        # Hand calc above: 1,287,638.67 + 2,145,615.66 +
        # 1,815,501.58 + 193,571.71 = 5,442,327.62.
        self.assertEqual(s["net_paid_cum"], D("5442327.62"))

    def test_dirty_fixtures_report_every_error_and_import_nothing(self):
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        contract_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": self.fixture("boq-dirty.csv")},
        )
        text = payload.decode("utf-8")
        for row in range(3, 15):
            self.assertIn(f"Row {row}", text, f"row {row} error missing")
        self.assertIn("0 imported", text)
        self.assertEqual(self.store.list_items(contract_id), [])

        self.import_boq(contract_id, "boq-clean.csv")
        claim = self.create_claim(contract_id, ("2027-02-01", "2027-02-28"))
        status, _, payload, _ = self.post(
            f"/claims/{claim}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": self.fixture("measurements-dirty.csv")},
        )
        text = payload.decode("utf-8")
        for row in range(3, 11):
            self.assertIn(f"row {row}:", text, f"row {row} error missing")
        self.assertIn("0 imported", text)
        quantities = self.store.claim_quantities(claim)
        self.assertTrue(all(q == 0 for q in quantities.values()))


if __name__ == "__main__":
    unittest.main()

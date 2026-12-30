"""Engineer-month screen gaps.

- Dirty BOQ xlsx reported 10 errors not 12; - dirty measurements
had no pre-claim check screen and dropped duplicate/negative errors;
- contract settings missing; - pack matrix gaps;
- claimed pack not retrievable after certification;
- completion certificate date nowhere to record.
"""

import unittest
from decimal import Decimal
from pathlib import Path

from claimward import importing
from claimward.store import Store
from claimward.web import App

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
D = Decimal

CONTRACT_FORM = {
    "name": ["Fixture Contract - Small Building Works"],
    "project": ["Fixture Contract - Small Building Works"],
    "owner": ["Owner"],
    "consultant": ["Consultant"],
    "contractor": ["Contractor"],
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

BOQ_CODES = ["01.01", "01.02", "02.01", "02.02", "02.03", "03.01", "03.02", "04.01"]


class DayRunFixTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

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
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def get(self, path):
        return self.app.handle("GET", path)

    def fixture(self, name):
        return (name, (FIXTURES / name).read_bytes())

    def create_contract(self, form=None):
        status, _, payload, headers = self.post("/contracts", form or CONTRACT_FORM)
        self.assertEqual(status, 303, payload.decode("utf-8"))
        return int(headers["Location"].rsplit("/", 1)[1])

    def import_boq(self, contract_id, name="boq-clean.csv"):
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": self.fixture(name)}
        )
        self.assertEqual(status, 200, payload.decode("utf-8"))
        text = payload.decode("utf-8")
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
        status, *_ = self.post(f"/claims/{claim_id}/submit", {"confirm_no_work": ["1"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify")
        self.assertEqual(status, 303, payload.decode("utf-8"))


class Cp06DirtyBoqXlsxTest(DayRunFixTest):
    def test_dirty_boq_xlsx_reports_all_12_errors(self):
        data = (FIXTURES / "boq-dirty.xlsx").read_bytes()
        rows, errors, _info = importing.parse_boq("boq-dirty.xlsx", data)
        self.assertEqual([e["row"] for e in errors], list(range(3, 15)), errors)
        self.assertEqual(len(errors), 12)
        by_row = {e["row"]: e["message"] for e in errors}
        # Row 12: Arabic-Indic digits reported, never read as 100.
        self.assertIn("١٠٠", by_row[12])
        # Row 14: 7 fields where the header has 6.
        self.assertIn("7", by_row[14])
        self.assertIn("6", by_row[14])
        # Only row 2 is a valid item; caller imports nothing.
        self.assertEqual([r["code"] for r in rows], ["01.01"])


class Cp11DirtyMeasurementsTest(DayRunFixTest):
    def test_dirty_measurements_all_8_errors_including_duplicate_negative(self):
        data = (FIXTURES / "measurements-dirty.csv").read_bytes()
        rows, errors, _info = importing.parse_measurements("measurements-dirty.csv", data, BOQ_CODES)
        self.assertEqual([e["row"] for e in errors], list(range(3, 11)), errors)
        by_row = {e["row"]: e["message"] for e in errors}
        self.assertIn("duplicate", by_row[3])
        self.assertIn("negative", by_row[6])
        self.assertEqual([r["code"] for r in rows], ["03.02"])

    def test_duplicate_and_negative_reported_inside_a_draft_too(self):
        contract_id = self.create_contract()
        self.import_boq(contract_id)
        claim = self.create_claim(contract_id, ("2027-01-01", "2027-01-31"))
        status, _, payload, _ = self.post(
            f"/claims/{claim}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": self.fixture("measurements-dirty.csv")},
        )
        text = payload.decode("utf-8")
        self.assertIn("duplicate measurement", text)
        self.assertIn("negative quantity_current", text)
        self.assertIn("0 imported", text)
        quantities = self.store.claim_quantities(claim)
        self.assertTrue(all(q == 0 for q in quantities.values()))

    def test_check_measurements_screen_before_any_claim(self):
        contract_id = self.create_contract()
        self.import_boq(contract_id)
        # The contract page offers the check before a claim exists.
        status, _, payload, _ = self.get(f"/contracts/{contract_id}")
        self.assertIn("check-measurements", payload.decode("utf-8"))
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/check-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": self.fixture("measurements-dirty.csv")},
        )
        text = payload.decode("utf-8")
        self.assertEqual(status, 200)
        for row in range(3, 11):
            self.assertIn(f"row {row}", text, f"row {row} error missing")
        self.assertIn("8", text)
        self.assertIn("0 imported", text)
        # Nothing persisted: no claim, numbering unaffected.
        self.assertEqual(self.store.list_claims(contract_id), [])


class Cp04ContractSettingsTest(DayRunFixTest):
    def test_missing_phase1_settings_are_asked_not_assumed(self):
        form = dict(CONTRACT_FORM)
        for key in (
            "defects_liability_months",
            "payment_due_days",
            "rerate_mode",
            "rerate_qty_threshold_pct",
            "rerate_value_threshold_pct",
        ):
            form[key] = [""]
        status, _, payload, _ = self.post("/contracts", form)
        self.assertEqual(status, 400)
        text = payload.decode("utf-8")
        self.assertIn("defects liability period is required", text)
        self.assertIn("payment_due_days is required", text)
        self.assertIn("rerate_mode is required", text)
        self.assertEqual(self.store.list_contracts(), [])

    def test_saved_contract_shows_every_setting_back(self):
        contract_id = self.create_contract()
        status, _, payload, _ = self.get(f"/contracts/{contract_id}")
        text = payload.decode("utf-8")
        for expected in (
            "12",
            "defects liability period",
            "28",
            "payment due",
            "25%",
            "1%",
            "rate adjusted by approved decision",
            "2027-03-31",
            "3,000.00",
            "596,563.83",
        ):
            self.assertIn(expected, text)
        contract = self.store.get_contract(contract_id)
        self.assertEqual(contract["defects_liability_months"], "12")
        self.assertEqual(contract["payment_due_days"], "28")


class Cp35CompletionCertificateTest(DayRunFixTest):
    def test_final_claim_derives_delay_days_from_certificate_date(self):
        contract_id = self.create_contract()
        self.import_boq(contract_id)
        claim = self.create_claim(
            contract_id,
            ("2027-04-01", "2027-04-09"),
            delay="",
            final="yes",
            extra={"completion_certificate_date": ["2027-04-09"]},
        )
        stored = self.store.get_claim(claim)
        self.assertEqual(stored["completion_certificate_date"], "2027-04-09")
        self.assertEqual(Decimal(stored["delay_days_cumulative"]), D(9))
        status, _, payload, _ = self.get(f"/claims/{claim}")
        text = payload.decode("utf-8")
        self.assertIn("2027-04-09", text)
        self.assertIn("2027-03-31", text)
        self.assertIn("27,000.00", text)

    def test_delay_correction_away_from_derived_needs_a_reason(self):
        contract_id = self.create_contract()
        self.import_boq(contract_id)
        form = {
            "period_from": ["2027-04-01"],
            "period_to": ["2027-04-09"],
            "delay_days": ["5"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["yes"],
            "completion_certificate_date": ["2027-04-09"],
        }
        status, _, payload, _ = self.post(f"/contracts/{contract_id}/claims", form)
        self.assertEqual(status, 400)
        self.assertIn("write the correction reason", payload.decode("utf-8"))
        form["delay_days_reason"] = ["مدّ معتمد 4 أيام — approved EOT"]
        status, _, payload, headers = self.post(f"/contracts/{contract_id}/claims", form)
        self.assertEqual(status, 303, payload.decode("utf-8"))
        claim = int(headers["Location"].rsplit("/", 1)[1])
        self.assertEqual(Decimal(self.store.get_claim(claim)["delay_days_cumulative"]), D(5))
        status, _, payload, _ = self.get(f"/claims/{claim}")
        self.assertIn("approved EOT", payload.decode("utf-8"))


class Gcc41WordingTest(DayRunFixTest):
    def test_no_final_quantity_flag_for_work_not_started(self):
        from claimward.domain import ZERO_PREVIOUS, compute_claim

        contract = {
            "contract_amount": "5965638.25",
            "retention_pct": "5",
            "retention_release_mode": "half_at_completion",
            "advance_kind": "none",
            "advance_value": None,
            "advance_recovery_method": "manual",
            "advance_recovery_value": None,
            "ld_rate_kind": "amount_per_day",
            "ld_rate_value": "3000",
            "ld_cap_kind": "percent",
            "ld_cap_value": "10",
            "ld_cap_basis": "original",
            "rounding_rule": "line_half_up_2",
            "rerate_mode": "adjustment_decision",
            "rerate_qty_threshold_pct": "25",
            "rerate_value_threshold_pct": "1",
        }
        line = {
            "code": "03.02",
            "description": "plaster",
            "unit": "m2",
            "rate": D("185.35"),
            "boq_qty": D(2400),
            "prev_cum_qty": D(0),
            "prev_amount": D(0),
            "cum_qty": D(0),
        }
        interim = compute_claim(contract, [line], dict(ZERO_PREVIOUS))
        self.assertFalse(interim["lines"][0]["gcc41_flag"])
        final = compute_claim(contract, [line], dict(ZERO_PREVIOUS), is_final=True)
        self.assertTrue(final["lines"][0]["gcc41_flag"])


class Cp17PackMatrixTest(DayRunFixTest):
    def build_claim1(self):
        contract_id = self.create_contract()
        self.import_boq(contract_id)
        claim = self.create_claim(contract_id, ("2027-01-01", "2027-01-31"))
        self.import_measurements(claim, "measurements-claim1.csv")
        status, *_ = self.post(f"/claims/{claim}/submit", {"confirm_no_work": ["1"]})
        self.assertEqual(status, 303)
        return contract_id, claim

    def test_pack_shows_notes_statements_and_vo_none(self):
        _contract_id, claim = self.build_claim1()
        status, _, payload, _ = self.get(f"/claims/{claim}/print")
        text = payload.decode("utf-8")
        # Measurement-sheet notes from the import file, in their own
        # column (not stuffed into dimensions).
        self.assertIn("Notes", text)
        self.assertIn("حصر حفر الأساسات", text)
        self.assertIn("من جداول تفريد الحديد", text)
        # Opening -> this claim -> closing statements.
        self.assertIn("Retention statement", text)
        self.assertIn("Advance statement", text)
        self.assertIn("Delay damages statement", text)
        self.assertIn("Opening", text)
        self.assertIn("Closing", text)
        self.assertIn("75,743.45", text)
        self.assertIn("445,076.93", text)
        # VO summary stated even when none yet; original price printed.
        self.assertIn("Approved variation orders", text)
        self.assertIn("no approved variation orders yet", text)
        self.assertIn("5,965,638.25", text)

    def test_csv_export_labelled_with_settings_and_statements(self):
        _contract_id, claim = self.build_claim1()
        status, _, payload, headers = self.get(f"/claims/{claim}/export.csv")
        text = payload.decode("utf-8-sig")
        self.assertIn("CLAIMED", text)
        self.assertIn("position,CLAIMED", text)
        self.assertIn("defects_liability_months,12", text)
        self.assertIn("payment_due_days,28", text)
        self.assertIn("retention_statement", text)
        self.assertIn("advance_statement", text)
        self.assertIn("damages_statement", text)
        self.assertIn("variation_orders", text)
        self.assertIn("deductions", text)
        self.assertIn("notes", text)
        self.assertIn("حصر حفر الأساسات", text)
        self.assertIn("claimed", headers["Content-Disposition"])


class Cp26ClaimedPackTest(DayRunFixTest):
    def test_claimed_pack_retrievable_after_certification(self):
        contract_id = self.create_contract()
        self.import_boq(contract_id)
        claim1 = self.create_claim(contract_id, ("2027-01-01", "2027-01-31"))
        self.import_measurements(claim1, "measurements-claim1.csv")
        self.certify(claim1)
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/import-variation",
            {"encoding": ["utf-8"]},
            files={"variation_file": self.fixture("variation-order-vo01.csv")},
        )
        self.assertEqual(status, 303, payload.decode("utf-8"))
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
        status, *_ = self.post(f"/claims/{claim2}/certify")
        self.assertEqual(status, 303)

        # Certified page names the claimed gross of this claim itself.
        # Hand calc, cumulative rounding (round(cumulative qty x
        # rate) per item, current = cumulative - previous certified
        # 1,514,869.02): claimed cumulative = 1,000x85.50=85,500 +
        # 450x45.25=20,362.50 + 120x2,850.75=342,090 +
        # 305.75x4,620.40=1,412,687.30 + round(42.775x36,750.25=
        # 1,571,991.94375)=1,571,991.94 + 210x1,150.60=241,626 +
        # 1,500x185.35=278,025 + 500x210.75=105,375 = 4,057,657.74;
        # claimed current = 4,057,657.74 - 1,514,869.02 =
        # 2,542,788.72. Certified plaster 1,400x185.35=259,490
        # instead of 278,025, so certified current =
        # 2,542,788.72 - 18,535 = 2,524,253.72. (Rounding claim-2
        # steel alone, 24.5x36,750.25=900,381.125 -> 900,381.13
        # instead of 1,571,991.94-671,610.82=900,381.12, was .73.)
        status, _, payload, _ = self.get(f"/claims/{claim2}")
        text = payload.decode("utf-8")
        self.assertIn("2,542,788.72", text)
        self.assertIn("2,524,253.72", text)
        self.assertIn(f"/claims/{claim2}/claimed", text)
        # VO executed this claim / to date on the pack.
        self.assertIn("105,375.00", text)

        # The claimed pack itself, unchanged: plaster 1,500.
        status, _, payload, _ = self.get(f"/claims/{claim2}/claimed")
        self.assertEqual(status, 200)
        text = payload.decode("utf-8")
        self.assertIn("CLAIMED", text)
        # Hand calc above: 4,057,657.74 - 1,514,869.02.
        self.assertIn("2,542,788.72", text)
        self.assertIn("1,500", text)
        # Claimed CSV labelled claimed with the claimed gross.
        status, _, payload, headers = self.get(f"/claims/{claim2}/claimed.csv")
        text = payload.decode("utf-8-sig")
        self.assertIn("CLAIMED", text)
        # Hand calc above: 4,057,657.74 - 1,514,869.02.
        self.assertIn("2542788.72", text)
        self.assertIn("claimed", headers["Content-Disposition"])
        # Default export after certification is the certified version.
        status, _, payload, headers = self.get(f"/claims/{claim2}/export.csv")
        text = payload.decode("utf-8-sig")
        self.assertIn("CERTIFIED", text)
        # Hand calc above: 2,542,788.72 - 18,535 deduction.
        self.assertIn("2524253.72", text)


class Cp40FinalPackTest(DayRunFixTest):
    def test_final_pack_closing_numbers_and_resolved_deduction(self):
        contract_id = self.create_contract()
        self.import_boq(contract_id)
        claim1 = self.create_claim(contract_id, ("2027-01-01", "2027-01-31"))
        self.import_measurements(claim1, "measurements-claim1.csv")
        self.certify(claim1)
        status, *_ = self.post(
            f"/contracts/{contract_id}/import-variation",
            {"encoding": ["utf-8"]},
            files={"variation_file": self.fixture("variation-order-vo01.csv")},
        )
        self.assertEqual(status, 303)
        claim2 = self.create_claim(contract_id, ("2027-02-01", "2027-02-28"))
        self.import_measurements(claim2, "measurements-claim2.csv")
        self.post(f"/claims/{claim2}/submit", {"confirm_no_work": ["1"]})
        self.post(
            f"/claims/{claim2}/deductions",
            {"encoding": ["utf-8"]},
            files={"deductions_file": self.fixture("consultant-deduction-claim2.csv")},
        )
        self.post(f"/claims/{claim2}/certify")
        claim3 = self.create_claim(contract_id, ("2027-03-01", "2027-03-31"))
        self.import_measurements(claim3, "measurements-claim3.csv")
        # Overrun flag: +18.5 (+4.11%), worth 85,477.40, 1.43% of price.
        status, _, payload, _ = self.get(f"/claims/{claim3}")
        text = payload.decode("utf-8")
        self.assertIn("4.11%", text)
        self.assertIn("85,477.40", text)
        self.assertIn("1.43%", text)
        self.certify(claim3)
        final = self.create_claim(
            contract_id,
            ("2027-04-01", "2027-04-09"),
            delay="",
            final="yes",
            extra={"completion_certificate_date": ["2027-04-09"]},
        )
        self.import_measurements(final, "measurements-final.csv")
        self.certify(final)
        status, _, payload, _ = self.get(f"/claims/{final}/print")
        text = payload.decode("utf-8")
        # Hand calc, cumulative rounding (round(cumulative qty x
        # rate) per item): claim-3 cumulative = 85,500 + 27,150 +
        # 342,090 + 468.5x4,620.40=2,164,657.40 + 65x36,750.25=
        # 2,388,766.25 + 368,192 + 2,350x185.35=435,572.50 +
        # 1,800x95.80=172,440 + 168,600 = 6,152,968.15; final adds
        # plaster 50x185.35=9,267.50 and paint 600x95.80=57,480,
        # so cumulative gross = 6,219,715.65. Net paid cumulative
        # = claim nets 1,287,638.67 + 2,145,615.66 + 1,815,501.58
        # + 193,571.71 = 5,442,327.62; plus retention still held
        # 153,824.20 = 5,596,151.82.
        for expected in (
            "Closing",
            "2027-04-09",
            "2027-03-31",
            "6,219,715.65",
            "5,442,327.62",
            "153,824.20",
            "5,596,151.82",
            "27,000.00",
            "193,571.71",
        ):
            self.assertIn(expected, text)
        # Claim-2 deduction shown resolved by rectification.
        self.assertIn("resolved by rectification", text)


if __name__ == "__main__":
    unittest.main()

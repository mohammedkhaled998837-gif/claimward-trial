"""Edge fixtures (fixtures/edge/README.md): ordinary-but-tricky files and
exactly what import must do with each — accept, reject with every error
by line, or stop for the user's decision with 0 imported."""

import unittest
from decimal import Decimal
from pathlib import Path

from claimward import importing
from claimward.domain import ZERO_PREVIOUS, compute_claim
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

EDGE = Path(__file__).resolve().parent.parent / "fixtures" / "edge"
FIXTURES = EDGE.parent
D = Decimal


def parse_boq(name, encoding="utf-8"):
    return importing.parse_boq(name, (EDGE / name).read_bytes(), encoding=encoding)


class EdgeBoqTest(unittest.TestCase):
    def test_excel_export_thousands_separators_rejected(self):
        rows, errors, _ = parse_boq("boq-excel-export.csv")
        self.assertEqual([e["row"] for e in errors], [3, 4])
        self.assertEqual(rows[0]["code"], "06.01")  # trailing spaces trimmed

    def test_arabic_indic_rate_rejected(self):
        rows, errors, _ = parse_boq("boq-arabic-indic-rate.csv")
        self.assertEqual([e["row"] for e in errors], [3, 4])

    def test_blank_rows_accepted_and_reported(self):
        rows, errors, info = parse_boq("boq-blank-rows.csv")
        self.assertEqual(errors, [])
        self.assertEqual(len(rows), 3)
        self.assertEqual(info["blank_lines"], [3, 5])

    def test_merged_title_header_is_a_decision(self):
        rows, errors, info = parse_boq("boq-merged-title-header.csv")
        self.assertEqual(len(rows), 2)
        self.assertEqual(info["header_line"], 3)
        self.assertEqual(errors[0]["kind"], "decision")
        self.assertEqual(rows[0]["row"], 4)  # physical line numbers kept

    def test_zero_rate_is_a_decision_not_an_empty_cell(self):
        rows, errors, _ = parse_boq("boq-zero-rate.csv")
        self.assertEqual(len(rows), 2)
        self.assertEqual(errors[0]["decision"], "zero_rate")

    def test_windows1256_exact_arabic_or_clear_rejection(self):
        rows, errors, _ = parse_boq("boq-windows-1256.csv", encoding="windows-1256")
        self.assertEqual(errors, [])
        self.assertIn("توريد وتركيب أبواب خشبية", rows[0]["description"])
        rows, errors, _ = parse_boq("boq-windows-1256.csv", encoding="utf-8")
        self.assertEqual(rows, [])
        self.assertIn("0 imported", errors[0]["message"])

    def test_semicolon_delimiter_shown(self):
        rows, errors, info = parse_boq("boq-semicolon.csv")
        self.assertEqual(errors, [])
        self.assertEqual(info["delimiter"], ";")
        total = sum(r["qty"] * r["rate"] for r in rows)
        self.assertEqual(total, D("111835.00"))

    def test_all_invalid_seven_errors(self):
        rows, errors, _ = parse_boq("boq-all-invalid.csv")
        self.assertEqual(rows, [])
        self.assertEqual(len(errors), 7)
        self.assertEqual([e["row"] for e in errors], [2, 2, 3, 3, 4, 5, 5])


class EdgeMeasurementTest(unittest.TestCase):
    KNOWN = ["01.01", "01.02", "02.01", "02.02", "02.03", "03.02", "04.01"]

    def parse(self, name, previous=None):
        return importing.parse_measurements(
            name, (EDGE / name).read_bytes(), self.KNOWN, expected_claim_no=4, previous_quantities=previous or {}
        )

    def test_empty_required_cells_eleven_errors(self):
        rows, errors, _ = self.parse("measurements-empty-required-cells.csv")
        # 11 empty-cell errors plus row 3 repeating item 01.01 from
        # row 2: the duplicate is reported too, all errors at once
        # (it used to be dropped behind other errors).
        self.assertEqual(len(errors), 12)
        self.assertEqual([e["row"] for e in errors], [3, 3, 4, 5, 6, 7, 8, 9, 9, 9, 9, 9])

    def test_negative_current_decision_and_below_zero_error(self):
        rows, errors, _ = self.parse("measurements-negative-current.csv", previous={"03.02": D(1400), "01.02": D(600)})
        self.assertEqual([e["row"] for e in errors], [3])
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["needs_confirmation"])
        self.assertEqual(rows[0]["current_qty"], D(-50))

    def test_overrun_rows_accepted(self):
        rows, errors, _ = self.parse(
            "measurements-overrun-over-25pct.csv", previous={"02.01": D(120), "01.01": D(1000), "01.02": D(600)}
        )
        self.assertEqual(errors, [])
        self.assertEqual(len(rows), 3)

    def test_gcc41_flag_only_when_both_thresholds_crossed(self):
        contract = {
            "contract_amount": "5965638.25",
            "retention_pct": "5",
            "retention_release_mode": "half_at_completion",
            "advance_kind": "none",
            "advance_value": None,
            "advance_recovery_method": "manual",
            "advance_recovery_value": None,
            "ld_rate_kind": "none",
            "ld_rate_value": None,
            "ld_cap_kind": "none",
            "ld_cap_value": None,
            "ld_cap_basis": "original",
            "rounding_rule": "line_half_up_2",
            "rerate_mode": "adjustment_decision",
            "rerate_qty_threshold_pct": "25",
            "rerate_value_threshold_pct": "1",
        }

        def line(code, boq, rate, prev, cum):
            return {
                "code": code,
                "description": code,
                "unit": "m3",
                "rate": D(rate),
                "boq_qty": D(boq),
                "prev_cum_qty": D(prev),
                "prev_amount": D(prev) * D(rate),
                "cum_qty": D(cum),
            }

        result = compute_claim(
            contract,
            [
                line("02.01", 120, "2850.75", 120, 160),  # +33.3%, big value
                line("01.01", 1000, "85.50", 1000, 1300),  # +30%, small value
                line("01.02", 600, "45.25", 600, 750),  # +25% exactly
            ],
            dict(ZERO_PREVIOUS, gross_cum=D("0")),
        )
        flags = {line["code"]: line["gcc41_flag"] for line in result["lines"]}
        self.assertEqual(flags, {"02.01": True, "01.01": False, "01.02": False})


class EdgeWebDecisionTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        # Browser forms now carry the recorded submission/certificate
        # dates; the test client fills them like the screen does.
        if path.endswith("/submit"):
            form.setdefault("submitted_date", ["2027-02-01"])
        if path.endswith("/certify"):
            form.setdefault("certificate_date", ["2027-02-05"])
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def create_contract(self, name=None):
        form = dict(CONTRACT_FORM)
        if name:
            # A second contract needs its own visible name.
            form["name"] = [name]
        status, _, _, headers = self.post("/contracts", form)
        return int(headers["Location"].rsplit("/", 1)[1])

    def import_boq_file(self, contract_id, path, encoding="utf-8"):
        return self.post(
            f"/contracts/{contract_id}/import-boq",
            {"encoding": [encoding]},
            files={"boq_file": (path.name, path.read_bytes())},
        )

    def test_title_header_and_zero_rate_need_confirmation(self):
        for name in ("boq-merged-title-header.csv", "boq-zero-rate.csv"):
            contract_id = self.create_contract(f"عقد {name}")
            status, _, payload, _ = self.import_boq_file(contract_id, EDGE / name)
            text = payload.decode()
            self.assertIn("acknowledge", text)
            preview_id = text.split("name='preview_id' value='")[1].split("'")[0]
            # Without the confirmation tick: 0 imported.
            status, _, payload, _ = self.post(
                f"/contracts/{contract_id}/import-boq/confirm", {"preview_id": [preview_id]}
            )
            self.assertEqual(status, 400)
            self.assertEqual(self.store.list_items(contract_id), [])
            # With it: the 2 items import.
            status, *_ = self.post(
                f"/contracts/{contract_id}/import-boq/confirm", {"preview_id": [preview_id], "acknowledge": ["1"]}
            )
            self.assertEqual(status, 303)
            self.assertEqual(len(self.store.list_items(contract_id)), 2)

    def test_variation_reused_code_decision(self):
        contract_id = self.create_contract()
        status, _, payload, _ = self.import_boq_file(contract_id, FIXTURES / "boq-clean.csv")
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.post(f"/contracts/{contract_id}/import-boq/confirm", {"preview_id": [preview_id]})
        vo_file = EDGE / "variation-order-reused-code.csv"
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/import-variation",
            {"encoding": ["utf-8"]},
            files={"variation_file": (vo_file.name, vo_file.read_bytes())},
        )
        self.assertEqual(status, 400)
        text = payload.decode()
        self.assertIn("55,605.00", text)  # additional qty at BOQ rate
        self.assertIn("63,000.00", text)  # new item at approved rate
        self.assertEqual(self.store.list_variations(contract_id), [])
        # Resolved as additional quantity at the BOQ rate.
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/import-variation",
            {"encoding": ["utf-8"], "vo_resolution": ["additional_qty_boq_rate"]},
            files={"variation_file": (vo_file.name, vo_file.read_bytes())},
        )
        self.assertEqual(status, 303, payload.decode())
        item = [i for i in self.store.list_items(contract_id) if i["code"] == "03.02"][0]
        self.assertEqual(D(item["boq_qty"]), D(2700))
        self.assertEqual(D(item["rate"]), D("185.35"))


if __name__ == "__main__":
    unittest.main()

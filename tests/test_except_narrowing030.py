"""Named except clauses (0.3.0 cleanup item 5): reply text unchanged.

Each site that used to catch ``Exception`` now names the errors that
actually arrive there.  Every test below feeds a huge value and a
non-number value through the site and asserts the exact reply text
captured from the pre-change code (base 8fe537b), so narrowing the
clause changed no behavior and no wording.
"""

import re
import unittest
from decimal import Decimal, InvalidOperation

from claimward import domain
from claimward.importing_measurements import sheet_field_errors
from claimward.store import Store
from claimward.store_undo import _same_setting
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

LINE = {
    "description_ar": "",
    "description_en": "delay",
    "quantity": "2",
    "rate": "100",
    "assessed_quantity": "1",
    "assessed_rate": "100",
    "assessed_basis": "assessed",
    "evidence_reference": "ev-1",
}


class PriceAdjustmentExceptTest(unittest.TestCase):
    """domain_price.py: rnd.money(gross * pc) -> InvalidOperation/Overflow."""

    contract = {"price_adjustment_basis": "spd-gcc49-formula", "rounding_rule": "line_half_up_2"}

    def test_huge_gross_quantize_refused_same_text(self):
        with self.assertRaises(ValueError) as ctx:
            domain.price_adjustment(self.contract, Decimal("1E+999999"), "1", [])
        self.assertEqual(
            str(ctx.exception),
            "price factor Pc=1 on gross 1E+999999 is out of range; check the index values — nothing was adjusted",
        )

    def test_huge_gross_times_factor_overflow_refused_same_text(self):
        inputs = [{"name": "X", "coefficient_b": "1", "base_index_io": "1", "current_index_im": "1000000"}]
        with self.assertRaises(ValueError) as ctx:
            domain.price_adjustment(self.contract, Decimal("1E+999999"), "0", inputs)
        self.assertEqual(
            str(ctx.exception),
            "price factor Pc=1000000 on gross 1E+999999 is out of range; check the index values — nothing was adjusted",
        )

    def test_non_number_refused_same_text(self):
        # A non-number coefficient is refused before the try body, and a
        # non-number gross raises InvalidOperation before it too; both
        # replies are exactly as they were before the narrowing.
        with self.assertRaises(ValueError) as ctx:
            domain.price_adjustment(self.contract, Decimal("100"), "abc", [])
        self.assertEqual(str(ctx.exception), "fixed coefficient A: not a number: 'abc'")
        with self.assertRaises(InvalidOperation):
            domain.price_adjustment(self.contract, "abc", "1", [])


class SheetDecimalExceptTest(unittest.TestCase):
    """importing_measurements.py: Decimal(str(text)) -> InvalidOperation."""

    def test_non_number_count_same_text(self):
        self.assertEqual(
            sheet_field_errors("loc", "1x2", "abc", "me"),
            [
                "measurement sheet count 'abc' is not a number; write the "
                "count as a plain number or leave it empty, nothing was saved"
            ],
        )

    def test_huge_count_same_text(self):
        self.assertEqual(
            sheet_field_errors("loc", "1x2", "1e999999", "me"),
            [
                "measurement sheet count 1e999999 is over the 1000000 limit "
                "for a count of pieces; correct the count, nothing was saved"
            ],
        )


class SameSettingExceptTest(unittest.TestCase):
    """store_undo.py: Decimal(old) == Decimal(new) -> InvalidOperation."""

    def test_non_number_and_huge_same_answers(self):
        self.assertFalse(_same_setting("abc", "1"))
        self.assertFalse(_same_setting("1", "abc"))
        self.assertFalse(_same_setting("sNaN", "1"))
        self.assertFalse(_same_setting("1e999999", "2"))
        self.assertTrue(_same_setting("1e999999", "1e999999"))
        self.assertTrue(_same_setting("100.00", "100"))


class ClaimEventAndSubmitExceptTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        self.contract_id = int(headers["Location"].rsplit("/", 1)[1])
        self.event_id = self.store.create_claim_event(
            self.contract_id,
            {"number": "EV1", "event_start": "2027-01-05", "eot_days_claimed": "10"},
        )

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def get_text(self, path):
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        return status, payload.decode("utf-8")

    def test_store_line_non_number_and_huge_same_text(self):
        """store_claim_events.py add line: Decimal(value) -> InvalidOperation."""
        with self.assertRaises(ValueError) as ctx:
            self.store.add_prolongation_line(self.event_id, dict(LINE, quantity="abc"))
        self.assertEqual(str(ctx.exception), "quantity 'abc' is not a number — refused by name, line not stored")
        with self.assertRaises(ValueError) as ctx:
            self.store.add_prolongation_line(self.event_id, dict(LINE, quantity="1e100"))
        self.assertEqual(
            str(ctx.exception),
            "prolongation quantity x rate = 1.00E+102 exceeds 10x contract "
            "value 300000 — check extra zeros or confirm_sanity explicitly; "
            "line not stored",
        )

    def test_decide_certified_non_number_and_huge_same_text(self):
        """store_claim_events.py decide: Decimal(certified) -> InvalidOperation."""
        decide = {
            "decision": "granted",
            "decision_date": "2027-02-01",
            "decision_reference": "D1",
            "eot_days_granted": "5",
            "certified_amount": "abc",
        }
        with self.assertRaises(ValueError) as ctx:
            self.store.decide_claim_event(self.event_id, decide)
        self.assertEqual(
            str(ctx.exception),
            "certified_amount 'abc' is not a number — refused by name, nothing changed",
        )
        with self.assertRaises(ValueError) as ctx:
            self.store.decide_claim_event(self.event_id, dict(decide, certified_amount="1e100"))
        self.assertEqual(
            str(ctx.exception),
            "certified_amount 1e100 exceeds the assessed total 0.00 on EV1 — "
            "refused unless a named override (certified_override_reason) is "
            "written; nothing changed",
        )

    def test_page_add_line_non_number_and_huge_same_text(self):
        """claim_events.py add line: prolongation_totals errors by name."""
        cases = [
            ("abc", {}, "[&lt;class &#x27;decimal.ConversionSyntax&#x27;&gt;]"),
            ("1e100", {}, "[&lt;class &#x27;decimal.InvalidOperation&#x27;&gt;]"),
            ("1e999999", {"rate": "1e999999"}, "[&lt;class &#x27;decimal.Overflow&#x27;&gt;]"),
            ("", {}, "line 1: quantity is empty — empty cell is an error, the program does not fill it"),
        ]
        for quantity, extra, expected in cases:
            form = {k: [v] for k, v in dict(LINE, quantity=quantity, **extra).items()}
            status, _, payload, _ = self.post(f"/claim-events/{self.event_id}/lines", form)
            self.assertEqual(status, 400, quantity)
            self.assertEqual(re.findall(r"<li>(.*?)</li>", payload.decode("utf-8"), re.S), [expected])

    def test_events_page_stored_bad_line_same_text(self):
        """claim_events.py register: totals and safe_fmt errors by name."""
        self.store.conn.execute(
            "INSERT INTO prolongation_lines (claim_event_id,description_ar,"
            "description_en,quantity,rate,assessed_quantity,assessed_rate,"
            "assessed_basis,evidence_reference) VALUES (?,?,?,?,?,?,?,?,?)",
            (self.event_id, "", "legacy", "abc", "100", "1", "100", "basis", "ref"),
        )
        self.store.conn.commit()
        cases = [
            ("abc", "100", "decimal.ConversionSyntax", "abc (invalid)"),
            ("1e100", "100", "decimal.InvalidOperation", "1e100 (invalid)"),
            ("1e999999", "1e999999", "decimal.Overflow", "1e999999 (invalid)"),
        ]
        for quantity, rate, error_name, cell in cases:
            self.store.conn.execute(
                "UPDATE prolongation_lines SET quantity=?, rate=? WHERE claim_event_id=?",
                (quantity, rate, self.event_id),
            )
            self.store.conn.commit()
            status, text = self.get_text(f"/contracts/{self.contract_id}/claim-events")
            self.assertEqual(status, 200, quantity)
            self.assertIn(
                f"invalid stored prolongation line on EV1: [&lt;class &#x27;{error_name}&#x27;&gt;]",
                text,
            )
            self.assertIn(cell, text)

    def make_claim(self):
        status, _, payload, _ = self.post(
            f"/contracts/{self.contract_id}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        preview_id = payload.decode("utf-8").split("name='preview_id' value='")[1].split("'")[0]
        self.post(f"/contracts/{self.contract_id}/import-boq/confirm", {"preview_id": [preview_id]})
        ids = {i["code"]: i["id"] for i in self.store.list_items(self.contract_id)}
        form = {
            "period_from": ["2027-01-01"],
            "period_to": ["31/01/2027"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            "prepared_by": ["Eng"],
            "consultant_name": ["Cons"],
            f"current_{ids['A']}": ["40"],
        }
        status, _, _, headers = self.post(f"/contracts/{self.contract_id}/claims", form)
        self.assertEqual(status, 303)
        return int(headers["Location"].rsplit("/", 1)[1]), ids

    def test_submit_calculation_non_number_and_huge_same_text(self):
        """claim_submit.py submit: compute_for_claim errors by name."""
        claim_id, ids = self.make_claim()
        cases = [
            ("abc", "decimal.ConversionSyntax"),
            ("1e100", "decimal.InvalidOperation"),
            ("1e999999", "decimal.Overflow"),
        ]
        for rate, error_name in cases:
            self.store.conn.execute("UPDATE items SET rate=? WHERE id=?", (rate, ids["A"]))
            self.store.conn.commit()
            status, _, payload, _ = self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-02-01"]})
            self.assertEqual(status, 400, rate)
            self.assertIn(
                f"claim calculation failed ([&lt;class &#x27;{error_name}&#x27;&gt;]); "
                "submission is refused until the figures compute, nothing was submitted.",
                payload.decode("utf-8"),
            )
            self.assertEqual(self.store.get_claim(claim_id)["status"], "draft")
        # A named calculation refusal (ValueError) keeps its exact text too.
        self.store.conn.execute("UPDATE items SET rate='1000' WHERE id=?", (ids["A"],))
        self.store.conn.execute("UPDATE contracts SET rounding_rule='nope' WHERE id=?", (self.contract_id,))
        self.store.conn.commit()
        status, _, payload, _ = self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-02-01"]})
        self.assertEqual(status, 400)
        self.assertIn(
            "claim calculation failed (rounding rule must be chosen by the "
            "user; unknown rule: &#x27;nope&#x27;); submission is refused "
            "until the figures compute, nothing was submitted.",
            payload.decode("utf-8"),
        )

    def test_sheet_mismatch_calculation_non_number_and_huge_same_text(self):
        """claim_submit.py sheet check: compute_for_claim errors by name."""
        claim_id, ids = self.make_claim()
        self.store.add_measurement_sheet(claim_id, ids["A"], "grid A", "4x10", "1", Decimal("40"), "2027-01-20", "Eng")
        cases = [
            ("abc", "decimal.ConversionSyntax"),
            ("1e100", "decimal.InvalidOperation"),
            ("1e999999", "decimal.Overflow"),
        ]
        for rate, error_name in cases:
            self.store.conn.execute("UPDATE items SET rate=? WHERE id=?", (rate, ids["A"]))
            self.store.conn.commit()
            self.assertEqual(
                self.app._sheet_mismatch_errors(self.store.get_claim(claim_id), {}, "submitted"),
                [f"claim calculation failed ([<class '{error_name}'>]); nothing was submitted."],
            )


if __name__ == "__main__":
    unittest.main()

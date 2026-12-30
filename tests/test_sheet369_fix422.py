"""Measurement sheet with no sanity at all.

A sheet with dimensions 2x3x4 (=24) and count 1 stored quantity 999;
a second stored quantity -5, count -3 and a 100,369-character location,
all 303.  The sheet is the evidence behind the claimed quantity, so:

* quantity must be positive (a negative correction goes through the
  claim quantities with a written reason, GCC 44.6 — not a sheet);
* count, when written, must be a positive number;
* location / dimensions / measured_by are short fields, capped at 300
  characters naming the actual length;
* when dimensions parse as numbers (2x3x4) and a count is written,
  dimensions x count must equal the quantity (within rounding), or
  the engineer confirms explicitly with confirm_sanity (unit
  conversion is a real reason) — the refusal names both numbers.
  Free-text dimensions (rebar notes etc.) are not parsed or guessed.
* the same checks cover imported measurement rows: every bad row is
  named at once and 0 is imported.  A negative current quantity that
  reconciles as a correction is exempt from the dimensions check.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class Sheet369Fix422Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def make_claim(self):
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
        self.cid = cid
        self.ids = {i["code"]: i["id"] for i in self.store.list_items(cid)}
        form = {
            "period_from": ["2027-03-01"],
            "period_to": ["2027-03-31"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            "prepared_by": ["Sara Adel"],
            "consultant_name": ["Nile Consulting"],
            f"current_{self.ids['A']}": ["5"],
            f"current_{self.ids['B']}": ["0"],
            f"current_{self.ids['C']}": ["0"],
        }
        status, _, payload, headers = self.post(f"/contracts/{cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1].split("?")[0])

    def add_sheet(self, claim_id, **over):
        form = {
            "item_id": [str(self.ids["A"])],
            "quantity": ["24"],
            "location": ["محور 422"],
            "dimensions": ["2x3x4"],
            "count": ["1"],
            "measured_on": ["2027-03-10"],
            "measured_by": ["حاصر 422"],
            "notes": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/claims/{claim_id}/measurement-sheets", form)

    def sheets(self, claim_id):
        return self.store.list_measurement_sheets(claim_id)

    def test_dimensions_count_mismatch_refused_named_confirm_overrides(self):
        claim_id = self.make_claim()
        status, _, payload, _ = self.add_sheet(claim_id, quantity="999")
        self.assertEqual(status, 400, payload.decode())
        text = payload.decode()
        self.assertIn("999", text)
        self.assertIn("24", text)
        self.assertEqual(self.sheets(claim_id), [])
        # Explicit confirmation (e.g. unit conversion) saves it as written.
        status, _, payload, _ = self.add_sheet(claim_id, quantity="999", confirm_sanity="1")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.sheets(claim_id)), 1)
        # Matching dimensions x count saves without confirmation.
        status, _, payload, _ = self.add_sheet(claim_id, dimensions="2x3", count="4", quantity="24")
        self.assertEqual(status, 303, payload.decode())
        # Dimensions already totalling the quantity, count beside
        # them (the other way sheets are written), also saves.
        status, _, payload, _ = self.add_sheet(claim_id, dimensions="8x5", count="2", quantity="40")
        self.assertEqual(status, 303, payload.decode())
        # Free-text dimensions are not parsed or guessed.
        status, _, payload, _ = self.add_sheet(claim_id, dimensions="Ø12 @150 c/c", count="7", quantity="999")
        self.assertEqual(status, 303, payload.decode())
        # No count written: nothing is guessed, quantity stands alone.
        status, _, payload, _ = self.add_sheet(claim_id, dimensions="2x3x4", count="", quantity="999")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.sheets(claim_id)), 5)

    def test_negative_zero_quantity_and_bad_count_refused(self):
        claim_id = self.make_claim()
        for over, needle in (
            ({"quantity": "-5"}, "-5"),
            ({"quantity": "0"}, "0"),
            ({"count": "-3"}, "-3"),
            ({"count": "0"}, "count"),
            ({"count": "abc422"}, "abc422"),
        ):
            status, _, payload, _ = self.add_sheet(claim_id, **over)
            self.assertEqual(status, 400, (over, payload.decode()))
            self.assertIn(needle, payload.decode())
            self.assertEqual(self.sheets(claim_id), [])

    def test_huge_short_fields_refused_named_boundary_saves(self):
        claim_id = self.make_claim()
        for field in ("location", "dimensions", "measured_by"):
            status, _, payload, _ = self.add_sheet(claim_id, **{field: "X" * 301})
            self.assertEqual(status, 400, (field, payload.decode()))
            self.assertIn("301", payload.decode())
            self.assertIn("300", payload.decode())
            self.assertEqual(self.sheets(claim_id), [])
        status, _, payload, _ = self.add_sheet(claim_id, location="X" * 300)
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.sheets(claim_id)[0]["location"]), 300)

    def test_import_rows_named_all_at_once_zero_imported(self):
        claim_id = self.make_claim()
        data = (
            "code,current_qty,location,dimensions,count,date,measured_by\n"
            "A,999,محور,2x3x4,1,2027-03-10,حاصر\n"
            f"B,10,{'X' * 301},2x5,1,2027-03-10,حاصر\n"
            "C,10,محور,2x5,-2,2027-03-10,حاصر\n"
        ).encode()
        status, _, payload, _ = self.post(
            f"/claims/{claim_id}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("meas422.csv", data)},
        )
        self.assertEqual(status, 400, payload.decode())
        text = payload.decode()
        for needle in ("row 2", "row 3", "row 4", "0 imported", "999", "24", "301"):
            self.assertIn(needle, text)
        self.assertEqual(self.sheets(claim_id), [])
        # The clean version of the same rows imports.
        clean = (
            "code,current_qty,location,dimensions,count,date,measured_by\nA,24,محور,2x3x4,1,2027-03-10,حاصر\n"
        ).encode()
        status, _, payload, _ = self.post(
            f"/claims/{claim_id}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("meas422b.csv", clean)},
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.sheets(claim_id)), 1)


if __name__ == "__main__":
    unittest.main()

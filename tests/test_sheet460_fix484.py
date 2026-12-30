"""Measurement-sheet sanity: count magnitude/fraction, empty evidence.

A measurement sheet with dimensions 2x3, quantity 6 and count 1e400
stored 303 (the either-reading mismatch check passes on dimensions =
quantity, and the count had no magnitude cap); count 2.5 pieces also
stored.  A sheet with quantity 6 and every evidence field empty
(location/dimensions/count/measured_on/measured_by) stored 303 — an
evidence sheet with no evidence.

The count is a number of pieces: whole, positive, and at most
1,000,000, refused by name otherwise (screen and import rows alike).
A sheet added from the screen must carry at least one evidence field;
a quantity alone is not a measurement sheet.  Imported quantity rows
stay legitimate data and are not forced to invent evidence.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class Sheet460Fix484Test(unittest.TestCase):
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
            f"current_{self.ids['A']}": ["6"],
            f"current_{self.ids['B']}": ["0"],
            f"current_{self.ids['C']}": ["0"],
        }
        status, _, payload, headers = self.post(f"/contracts/{cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1].split("?")[0])

    def add_sheet(self, claim_id, **over):
        form = {
            "item_id": [str(self.ids["A"])],
            "quantity": ["6"],
            "location": ["محور 484"],
            "dimensions": ["2x3"],
            "count": ["1"],
            "measured_on": ["2027-03-10"],
            "measured_by": ["حاصر 484"],
            "notes": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/claims/{claim_id}/measurement-sheets", form)

    def sheets(self, claim_id):
        return self.store.list_measurement_sheets(claim_id)

    def test_huge_count_refused_named_nothing_saved(self):
        claim_id = self.make_claim()
        status, _, payload, _ = self.add_sheet(claim_id, count="1e400")
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("1e400", payload.decode())
        self.assertIn("1000000", payload.decode())
        self.assertEqual(self.sheets(claim_id), [])

    def test_fractional_count_refused_named_nothing_saved(self):
        claim_id = self.make_claim()
        status, _, payload, _ = self.add_sheet(claim_id, count="2.5")
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("2.5", payload.decode())
        self.assertEqual(self.sheets(claim_id), [])

    def test_count_at_cap_and_whole_decimal_still_save(self):
        claim_id = self.make_claim()
        status, _, payload, _ = self.add_sheet(claim_id, dimensions="", count="1000000")
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.add_sheet(claim_id, dimensions="2x3", count="1.0")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.sheets(claim_id)), 2)

    def test_empty_evidence_sheet_refused_named(self):
        claim_id = self.make_claim()
        status, _, payload, _ = self.add_sheet(
            claim_id, location="", dimensions="", count="", measured_on="", measured_by="", notes="ملحوظة بس"
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("evidence", payload.decode())
        self.assertEqual(self.sheets(claim_id), [])
        # One real evidence field is enough.
        status, _, payload, _ = self.add_sheet(claim_id, dimensions="", count="", measured_on="", measured_by="")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.sheets(claim_id)), 1)

    def test_import_row_huge_count_refused_zero_imported(self):
        claim_id = self.make_claim()
        csv_text = "item_code,quantity_current,location,dimensions,count\nA,6,محور 484,2x3,1e400\n"
        status, _, payload, _ = self.post(
            f"/claims/{claim_id}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("meas484.csv", csv_text.encode("utf-8"))},
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("0 imported", payload.decode())
        self.assertIn("row 2:", payload.decode())
        self.assertEqual(self.sheets(claim_id), [])


if __name__ == "__main__":
    unittest.main()

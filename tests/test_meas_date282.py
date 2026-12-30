"""Measurement date outside the claim period.

A sheet dated 2026-01-01 was accepted silently into a March 2027 claim.
The measurement date is the evidence date for the quantities claimed in
that period, so a date outside the period is refused by name (both the
date and the period), nothing is saved, and the engineer corrects the
date or the claim period on screen.  Boundary days and a blank date
(no date recorded) still work.  The same guard covers imported rows:
all offending rows are named at once and 0 is imported.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class MeasDate282Test(unittest.TestCase):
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

    def add_sheet(self, claim_id, measured_on):
        return self.post(
            f"/claims/{claim_id}/measurement-sheets",
            {
                "item_id": [str(self.ids["A"])],
                "quantity": ["5"],
                "location": ["محور 282"],
                "dimensions": ["5x1"],
                "count": ["1"],
                "measured_on": [measured_on],
                "measured_by": ["أحمد"],
                "notes": [""],
            },
        )

    def test_sheet_date_outside_period_refused_named_nothing_saved(self):
        claim_id = self.make_claim()
        for bad in ("2026-01-01", "2027-04-01"):
            status, _, payload, _ = self.add_sheet(claim_id, bad)
            self.assertEqual(status, 400, payload.decode())
            text = payload.decode()
            self.assertIn(bad, text)
            self.assertIn("2027-03-01", text)
            self.assertIn("2027-03-31", text)
            self.assertEqual(self.store.list_measurement_sheets(claim_id), [])
        for good in ("2027-03-01", "2027-03-31", ""):
            status, _, payload, _ = self.add_sheet(claim_id, good)
            self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_measurement_sheets(claim_id)), 3)

    def test_import_row_date_outside_period_zero_imported_all_named(self):
        claim_id = self.make_claim()
        before = dict(self.store.claim_quantities(claim_id))
        data = (
            "code,current_qty,location,date,measured_by\nA,5,محور 282,2026-01-01,أحمد\nB,3,محور 282,2027-05-02,سارة\n"
        ).encode()
        status, _, payload, _ = self.post(
            f"/claims/{claim_id}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("meas282.csv", data)},
        )
        self.assertEqual(status, 400, payload.decode())
        text = payload.decode()
        self.assertIn("2026-01-01", text)
        self.assertIn("2027-05-02", text)
        self.assertIn("0 imported", text)
        self.assertEqual(dict(self.store.claim_quantities(claim_id)), before)
        self.assertEqual(self.store.list_measurement_sheets(claim_id), [])
        # Same quantities with in-period dates import normally.
        data = ("code,current_qty,location,date,measured_by\nA,5,محور 282,2027-03-15,أحمد\n").encode()
        status, _, payload, _ = self.post(
            f"/claims/{claim_id}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("meas282b.csv", data)},
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_measurement_sheets(claim_id)), 1)


if __name__ == "__main__":
    unittest.main()

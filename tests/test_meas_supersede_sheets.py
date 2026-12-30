"""Superseding a certified claim keeps its measurement sheets.

Superseding a certified claim issued a corrected draft with 0
measurement sheets (the original had 3), and re-importing the same
measurement file into the corrected draft was duplicate-blocked, so
the sheet evidence could only be restored by manual re-entry and the
corrected printout showed no sheets.

The corrected version must carry copies of the original's sheets
(the original keeps its own), so the evidence is on screen and on
the printout; the duplicate-file guard then stays correct, because
re-importing the same file would double the sheets it already has.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

MEASUREMENTS_CSV = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"1,A,2.5,2027-01-15,axis-1,excavation north\n"
    b"1,B,7,2027-01-16,axis-2,concrete pour\n"
    b"1,C,0.333,2027-01-17,axis-3,brickwork start\n"
)


class MeasSupersedeSheetsTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        if path.endswith("/submit"):
            form.setdefault("submitted_date", ["2027-02-01"])
        if path.endswith("/certify"):
            form.setdefault("certificate_date", ["2027-02-05"])
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    def certified_claim_with_sheets(self):
        status, _, payload, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303, payload.decode())
        contract_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{contract_id}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303, payload.decode())

        ids = {i["code"]: i["id"] for i in self.store.list_items(contract_id)}
        form = {
            "period_from": ["2027-01-01"],
            "period_to": ["2027-01-31"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
        }
        for code in ("A", "B", "C"):
            form[f"current_{ids[code]}"] = ["0"]
        status, _, payload, headers = self.post(f"/contracts/{contract_id}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])

        status, _, payload, _ = self.post(
            f"/claims/{claim_id}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("meas.csv", MEASUREMENTS_CSV)},
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_measurement_sheets(claim_id)), 3)

        status, _, payload, _ = self.post(f"/claims/{claim_id}/submit", {"confirm_no_work": ["1"]})
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify")
        self.assertEqual(status, 303, payload.decode())
        return claim_id

    def supersede(self, claim_id):
        status, _, payload, headers = self.post(f"/claims/{claim_id}/supersede")
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1].split("?")[0])

    def test_corrected_claim_carries_sheets_and_printout_shows_them(self):
        original = self.certified_claim_with_sheets()
        before = self.store.list_measurement_sheets(original)
        corrected = self.supersede(original)

        carried = self.store.list_measurement_sheets(corrected)
        self.assertEqual(len(carried), 3)
        keys = ("item_code", "location", "dimensions", "count", "quantity", "measured_on", "measured_by", "notes")
        self.assertEqual([tuple(s[k] for k in keys) for s in carried], [tuple(s[k] for k in keys) for s in before])
        # Copies, not the same rows: the original keeps its own
        # evidence untouched, and correcting one version's sheet
        # cannot rewrite the other's.
        self.assertTrue({s["id"] for s in carried}.isdisjoint(s["id"] for s in before))
        self.assertEqual(len(self.store.list_measurement_sheets(original)), 3)

        for path in (f"/claims/{corrected}", f"/claims/{corrected}/print"):
            status, _, payload, _ = self.get(path)
            self.assertEqual(status, 200, payload.decode())
            body = payload.decode()
            for location in ("axis-1", "axis-2", "axis-3"):
                self.assertIn(location, body, path)

    def test_reimport_same_file_refused_without_doubling_carried_sheets(self):
        original = self.certified_claim_with_sheets()
        corrected = self.supersede(original)
        self.assertEqual(len(self.store.list_measurement_sheets(corrected)), 3)

        # The evidence is already carried, so the exact-file guard is
        # right to refuse: applying it again would double-count.
        status, _, payload, _ = self.post(
            f"/claims/{corrected}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("meas.csv", MEASUREMENTS_CSV)},
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("0 imported", payload.decode())
        self.assertEqual(len(self.store.list_measurement_sheets(corrected)), 3)

    def test_carried_sheet_can_be_corrected_on_corrected_draft(self):
        original = self.certified_claim_with_sheets()
        corrected = self.supersede(original)
        carried = self.store.list_measurement_sheets(corrected)
        self.assertEqual(len(carried), 3)
        status, _, payload, _ = self.post(f"/claims/{corrected}/measurement-sheets/{carried[0]['id']}/delete")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_measurement_sheets(corrected)), 2)
        self.assertEqual(len(self.store.list_measurement_sheets(original)), 3)


if __name__ == "__main__":
    unittest.main()

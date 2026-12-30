"""Six import/form bugs that must not exist: each one would lose
characters, double-count money, invent a value, accept a forged
POST, claim success for nothing, or hide a delimiter problem.

Each test was written first and run against the code before its fix;
the failure was recorded, then the fix landed with the test.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


def text(response):
    return response[2].decode("utf-8")


class SixBugsTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        self.token = getattr(self.app, "csrf_token", "")

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None, headers=None):
        form = dict(form or {})
        if self.token:
            form.setdefault("csrf_token", [self.token])
        try:
            return self.app.handle("POST", path, form, files, headers=headers)
        except TypeError:
            return self.app.handle("POST", path, form, files)

    def create_contract(self, name=None):
        form = dict(CONTRACT_FORM)
        if name:
            # A second contract needs its own visible name: the same
            # name twice is refused.
            form["name"] = [name]
        status, _, _, headers = self.post("/contracts", form)
        self.assertEqual(status, 303)
        return int(headers["Location"].rsplit("/", 1)[1])

    def import_boq(self, contract_id, data, filename="boq.csv", encoding="utf-8"):
        return self.post(
            f"/contracts/{contract_id}/import-boq", {"encoding": [encoding]}, files={"boq_file": (filename, data)}
        )

    def confirm_boq(self, contract_id, preview_text):
        preview_id = preview_text.split("name='preview_id' value='")[1].split("'")[0]
        return self.post(f"/contracts/{contract_id}/import-boq/confirm", {"preview_id": [preview_id]})

    # 1 — Windows-1256 Arabic CSV: explicit encoding choice, strict decode.
    def test_1_windows1256_arabic_preserved_or_clearly_rejected(self):
        contract_id = self.create_contract()
        csv_text = "code,description,unit,qty,rate\nA,حفر في تربة عادية,m3,100,1000\n"
        data = csv_text.encode("cp1256")
        # The upload form must offer the explicit choice.
        page = text(self.app.handle("GET", f"/contracts/{contract_id}"))
        self.assertIn("windows-1256", page.lower())
        self.assertIn("name='encoding'", page)
        # Chosen correctly: Arabic description preserved exactly.
        response = self.import_boq(contract_id, data, encoding="windows-1256")
        preview = text(response)
        self.assertIn("حفر في تربة عادية", preview)
        self.assertNotIn("�", preview)
        status, *_ = self.confirm_boq(contract_id, preview)
        self.assertEqual(status, 303)
        items = self.store.list_items(contract_id)
        self.assertEqual(items[0]["description"], "حفر في تربة عادية")
        # Chosen wrongly (UTF-8 for a cp1256 file): clear rejection,
        # nothing imported, no replacement characters, no silent loss.
        other = self.create_contract("عقد تاني لاختبار الترميز")
        response = self.import_boq(other, data, encoding="utf-8")
        preview = text(response)
        self.assertIn("0", preview)
        self.assertTrue("UTF-8" in preview or "utf-8" in preview)
        self.assertNotIn("�", preview)
        self.assertEqual(self.store.list_items(other), [])

    # 2 — Same file applied twice is rejected; totals do not change.
    def test_2_same_file_twice_rejected_totals_unchanged(self):
        contract_id = self.create_contract()
        preview = text(self.import_boq(contract_id, BOQ_CSV))
        self.confirm_boq(contract_id, preview)
        self.assertEqual(len(self.store.list_items(contract_id)), 3)
        # Same BOQ file again: rejected as already imported.
        preview2 = text(self.import_boq(contract_id, BOQ_CSV))
        self.assertTrue("already imported" in preview2 or "اتستورد قبل كده" in preview2, preview2)
        self.assertEqual(len(self.store.list_items(contract_id)), 3)

        # Same measurements file twice on one claim.
        ids = {i["code"]: i["id"] for i in self.store.list_items(contract_id)}
        form = {
            "period_from": ["2027-01-01"],
            "period_to": ["2027-01-31"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
        }
        status, _, _, headers = self.post(f"/contracts/{contract_id}/claims", form)
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        measurements = ("code,current_qty,location,date\nA,40,محور 1,2027-01-28\n").encode()
        first = self.post(
            f"/claims/{claim_id}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("m.csv", measurements)},
        )
        self.assertEqual(first[0], 303, text(first))
        qty_before = dict(self.store.claim_quantities(claim_id))
        sheets_before = len(self.store.list_measurement_sheets(claim_id))
        second = self.post(
            f"/claims/{claim_id}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("m.csv", measurements)},
        )
        self.assertNotEqual(second[0], 303, "repeat import must be rejected")
        self.assertTrue("already imported" in text(second) or "اتستورد قبل كده" in text(second), text(second))
        self.assertEqual(dict(self.store.claim_quantities(claim_id)), qty_before)
        self.assertEqual(len(self.store.list_measurement_sheets(claim_id)), sheets_before)
        self.assertEqual(str(qty_before[ids["A"]]), "40")

    # 3 — Empty required cell = error with row number, never a filled value.
    def test_3_empty_required_cell_is_error_with_row_number(self):
        contract_id = self.create_contract()
        data = (
            "item_code,description_ar,description_en,unit,"
            "boq_quantity,rate\n"
            "01.01,حفر,Excavation,m3,1000,\n"
            "01.02,ردم,Backfill,,600,45.25\n"
        ).encode()
        preview = text(self.import_boq(contract_id, data))
        self.assertIn("Row 2", preview)
        self.assertIn("Row 3", preview)
        self.assertEqual(self.store.list_items(contract_id), [])
        # Empty required form field is not filled by the program either:
        # a claim without delay days stated is refused, not assumed 0.
        self.confirm_boq(contract_id, text(self.import_boq(contract_id, BOQ_CSV)))
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/claims",
            {
                "period_from": ["2027-01-01"],
                "period_to": ["2027-01-31"],
                "delay_days": [""],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
            },
        )
        self.assertEqual(status, 400)
        self.assertEqual(self.store.list_claims(contract_id), [])

    # 4 — Foreign Origin/Host POSTs rejected; CSRF token in every form.
    def test_4_cross_origin_and_missing_csrf_token_rejected(self):
        # Every POST form on the home page carries a CSRF token.
        home = text(self.app.handle("GET", "/"))
        self.assertIn("csrf_token", home)
        self.assertTrue(self.token, "app must expose a CSRF token")
        # Missing token: rejected, nothing created.
        status, *_ = self.app.handle("POST", "/contracts", CONTRACT_FORM)
        self.assertEqual(status, 403)
        self.assertEqual(self.store.list_contracts(), [])
        # Foreign Origin with a valid token: rejected.
        form = dict(CONTRACT_FORM, csrf_token=[self.token])
        status, *_ = self.app.handle(
            "POST", "/contracts", form, headers={"Origin": "https://evil.example", "Host": "127.0.0.1:8762"}
        )
        self.assertEqual(status, 403)
        self.assertEqual(self.store.list_contracts(), [])
        # Foreign Host: rejected.
        status, *_ = self.app.handle("POST", "/contracts", form, headers={"Host": "evil.example"})
        self.assertEqual(status, 403)
        self.assertEqual(self.store.list_contracts(), [])
        # Same-origin with token: accepted.
        status, *_ = self.app.handle(
            "POST", "/contracts", form, headers={"Origin": "http://127.0.0.1:8762", "Host": "127.0.0.1:8762"}
        )
        self.assertEqual(status, 303)
        self.assertEqual(len(self.store.list_contracts()), 1)

    # 5 — All-invalid file reports 0 imported, never success.
    def test_5_all_invalid_file_reports_zero_imported(self):
        contract_id = self.create_contract()
        data = b"code,description,unit,qty,rate\nA,,m3,-1,abc\nB,,m2,,xyz\n"
        preview = text(self.import_boq(contract_id, data))
        self.assertIn("0 imported", preview)
        self.assertNotIn("تأكيد استيراد", preview)
        self.assertEqual(self.store.list_items(contract_id), [])

    # 6 — Semicolon CSV imports correctly with the delimiter shown.
    def test_6_semicolon_csv_imports_with_delimiter_shown(self):
        contract_id = self.create_contract()
        data = ("code;description;unit;qty;rate\nA;حفر Excavation;m3;100;1000\nB;خرسانة Concrete;m3;200;500\n").encode()
        preview = text(self.import_boq(contract_id, data))
        self.assertIn("delimiter", preview.lower())
        self.assertIn(";", preview)
        status, *_ = self.confirm_boq(contract_id, preview)
        self.assertEqual(status, 303)
        self.assertEqual(len(self.store.list_items(contract_id)), 2)


if __name__ == "__main__":
    unittest.main()

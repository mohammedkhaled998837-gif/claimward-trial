"""The engineer's day through the actual web routes: create the contract
with its own settings, import the BOQ from Excel, claim, record an
approved variation, submit, record the consultant's deduction, certify,
and open the next claim from the certified figures."""

import io
import unittest

from claimward.store import Store
from claimward.web import App

CONTRACT_FORM = {
    "name": ["عقد مدرسة النور — Al-Noor School"],
    "project": ["مدرسة النور"],
    "owner": ["هيئة الأبنية"],
    "consultant": ["مكتب الاستشاري"],
    "currency": ["جنيه مصري EGP"],
    "country": ["مصر"],
    "rule_set": ["World Bank SPD Small Works (Dec 2019)"],
    "contract_amount": ["300000"],
    "completion_date": ["31/12/2027"],
    "retention_pct": ["5"],
    "retention_release_mode": ["full_at_final"],
    "advance_kind": ["percent"],
    "advance_value": ["10"],
    "advance_recovery_method": ["percent_of_gross"],
    "advance_recovery_value": ["10"],
    "ld_rate_kind": ["amount_per_day"],
    "ld_rate_value": ["1000"],
    "ld_cap_kind": ["percent"],
    "ld_cap_value": ["10"],
    "ld_cap_basis": ["original"],
    "bonus_rate_kind": ["none"],
    "bonus_rate_value": [""],
    "bonus_cap_kind": ["none"],
    "bonus_cap_value": [""],
    "bonus_cap_basis": [""],
    "rounding_rule": ["line_half_up_2"],
    "defects_liability_months": ["12"],
    "payment_due_days": ["28"],
    "rerate_mode": ["adjustment_decision"],
    "rerate_qty_threshold_pct": ["25"],
    "rerate_value_threshold_pct": ["1"],
    "engineer": ["مهندس المكتب الفني"],
    "fiscal_year_start_month": ["7"],
}

BOQ_CSV = (
    "code,description,unit,qty,rate\n"
    "A,حفر Excavation,m3,100,1000\n"
    "B,خرسانة Concrete,m3,200,500\n"
    "C,مباني Brickwork,m2,50,2000\n"
).encode()


def body_text(response):
    return response[2].decode("utf-8")


class WebDayTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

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

    def tearDown(self):
        self.store.close()

    def create_contract(self):
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        return int(headers["Location"].rsplit("/", 1)[1])

    def import_boq(self, contract_id, data=BOQ_CSV, filename="boq.csv"):
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": (filename, data)}
        )
        self.assertEqual(status, 200)
        text = payload.decode("utf-8")
        preview_id = text.split("name='preview_id' value='")[1].split("'")[0]
        status, _, _, headers = self.post(f"/contracts/{contract_id}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303)
        self.assertIn("imported=3", headers["Location"])

    def item_ids(self, contract_id):
        return {i["code"]: i["id"] for i in self.store.list_items(contract_id)}

    def create_claim(self, contract_id, current, delay="0", final="no", period=("2027-01-01", "31/01/2027")):
        ids = self.item_ids(contract_id)
        form = {
            "period_from": [period[0]],
            "period_to": [period[1]],
            "delay_days": [delay],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": [final],
        }
        for code, qty in current.items():
            form[f"current_{ids[code]}"] = [str(qty)]
        status, _, payload, headers = self.post(f"/contracts/{contract_id}/claims", form)
        self.assertEqual(status, 303, payload.decode("utf-8"))
        return int(headers["Location"].rsplit("/", 1)[1])

    def test_contract_without_currency_or_rounding_asks(self):
        form = dict(CONTRACT_FORM, currency=[""], rounding_rule=[""])
        status, _, payload, _ = self.post("/contracts", form)
        self.assertEqual(status, 400)
        text = payload.decode("utf-8")
        self.assertIn("currency is required", text)
        self.assertIn("rounding_rule is required", text)
        self.assertEqual(self.store.list_contracts(), [])

    def test_dirty_boq_imports_nothing_and_lists_all_errors(self):
        contract_id = self.create_contract()
        dirty = ("code,description,unit,qty,rate\nA,حفر,m3,100,1000\nA,مكرر,m3,5,1000\nB,,m3,200,500\n").encode()
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", dirty)}
        )
        text = payload.decode("utf-8")
        self.assertIn("0 imported", text)
        self.assertIn("Row 3", text)
        self.assertIn("Row 4", text)
        self.assertNotIn("Confirm import", text)
        self.assertEqual(self.store.list_items(contract_id), [])

    def test_full_day(self):
        contract_id = self.create_contract()
        self.import_boq(contract_id)

        # Claim 1: A40 B100 C10 → net 93,500 (see test_domain).
        claim1 = self.create_claim(contract_id, {"A": 40, "B": 100, "C": 10})
        text = body_text(self.app.handle("GET", f"/claims/{claim1}"))
        self.assertIn("93,500.00", text)
        self.assertIn("110,000.00", text)

        # Measurement sheet behind the quantity.
        ids = self.item_ids(contract_id)
        status, *_ = self.post(
            f"/claims/{claim1}/measurement-sheets",
            {
                "item_id": [str(ids["A"])],
                "location": ["محور 1-3"],
                "dimensions": ["20x2"],
                "count": ["1"],
                "quantity": ["40"],
                "measured_on": ["28/01/2027"],
                "measured_by": ["أحمد"],
            },
        )
        self.assertEqual(status, 303)

        self.post(f"/claims/{claim1}/submit")
        self.post(f"/claims/{claim1}/certify")
        text = body_text(self.app.handle("GET", f"/claims/{claim1}"))
        self.assertIn("CERTIFIED", text)
        self.assertIn("محور 1-3", text)

        # Approved variation adds item D; an unapproved one stays out.
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/variations",
            {
                "number": ["VO-01"],
                "title": ["عزل"],
                "approved": ["yes"],
                "approval_date": ["15/02/2027"],
                "approval_ref": ["خطاب 12"],
                "lines": ["D,عزل مائي Waterproofing,m2,100,300"],
            },
        )
        self.assertEqual(status, 303, payload.decode("utf-8"))
        self.post(
            f"/contracts/{contract_id}/variations",
            {
                "number": ["VO-02"],
                "title": ["لسه"],
                "approved": ["no"],
                "approval_date": [""],
                "approval_ref": [""],
                "lines": ["E,بند غير معتمد,m,10,100"],
            },
        )
        codes = [i["code"] for i in self.store.list_items(contract_id)]
        self.assertIn("D", codes)
        self.assertNotIn("E", codes)
        contract = self.store.get_contract(contract_id)
        self.assertEqual(str(self.store.revised_contract_value(contract)), "330000")

        # Claim 2: current A30 B60 C20 D50 → claimed cum A70 B160 C30 D50
        # gross cum 225,000. Consultant deducts 20 of B with a reason.
        claim2 = self.create_claim(
            contract_id, {"A": 30, "B": 60, "C": 20, "D": 50}, period=("2027-02-01", "2027-02-28")
        )
        text = body_text(self.app.handle("GET", f"/claims/{claim2}"))
        self.assertIn("225,000.00", text)
        self.post(f"/claims/{claim2}/submit")
        ids = self.item_ids(contract_id)
        status, _, payload, _ = self.post(
            f"/claims/{claim2}/deductions",
            {
                "item_id": [str(ids["B"])],
                "qty_deducted": ["20"],
                "amount_deducted": ["0"],
                "reason": ["خرسانة مرفوضة لحين نتيجة المكعبات"],
            },
        )
        self.assertEqual(status, 303, payload.decode("utf-8"))
        self.post(f"/claims/{claim2}/certify")
        text = body_text(self.app.handle("GET", f"/claims/{claim2}"))
        # Certified gross cum 215,000; claimed 225,000; difference shown.
        self.assertIn("215,000.00", text)
        self.assertIn("225,000.00", text)
        self.assertIn("خرسانة مرفوضة", text)

        # Claim 3 opens from certified B=140: entering current B60 gives
        # cumulative 200 (the BOQ quantity), not 220.
        claim3 = self.create_claim(
            contract_id, {"A": 40, "B": 60, "C": 20, "D": 50}, delay="5", period=("2027-03-01", "2027-03-31")
        )
        text = body_text(self.app.handle("GET", f"/claims/{claim3}"))
        # A cum 110 over BOQ 100 is flagged, not blocked.
        self.assertIn("Over BOQ by", text)
        # Gross cum: A110k + B100k + C100k + D30k = 340,000.
        self.assertIn("340,000.00", text)
        # Delay damages 5 × 1,000 appear in the summary.
        self.assertIn("-5,000.00", text)

        # CSV export carries the same figures.
        status, content_type, payload, _ = self.app.handle("GET", f"/claims/{claim3}/export.csv")
        self.assertEqual(status, 200)
        self.assertIn("text/csv", content_type)
        self.assertIn("340000", payload.decode("utf-8-sig"))

        # Reprinting claim 1 after later claims shows its frozen figures.
        text = body_text(self.app.handle("GET", f"/claims/{claim1}/print"))
        self.assertIn("93,500.00", text)
        self.assertIn("110,000.00", text)

    def test_xlsx_boq_import_through_the_screen(self):
        import openpyxl

        workbook = openpyxl.Workbook()
        sheet = workbook.active
        sheet.append(["code", "description", "unit", "qty", "rate"])
        sheet.append(["A", "حفر", "m3", 100, 1000])
        sheet.append(["B", "خرسانة", "m3", 200, 500])
        sheet.append(["C", "مباني", "m2", 50, 2000])
        buffer = io.BytesIO()
        workbook.save(buffer)
        contract_id = self.create_contract()
        self.import_boq(contract_id, buffer.getvalue(), "مقايسة.xlsx")
        self.assertEqual(len(self.store.list_items(contract_id)), 3)

    def test_deduction_without_reason_is_refused(self):
        contract_id = self.create_contract()
        self.import_boq(contract_id)
        claim = self.create_claim(contract_id, {"A": 10})
        self.post(f"/claims/{claim}/submit")
        status, _, payload, _ = self.post(
            f"/claims/{claim}/deductions",
            {"item_id": [""], "qty_deducted": ["0"], "amount_deducted": ["1000"], "reason": [""]},
        )
        self.assertEqual(status, 400)
        self.assertEqual(self.store.list_deductions(claim), [])


if __name__ == "__main__":
    unittest.main()

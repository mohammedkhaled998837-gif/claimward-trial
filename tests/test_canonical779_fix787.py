"""Noncanonical numbered field names must refuse by name, never vanish.

Only the canonical ASCII field (current_1, alloc_1, qty_1, sheet_1)
is read back, so a typed value under any other spelling of the same
number -- Arabic-Indic digits (current_١), superscript digits, or a
leading zero on the subcontractor fields (qty_01, sheet_01) -- would
otherwise be dropped unnamed while the canonical value saves.  Every
such field is refused naming the field and the value, with nothing
saved; a blank noncanonical field entered nothing and stays harmless.
A canonical field with an absurd number of digits names no item and
is refused by name too, not by a raw conversion error.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_archive380 import SUB_FORM
from tests.test_web_day import CONTRACT_FORM

D = Decimal
BOQ = ("code,description,unit,qty,rate\nA,حفر Excavation,m3,100,1000\nB,خرسانة Concrete,m3,50,2000\n").encode()
ARABIC_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
SUPER_DIGITS = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


def arabic(number):
    return str(number).translate(ARABIC_DIGITS)


def superscript(number):
    return str(number).translate(SUPER_DIGITS)


class Canonical779Fix787Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        form = dict(CONTRACT_FORM, contract_amount=["200000"])
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq787.csv", BOQ)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, *_ = self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303)
        self.ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}
        status, _, payload, headers = self.post(
            f"/contracts/{self.cid}/claims",
            {
                "period_from": ["2027-01-01"],
                "period_to": ["2027-01-31"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
                f"current_{self.ids['A']}": ["40"],
                f"current_{self.ids['B']}": ["20"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.claim1 = int(headers["Location"].rsplit("/", 1)[1])
        self.assertEqual(self.post(f"/claims/{self.claim1}/submit")[0], 303)
        self.assertEqual(self.post(f"/claims/{self.claim1}/certify")[0], 303)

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

    def corrected_draft(self):
        status, _, payload, headers = self.post(f"/claims/{self.claim1}/supersede")
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1].split("?")[0])

    def quantities_form(self, extra):
        form = {
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{self.ids['A']}": ["41"],
            f"current_{self.ids['B']}": ["20"],
        }
        form.update(extra)
        return form

    def test_arabic_and_superscript_quantity_fields_refused_named(self):
        corrected = self.corrected_draft()
        for field in (
            f"current_{arabic(self.ids['A'])}",
            f"cum_{arabic(self.ids['A'])}",
            f"current_{superscript(self.ids['A'])}",
        ):
            status, _, payload, _ = self.post(
                f"/claims/{corrected}/quantities",
                self.quantities_form({field: ["999"]}),
            )
            text = payload.decode()
            self.assertEqual(status, 400, text)
            self.assertIn(field, text)
            self.assertIn("999", text)
            self.assertIn("Nothing was saved", text)
        lines = self.store.claim_quantities(corrected)
        self.assertEqual(lines[self.ids["A"]], D("40"))

        # Blank noncanonical fields entered nothing and stay harmless.
        status, _, payload, _ = self.post(
            f"/claims/{corrected}/quantities",
            self.quantities_form(
                {
                    f"current_{arabic(self.ids['A'])}": [""],
                    f"cum_0{self.ids['A']}": ["  "],
                }
            ),
        )
        self.assertEqual(status, 303, payload.decode())
        lines = self.store.claim_quantities(corrected)
        self.assertEqual(lines[self.ids["A"]], D("41"))

    def test_huge_canonical_quantity_field_refused_named(self):
        corrected = self.corrected_draft()
        field = "current_" + "9" * 5000
        status, _, payload, _ = self.post(
            f"/claims/{corrected}/quantities",
            self.quantities_form({field: ["7"]}),
        )
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn(field, text)
        self.assertIn("Nothing was saved", text)
        lines = self.store.claim_quantities(corrected)
        self.assertEqual(lines[self.ids["A"]], D("40"))

    def test_arabic_alloc_field_refused_named_nothing_saved(self):
        field = f"alloc_{arabic(self.claim1)}"
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/payments",
            {
                "reference": ["PAY787"],
                "date_paid": ["2027-02-10"],
                "amount": ["1000"],
                f"alloc_{self.claim1}": ["1000"],
                field: ["777777"],
            },
        )
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn(field, text)
        self.assertIn("777777", text)
        self.assertIn("nothing was saved", text)
        self.assertEqual(self.store.list_payments(self.cid), [])

        # A blank Arabic-digit field entered nothing and stays harmless.
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/payments",
            {
                "reference": ["PAY787"],
                "date_paid": ["2027-02-10"],
                "amount": ["1000"],
                f"alloc_{self.claim1}": ["1000"],
                field: [""],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_payments(self.cid)), 1)

    def test_sub_qty_sheet_noncanonical_fields_refused_named(self):
        fields = {k: v[0] for k, v in SUB_FORM.items()}
        sub_id = self.store.create_subcontract(self.cid, fields)
        item_id = self.store.add_sub_item(
            sub_id,
            {
                "code": "S787",
                "description_ar": "بند",
                "description_en": "item",
                "unit": "m3",
                "contract_qty": D("100"),
                "rate": D("1000"),
                "main_item_code": "A",
            },
        )
        sub_claim = self.store.create_sub_claim(sub_id, "2027-01-01", "2027-01-31")
        self.store.set_sub_quantities(sub_claim, {item_id: (D("40"), "sheet787")})

        for field, value in (
            (f"qty_0{item_id}", "999"),
            (f"sheet_0{item_id}", "GHOST787"),
            (f"qty_{arabic(item_id)}", "888"),
            (f"sheet_{arabic(item_id)}", "GHOST787"),
            ("qty_" + "9" * 5000, "7"),
        ):
            status, _, payload, _ = self.post(
                f"/subclaims/{sub_claim}/quantities",
                {
                    f"qty_{item_id}": ["41"],
                    f"sheet_{item_id}": ["sheet787b"],
                    field: [value],
                },
            )
            text = payload.decode()
            self.assertEqual(status, 400, text)
            self.assertIn(field, text)
            self.assertIn(value, text)
            self.assertIn("Nothing was saved", text)
            lines = self.store.sub_claim_lines(sub_claim)
            self.assertEqual(len(lines), 1)
            self.assertEqual(D(str(lines[0]["measured_qty"])), D("40"))
            self.assertEqual(lines[0]["sheet_ref"], "sheet787")

        # Blank noncanonical fields entered nothing and stay harmless.
        status, _, payload, _ = self.post(
            f"/subclaims/{sub_claim}/quantities",
            {
                f"qty_{item_id}": ["41"],
                f"sheet_{item_id}": ["sheet787b"],
                f"qty_0{item_id}": [""],
                f"sheet_{arabic(item_id)}": ["  "],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        lines = self.store.sub_claim_lines(sub_claim)
        self.assertEqual(D(str(lines[0]["measured_qty"])), D("41"))
        self.assertEqual(lines[0]["sheet_ref"], "sheet787b")


if __name__ == "__main__":
    unittest.main()

"""Noncanonical VO line_qty_/line_rate_ fields must refuse by name.

Only the canonical ASCII field (line_qty_1, line_rate_1) is read back
on the variation amend form, so a typed value under any other
spelling of the same number -- leading zero, Arabic-Indic or
superscript digits, a sign -- would otherwise be dropped unnamed
while the canonical value saves.  Every such field is
refused naming the field and the value, with nothing saved; a blank
noncanonical field entered nothing and stays harmless.  A canonical
field naming a line that is not on this VO is refused by name too.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal
ARABIC_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
SUPER_DIGITS = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


class LineFields825Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq825.csv", BOQ_CSV)},
        )
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, *_ = self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/variations",
            {
                "number": ["VO-825"],
                "title": ["بند جديد"],
                "approved": ["yes"],
                "approval_date": ["2027-02-10"],
                "approval_ref": ["REF-825"],
                "lines": ["Z825,بند,m,5,4000"],
                "vo_resolution": ["rate_change"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.vo = self.store.list_variations(self.cid)[0]
        self.line = self.vo["lines"][0]
        self.assertEqual(D(self.vo["value"]), D("20000"))

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def amend_form(self, extra):
        form = {
            "title": ["بند جديد"],
            "approval_date": ["2027-02-10"],
            "approval_ref": ["REF-825"],
            f"line_qty_{self.line['id']}": ["5"],
            f"line_rate_{self.line['id']}": ["4000"],
        }
        form.update(extra)
        return form

    def line_figures(self):
        vo = self.store.list_variations(self.cid)[0]
        line = vo["lines"][0]
        return D(line["qty_delta"]), D(line["rate"]), D(vo["value"])

    def test_noncanonical_line_fields_refused_named(self):
        lid = self.line["id"]
        for field in (
            f"line_qty_0{lid}",
            f"line_qty_{str(lid).translate(ARABIC_DIGITS)}",
            f"line_qty_+{lid}",
            f"line_rate_0{lid}",
            f"line_rate_{str(lid).translate(SUPER_DIGITS)}",
        ):
            status, _, payload, _ = self.post(
                f"/variations/{self.vo['id']}/amend",
                self.amend_form({field: ["999825"]}),
            )
            text = payload.decode()
            self.assertEqual(status, 400, text)
            self.assertIn(field, text)
            self.assertIn("999825", text)
            self.assertIn("Nothing was saved", text)
            self.assertEqual(self.line_figures(), (D("5"), D("4000"), D("20000")))

    def test_noncanonical_alone_names_field_not_blank(self):
        lid = self.line["id"]
        form = self.amend_form({f"line_qty_0{lid}": ["999825"]})
        del form[f"line_qty_{lid}"]
        status, _, payload, _ = self.post(f"/variations/{self.vo['id']}/amend", form)
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn(f"line_qty_0{lid}", text)
        self.assertEqual(self.line_figures(), (D("5"), D("4000"), D("20000")))

    def test_ghost_canonical_line_field_refused_named(self):
        status, _, payload, _ = self.post(
            f"/variations/{self.vo['id']}/amend",
            self.amend_form({"line_qty_999825": ["7"]}),
        )
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("line_qty_999825", text)
        self.assertEqual(self.line_figures(), (D("5"), D("4000"), D("20000")))

    def test_blank_noncanonical_harmless_and_canonical_amend_works(self):
        lid = self.line["id"]
        form = self.amend_form(
            {
                f"line_qty_{lid}": ["6"],
                f"line_qty_0{lid}": [""],
                f"line_rate_{str(lid).translate(ARABIC_DIGITS)}": ["  "],
            }
        )
        status, _, payload, _ = self.post(f"/variations/{self.vo['id']}/amend", form)
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.line_figures(), (D("6"), D("4000"), D("24000")))


if __name__ == "__main__":
    unittest.main()

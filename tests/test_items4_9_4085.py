"""Items 4-9 (2026-12-30): VO full-qty rate change asks first,
measurement file accepts the Arabic item-code header, the measure
book number sits beside the claim quantity without filling it, the
GET search form carries the CSRF token, refusals in materials /
measure book / diary / measurement file / subcontractor read in
English (and the subcontractor retry form keeps its field labels
and lists), and quantities print in one shape (5,085.000 / 60.000 /
0.000, never 60.0 beside them).

Hand checks: item A BOQ qty 100 at 1,000; a rate-change VO written
with qty_delta 100 at 1,200 would double the item to 200 -- asked,
not recorded, until confirmed; qty_delta 0 is rate only.  Book line
8.892 x 2 x 1 x 4 = 71.136 beside a claim quantity of 70, input
still empty.
"""

import re
import unittest
from decimal import Decimal

from claimward import importing
from claimward.money import fmt_qty
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class Items49Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})
        self.assertEqual(status, 303, payload.decode())

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    # 4 -----------------------------------------------------------------
    def test_vo_rate_change_full_qty_asks_before_after(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}")
        self.assertIn("0 = rate change only", payload.decode())
        form = {
            "number": ["VO-9"],
            "title": ["rate"],
            "approved": ["yes"],
            "approval_date": ["2027-01-10"],
            "approval_ref": ["REF-9"],
            "lines": ["A,,,100,1200"],
            "vo_resolution": ["rate_change"],
        }
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/variations", form)
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("100.000", text)  # before
        self.assertIn("200.000", text)  # after, if it really is an increase
        self.assertIn("Write 0 for a rate change only", text)
        self.assertEqual(self.store.list_variations(self.cid), [])
        item = {i["code"]: i for i in self.store.list_items(self.cid)}["A"]
        self.assertEqual(Decimal(item["boq_qty"]), Decimal("100"))
        form["confirm_full_qty_rate_change"] = ["1"]
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/variations", form)
        self.assertEqual(status, 303, payload.decode())
        item = {i["code"]: i for i in self.store.list_items(self.cid)}["A"]
        self.assertEqual(Decimal(item["boq_qty"]), Decimal("200"))

    def test_vo_rate_only_zero_qty_needs_no_confirm(self):
        form = {
            "number": ["VO-10"],
            "title": ["rate only"],
            "approved": ["yes"],
            "approval_date": ["2027-01-10"],
            "approval_ref": ["REF-10"],
            "lines": ["A,,,0,1200"],
            "vo_resolution": ["rate_change"],
        }
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/variations", form)
        self.assertEqual(status, 303, payload.decode())
        item = {i["code"]: i for i in self.store.list_items(self.cid)}["A"]
        self.assertEqual(Decimal(item["boq_qty"]), Decimal("100"))
        self.assertEqual(Decimal(item["rate"]), Decimal("1200"))

    # 5 -----------------------------------------------------------------
    def test_measurement_file_arabic_item_code_header(self):
        data = "كود البند,كمية حالية\nA,10\n".encode()
        rows, errors, _info = importing.parse_measurements("m.csv", data, ["A", "B", "C"])
        self.assertEqual(errors, [])
        self.assertEqual(rows[0]["code"], "A")
        self.assertEqual(rows[0]["current_qty"], Decimal("10"))

    # 6 -----------------------------------------------------------------
    def test_book_number_beside_claim_qty_not_filled(self):
        form = {
            "reference": ["MB-71"],
            "item_code": ["A"],
            "kind": ["add"],
            "location": ["axis"],
            "sketch_ref": ["SK"],
            "measured_on": ["2027-01-05"],
            "measured_by": ["eng"],
            "length": ["8.892"],
            "width": ["2"],
            "depth": ["1"],
            "count": ["4"],
        }
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/measure-book", form)
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/claims/new")
        text = payload.decode()
        self.assertEqual(status, 200, text)
        self.assertIn("71.136", text)
        self.assertIn("Measurement book", text)
        item_id = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}["A"]
        self.assertIn(f"name='current_{item_id}'", text)
        self.assertNotIn("value='71.136'", text)
        self.assertNotIn('value="71.136"', text)

    # 7 -----------------------------------------------------------------
    # Reversed 2026-12-30 04:14: the token in a GET search form
    # lands in the page address and browser history, so the search
    # form must NOT carry it; POST forms still do (test_csrf_get4095).
    def test_search_get_form_carries_no_csrf(self):
        for path in (f"/contracts/{self.cid}/materials", f"/contracts/{self.cid}/site-diary"):
            status, _, payload, _ = self.get(path)
            text = payload.decode()
            self.assertEqual(status, 200, text)
            forms = re.findall(r"<form method='get'.*?</form>", text, re.S)
            search = [f for f in forms if "name='q'" in f]
            self.assertTrue(search, path)
            for form_html in search:
                self.assertNotIn("name='csrf_token'", form_html, path)

    # 8 -----------------------------------------------------------------
    def test_refusals_read_in_english(self):
        # materials: installed more than delivered
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/materials",
            {
                "reference": ["M-1"],
                "boq_code": ["A"],
                "name": ["steel"],
                "unit": ["t"],
                "delivered_qty": ["5"],
                "installed_qty": ["9"],
                "unit_value": ["41000"],
                "contract_pct": ["75"],
                "recorded_on": ["2027-01-05"],
            },
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn(
            "installed_qty 9 is more than delivered_qty 5 — "
            "material cannot be installed before it is delivered; "
            "refused, nothing stored",
            payload.decode(),
        )
        # measure book: unknown item
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/measure-book",
            {
                "reference": ["MB-X"],
                "item_code": ["ZZ"],
                "kind": ["add"],
                "location": ["axis"],
                "sketch_ref": ["SK"],
                "measured_on": ["2027-01-05"],
                "measured_by": ["eng"],
                "length": ["1"],
                "width": ["1"],
                "depth": ["1"],
                "count": ["1"],
            },
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn(
            "Refused — measurement book: item_code ZZ is not a BOQ item on this contract — nothing stored",
            payload.decode(),
        )
        # measurement file: unknown code refused by name in English
        _rows, errors, _info = importing.parse_measurements("m.csv", b"item_code,quantity_current\nZZ,1\n", ["A"])
        self.assertTrue(errors)
        self.assertIn(
            "unknown item_code 'ZZ' (not in the BOQ or any approved variation order)",
            errors[0]["message"],
        )
        # subcontractor: unchosen rules named in English
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/subcontractors",
            {"code": ["S1"], "due_rule": [""], "rounding_rule": [""], "negative_net_rule": [""]},
        )
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("Due rule", text)
        # retry form keeps field labels and the lists, not raw names
        self.assertIn("Subcontract code", text)
        self.assertRegex(text, r"<select name='due_rule'")
        self.assertIn("after_certification", text)
        self.assertRegex(text, r"<select name='negative_net_rule'")
        self.assertIn("carry_forward_excess", text)

    # 9 -----------------------------------------------------------------
    def test_quantity_one_shape(self):
        self.assertEqual(fmt_qty(Decimal("5085.000")), "5,085.000")
        self.assertEqual(fmt_qty(Decimal("60.0")), "60.000")
        self.assertEqual(fmt_qty(Decimal("0.000")), "0.000")
        self.assertEqual(fmt_qty(Decimal("0")), "0.000")
        self.assertEqual(fmt_qty(Decimal("318.4")), "318.400")
        self.assertEqual(fmt_qty(Decimal("71.136")), "71.136")


if __name__ == "__main__":
    unittest.main()

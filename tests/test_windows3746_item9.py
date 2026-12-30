"""Item 9: item code never splits; quantities print in one shape.

A BOQ quantity written 5085.000 prints 5,085.000; since the
2026-12-30 shape fix a quantity written 5085.00 or 60.0 prints in
the same three-decimal shape (5,085.000 / 60.000), never 60.0
beside 5,085.000 and 0.000.  The item
code cell carries a nowrap/keep class in the claim table (screen
and print share it) and the contract items table.
"""

import re
import unittest
from decimal import Decimal

from claimward.money import fmt_qty
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

BOQ = b"code,description,unit,qty,rate\n01-02-03-04,Excavation,m3,5085.000,10\nB,Concrete,m3,5085.00,10\n"


class CodeAndQuantityScaleTest(unittest.TestCase):
    def test_fmt_qty_one_shape_three_decimals(self):
        self.assertEqual(fmt_qty(Decimal("5085.000")), "5,085.000")
        self.assertEqual(fmt_qty(Decimal("5085.00")), "5,085.000")
        self.assertEqual(fmt_qty(Decimal("5085")), "5,085.000")
        self.assertEqual(fmt_qty(Decimal("0.500")), "0.500")
        self.assertEqual(fmt_qty("5085.000"), "5,085.000")

    def test_claim_table_code_nowrap_and_qty_scale(self):
        store = Store(":memory:")
        app = App(store)
        try:
            form = dict(CONTRACT_FORM)
            form["csrf_token"] = [app.csrf_token]
            status, _, payload, headers = app.handle("POST", "/contracts", form, None)
            self.assertEqual(status, 303, payload.decode())
            cid = int(headers["Location"].rsplit("/", 1)[1])
            form = {"encoding": ["utf-8"], "csrf_token": [app.csrf_token]}
            status, _, payload, _ = app.handle(
                "POST", f"/contracts/{cid}/import-boq", form, {"boq_file": ("boq.csv", BOQ)}
            )
            self.assertEqual(status, 200, payload.decode())
            preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
            form = {"preview_id": [preview], "csrf_token": [app.csrf_token]}
            status, _, payload, _ = app.handle("POST", f"/contracts/{cid}/import-boq/confirm", form, None)
            self.assertEqual(status, 303, payload.decode())
            items = {i["code"]: i["id"] for i in store.list_items(cid)}
            form = {
                "period_from": ["2027-02-01"],
                "period_to": ["2027-02-28"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
                f"current_{items['01-02-03-04']}": ["5085.000"],
                f"current_{items['B']}": ["1"],
                "csrf_token": [app.csrf_token],
            }
            status, _, payload, headers = app.handle("POST", f"/contracts/{cid}/claims", form, None)
            self.assertEqual(status, 303, payload.decode())
            claim_id = int(headers["Location"].rsplit("/", 1)[1])
            for path in (f"/claims/{claim_id}", f"/claims/{claim_id}/print"):
                status, _, payload, _ = app.handle("GET", path, {}, None)
                self.assertEqual(status, 200)
                page = payload.decode()
                self.assertIn("5,085.000", page, path)
                self.assertNotIn(">5,085.00<", page, path)
                self.assertRegex(page, r"<td class='code'>01-02-03-04</td>", path)
                css = re.search(r"\.code\{([^}]*)\}", page)
                self.assertIsNotNone(css, path)
                self.assertIn("white-space:nowrap", css.group(1))
                self.assertIn("overflow-wrap:normal", css.group(1))
            status, _, payload, _ = app.handle("GET", f"/contracts/{cid}", {}, None)
            self.assertEqual(status, 200)
            self.assertRegex(payload.decode(), r"<td class='code'>01-02-03-04</td>")
        finally:
            store.close()


if __name__ == "__main__":
    unittest.main()

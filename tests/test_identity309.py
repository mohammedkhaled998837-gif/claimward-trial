"""VO identity, huge texts, ghost sub actions.

Hand calc: BOQ A 100x1000. VO314 approved line "a,+5" must land on
item A (100+5=105), never create a second item "a" qty 5. A second
VO numbered vo314 or VO+ZWSP+314 is the same VO recorded twice and
must be refused by name, nothing recorded.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class Identity309Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        form = dict(CONTRACT_FORM)
        form["csrf_token"] = [self.app.csrf_token]
        status, _, _, headers = self.app.handle("POST", "/contracts", form)
        self.assertEqual(status, 303)
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, *_ = self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def vo(self, number, lines, title="t"):
        return self.post(
            f"/contracts/{self.cid}/variations",
            {
                "number": [number],
                "title": [title],
                "approved": ["yes"],
                "approval_date": ["2027-02-10"],
                "approval_ref": ["R314"],
                "lines": [lines],
            },
        )

    def test_vo_number_case_and_zwsp_duplicate_refused(self):
        status, _, payload, _ = self.vo("VO314", "A,,,5,")
        self.assertEqual(status, 303, payload.decode())
        for variant in ("vo314", "VO\u200b314", " Vo314 "):
            status, _, payload, _ = self.vo(variant, "A,,,5,")
            body = payload.decode()
            self.assertEqual(status, 400, (variant, body))
            self.assertIn("VO314", body)
        self.assertEqual(len(self.store.list_variations(self.cid)), 1)

    def test_vo_line_code_case_lands_on_existing_item(self):
        status, _, payload, _ = self.vo("VO314X", "a,نسخة حالة,m3,5,1000")
        self.assertEqual(status, 303, payload.decode())
        items = self.store.list_items(self.cid)
        self.assertEqual([i["code"] for i in items], ["A", "B", "C"])
        qty_a = Decimal(next(i for i in items if i["code"] == "A")["boq_qty"])
        self.assertEqual(qty_a, Decimal("105"))

    def test_vo_duplicate_line_case_variant_refused(self):
        status, _, payload, _ = self.vo("VO314D", "A,,,-60,\na,,,-60,")
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.list_variations(self.cid), [])

    def test_huge_vo_title_refused_named(self):
        status, _, payload, _ = self.vo("VO314H", "A,,,5,", title="x" * 300000)
        body = payload.decode()
        self.assertEqual(status, 400, body[:500])
        self.assertIn("300000", body)
        self.assertEqual(self.store.list_variations(self.cid), [])

    def test_huge_contract_name_refused_named(self):
        form = dict(CONTRACT_FORM)
        form["name"] = ["x" * 500000]
        form["csrf_token"] = [self.app.csrf_token]
        status, _, payload, _ = self.app.handle("POST", "/contracts", form)
        body = payload.decode()
        self.assertEqual(status, 400, body[:500])
        self.assertIn("500000", body)
        self.assertEqual(len(self.store.list_contracts()), 1)

    def test_ghost_sub_item_delete_named_404(self):
        status, _, payload, _ = self.post("/subcontractors/999314/items/888314/delete")
        body = payload.decode()
        self.assertEqual(status, 404, body)
        self.assertIn("888314", body)

    def test_ghost_subclaim_actions_named_404(self):
        for action, form in (
            ("submit", {}),
            ("certify", {}),
            ("payments", {}),
            ("quantities", {}),
            ("deductions", {}),
            ("withdraw", {}),
            ("supersede", {"reason": ["r"]}),
            ("cancel", {}),
        ):
            status, _, payload, _ = self.post(f"/subclaims/999314/{action}", form)
            body = payload.decode()
            self.assertEqual(status, 404, (action, body))
            self.assertIn("999314", body)
            self.assertIn("not found", body)


if __name__ == "__main__":
    unittest.main()

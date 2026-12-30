"""Purchase orders, delivery notes, supplier invoices: three-way match.

Hand calculation in tasks/2906: PO 425,000; INV-1 payable 420,000
(variance 800 not payable), INV-2 payable 5,000, total 425,000.
"""

import unittest
from decimal import Decimal
from typing import Any, cast

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

D = Decimal


class PurchaseTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self) -> None:
        self.store.close()

    def post(self, path: str, form: dict[str, Any] | None = None, files: Any = None) -> Any:
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def ok(self, path: str, form: dict[str, Any] | None = None, files: Any = None) -> str:
        status, _, payload, headers = self.post(path, form, files)
        self.assertIn(status, (200, 303), payload.decode())
        return cast(str, payload.decode())

    def make_po(self) -> dict[str, Any]:
        self.ok(
            f"/contracts/{self.cid}/purchase-orders",
            {
                "reference": ["PO-1"],
                "supplier": ["مورد الأسمنت والحديد"],
                "ordered_on": ["2027-01-02"],
                "payment_terms_days": ["30"],
            },
        )
        po = self.store.list_purchase_orders(self.cid)[0]
        for desc, unit, qty, price in (
            ("cement", "bag", "100", "250"),
            ("steel", "t", "10", "40000"),
        ):
            self.ok(
                f"/purchase-orders/{po['id']}/lines",
                {"description": [desc], "unit": [unit], "qty_ordered": [qty], "unit_price": [price]},
            )
        return cast(dict[str, Any], self.store.list_purchase_orders(self.cid)[0])

    def test_three_way_match_hand_calc(self) -> None:
        po = self.make_po()
        lines = {line["description"]: line for line in po["lines"]}
        cement, steel = lines["cement"]["id"], lines["steel"]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-1"], "delivered_on": ["2027-01-04"], f"qty_{cement}": ["60"], f"qty_{steel}": ["10"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-2"], "delivered_on": ["2027-01-05"], f"qty_{cement}": ["50"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-1"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{cement}": ["80"],
                f"price_{cement}": ["260"],
                f"qty_{steel}": ["10"],
                f"price_{steel}": ["40000"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["po_total"], D("425000"))
        inv1 = match["invoices"][0]
        self.assertEqual(inv1["invoiced_total"], D("420800"))
        self.assertEqual(inv1["payable"], D("420000"))
        self.assertEqual(inv1["not_payable"], D("800"))
        self.assertEqual(inv1["due_on"], "2027-02-05")
        row = {r["description"]: r for r in match["lines"]}["cement"]
        self.assertEqual(row["received"], D("110"))
        self.assertEqual(row["over_delivered"], D("10"))
        self.assertEqual(row["received_not_invoiced"], D("30"))

        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-2"],
                "invoiced_on": ["2027-01-07"],
                f"qty_{cement}": ["30"],
                f"price_{cement}": ["250"],
            },
        )
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["invoices"][1]["payable"], D("5000"))
        self.assertEqual(match["invoices"][1]["not_payable"], D("2500"))
        self.assertEqual(match["payable_total"], D("425000"))

        # Cancel DN-2: payable rechecked at the payable step.
        dn2 = [d for d in match["deliveries"] if d["reference"] == "DN-2"][0]
        self.ok(f"/deliveries/{dn2['id']}/cancel", {"reason": ["counted twice at gate"]})
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["invoices"][0]["payable"], D("415000"))
        self.ok(f"/deliveries/{dn2['id']}/restore", {"reason": ["gate recount confirmed"]})
        match = self.store.purchase_match(po["id"])
        self.assertEqual(match["payable_total"], D("425000"))

        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/purchase-orders")
        self.assertEqual(status, 200)
        self.assertIn("425,000.00", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/purchase-orders/{po['id']}/match.csv")
        self.assertEqual(status, 200)
        self.assertIn("425000", payload.decode("utf-8-sig"))

    def test_duplicates_and_import_errors(self) -> None:
        po = self.make_po()
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/purchase-orders",
            {"reference": ["po-1"], "supplier": ["x"], "ordered_on": ["2027-01-02"], "payment_terms_days": ["30"]},
        )
        self.assertEqual(status, 400)
        self.assertIn("PO-1", payload.decode())
        self.assertEqual(len(self.store.list_purchase_orders(self.cid)), 1)

        bad = b"description,unit,qty_ordered,unit_price\nsand,m3,10,100\ngravel,m3,,200\n"
        status, _, payload, _ = self.post(
            f"/purchase-orders/{po['id']}/import-lines",
            {"encoding": ["utf-8"]},
            files={"lines_file": ("lines.csv", bad)},
        )
        self.assertEqual(status, 400)
        self.assertIn("0 imported", payload.decode())
        self.assertIn("line 3", payload.decode())
        self.assertEqual(len(self.store.list_purchase_orders(self.cid)[0]["lines"]), 2)

        good = "description;unit;qty_ordered;unit_price\nرمل;m3;10;100\n".encode("cp1256")
        self.ok(
            f"/purchase-orders/{po['id']}/import-lines",
            {"encoding": ["windows-1256"]},
            files={"lines_file": ("lines.csv", good)},
        )
        lines = self.store.list_purchase_orders(self.cid)[0]["lines"]
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[2]["description"], "رمل")

    def test_match_statement_multiline_description_error_line_number(self) -> None:
        # Hand count of physical lines: 1 header, 2-3 first line
        # (description written over two lines, Excel Alt+Enter),
        # 4 second line with qty empty, 5 invoice section.
        po = self.make_po()
        statement = (
            b"purchase_order,supplier,line,unit,ordered,po_price\n"
            b'PO-1,supplier,"cement\nbag",bag,100,250\n'
            b"PO-1,supplier,steel,t,,40000\n"
            b"invoice,INV-1,2027-01-08,1000\n"
            b"totals,,,,,\n"
        )
        status, _, payload, _ = self.post(
            f"/purchase-orders/{po['id']}/import-lines",
            {"encoding": ["utf-8"]},
            files={"lines_file": ("match.csv", statement)},
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("0 imported", payload.decode())
        self.assertIn("line 4: qty_ordered is empty", payload.decode())
        self.assertEqual(len(self.store.list_purchase_orders(self.cid)[0]["lines"]), 2)

    def test_terms_must_be_entered(self) -> None:
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/purchase-orders",
            {"reference": ["PO-9"], "supplier": ["x"], "ordered_on": ["2027-01-02"], "payment_terms_days": [""]},
        )
        self.assertEqual(status, 400)
        self.assertIn("payment_terms_days", payload.decode())
        self.assertEqual(self.store.list_purchase_orders(self.cid), [])


if __name__ == "__main__":
    unittest.main()

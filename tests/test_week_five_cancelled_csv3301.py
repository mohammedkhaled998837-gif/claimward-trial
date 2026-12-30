"""Agreed five in one week: cancelled rows in every CSV export.

Hand calculation first (Decimal): BOQ 300,000. Materials delivered
60, installed 0, unit 250, contract 80% -> claim_cum 60x250x80% =
12,000.00. Diary labor 12x8 idle 16 = 96 gross / 80 productive,
equipment 2x8 idle 4 = 16/12. RFI blocks B. Cost actual 60,000 +
to-complete 210,000 = 270,000 forecast. Purchase 80x250 = 20,000;
60 delivered and invoiced at 250 -> invoiced/payable 15,000, due
2027-01-07 + 14 days = 2027-01-21.

Cancelling every item must leave each export honest: the row is
named cancelled, raw entered values stay as recorded, and derived
figures (claim_cum, gross/productive hours, forecast, invoiced /
payable / not-payable) read zero or blank, so summing a derived
column never counts a cancelled record and never contradicts the
standing total. Restoring brings the hand figures back.
"""

import csv
import io
import unittest
from decimal import Decimal
from typing import Any, cast

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM
from tests.test_week_five_corrections import COST, MAT

D = Decimal


class WeekFiveCancelledCsvTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self) -> None:
        self.store.close()

    def post(
        self, path: str, form: dict[str, list[str]] | None = None, files: Any = None
    ) -> tuple[int, str, bytes, dict[str, str]]:
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return cast("tuple[int, str, bytes, dict[str, str]]", self.app.handle("POST", path, form, files))

    def ok(self, path: str, form: dict[str, list[str]] | None = None, files: Any = None) -> dict[str, str]:
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def get(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode("utf-8-sig")

    def rows(self, path: str) -> list[dict[str, str]]:
        return list(csv.DictReader(io.StringIO(self.get(path))))

    def raw_rows(self, path: str) -> list[list[str]]:
        return list(csv.reader(io.StringIO(self.get(path))))

    def test_cancelled_rows_export_zero_derived_figures(self) -> None:
        headers = self.ok("/contracts", dict(CONTRACT_FORM))
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})

        self.ok(f"/contracts/{cid}/materials", dict(MAT, delivered_qty=["60"]))
        mat = self.store.list_materials(cid)[0]
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-05"],
                "weather": ["rain"],
                "stopped_hours": ["2"],
                "work_done": ["excavation"],
                "resources": ["labor|crew|12|8|16\nequipment|crane|2|8|4"],
            },
        )
        diary = self.store.list_site_diary(cid)[0]
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-CC"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-06"],
                "revision": [""],
                "description": ["concrete grade"],
                "third_party": ["not_required"],
                "blocked_items": ["B"],
            },
        )
        rfi = self.store.list_temporary_works(cid)[0]
        self.ok(f"/contracts/{cid}/cost-positions", dict(COST, actual_cost=["60000"]))
        cost = self.store.list_cost_positions(cid)[0]
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-CC"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-01-04"],
                "payment_terms_days": ["14"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["rolls"], "unit": ["roll"], "qty_ordered": ["80"], "unit_price": ["250"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-CC"], "delivered_on": ["2027-01-05"], f"qty_{line_id}": ["60"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-CC"],
                "invoiced_on": ["2027-01-07"],
                f"qty_{line_id}": ["60"],
                f"price_{line_id}": ["250"],
            },
        )
        invoice = self.store.purchase_match(po["id"])["invoices"][0]

        def derived() -> dict[str, Decimal]:
            mat_rows = self.rows(f"/contracts/{cid}/materials.csv")
            diary_rows = self.rows(f"/contracts/{cid}/site-diary.csv")
            match = self.raw_rows(f"/purchase-orders/{po['id']}/match.csv")
            inv = next(r for r in match if r and r[0] == "INV-CC")
            totals = next(r for r in match if r and r[0] == "totals")
            return {
                "claim_cum": sum((D(r["claim_cum"]) for r in mat_rows), D(0)),
                "gross": sum((D(r["gross_hours"]) for r in diary_rows), D(0)),
                "productive": sum((D(r["productive_hours"]) for r in diary_rows), D(0)),
                "inv_invoiced": D(inv[4]),
                "inv_payable": D(inv[5]),
                "inv_not_payable": D(inv[6]),
                "tot_invoiced": D(totals[4]),
                "tot_payable": D(totals[5]),
                "tot_not_payable": D(totals[6]),
            }

        standing = derived()
        self.assertEqual(standing["claim_cum"], D("12000"))
        self.assertEqual((standing["gross"], standing["productive"]), (D("112"), D("92")))
        self.assertEqual(standing["inv_invoiced"], D("15000"))
        self.assertEqual(standing["inv_payable"], D("15000"))
        self.assertEqual(standing["inv_not_payable"], D("0"))
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])
        cost_rows = {r["field"]: r["amount"] for r in self.rows(f"/contracts/{cid}/cost-position.csv")}
        self.assertEqual(D(cost_rows["forecast_final_cost"]), D("270000"))

        # Cancel every item from the screen.
        self.ok(f"/materials/{mat['id']}/cancel", {"reason": ["counted twice"]})
        self.ok(f"/site-diary/{diary['id']}/cancel", {"reason": ["wrong day"]})
        self.ok(f"/temporary-works/{rfi['id']}/cancel", {"reason": ["duplicate"]})
        self.ok(f"/cost-positions/{cost['id']}/cancel", {"reason": ["wrong position"]})
        self.ok(f"/supplier-invoices/{invoice['id']}/cancel", {"reason": ["wrong invoice"]})

        cancelled = derived()
        for key, value in cancelled.items():
            self.assertEqual(value, D(0), key)
        # Cancelled rows are named, raw entered values stay recorded.
        mat_rows = self.rows(f"/contracts/{cid}/materials.csv")
        self.assertEqual(mat_rows[0]["status"], "cancelled")
        self.assertEqual(D(mat_rows[0]["delivered_qty"]), D("60"))
        diary_rows = self.rows(f"/contracts/{cid}/site-diary.csv")
        self.assertTrue(all(r["status"] == "cancelled" for r in diary_rows))
        self.assertEqual({r["count"] for r in diary_rows}, {"12", "2"})
        self.assertEqual({r["idle_hours"] for r in diary_rows}, {"16", "4"})
        rfi_rows = self.rows(f"/contracts/{cid}/temporary-works.csv")
        self.assertEqual(rfi_rows[0]["status"], "cancelled")
        self.assertEqual(self.store.blocked_boq_items(cid), [])
        cost_rows = {r["field"]: r["amount"] for r in self.rows(f"/contracts/{cid}/cost-position.csv")}
        self.assertEqual(cost_rows["forecast_final_cost"], "")
        match = self.raw_rows(f"/purchase-orders/{po['id']}/match.csv")
        inv = next(r for r in match if r and r[0] == "INV-CC")
        self.assertEqual(inv[3], "cancelled")
        self.assertEqual(inv[2], "2027-01-21")

        # Restore every item; hand figures return in the exports.
        self.ok(f"/materials/{mat['id']}/restore", {"reason": ["real"]})
        self.ok(f"/site-diary/{diary['id']}/restore", {"reason": ["right"]})
        self.ok(f"/temporary-works/{rfi['id']}/restore", {"reason": ["not duplicate"]})
        self.ok(f"/cost-positions/{cost['id']}/restore", {"reason": ["stands"]})
        self.ok(f"/supplier-invoices/{invoice['id']}/restore", {"reason": ["stands"]})
        self.assertEqual(derived(), standing)
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])


if __name__ == "__main__":
    unittest.main()

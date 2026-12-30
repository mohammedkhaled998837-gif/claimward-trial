"""Agreed five together, import/export angle: each item arrives by
file, the same file is sent again, then a corrected file; nothing
doubles and exports match the screens.

Hand calculation first (Decimal): BOQ 300,000, retention 5%, advance
10% recovered at 10% of gross. Materials MAT-1 40 x 1,000 x 75% =
30,000 on site; reimport and a corrected-quantity file under the same
reference change nothing. Diary 2027-01-05 labor 10x8 idle 8 =
80/72/8, crane 1x8 idle 2 = 8/6/2; same and corrected files change
nothing. RFI-1 blocks B; same and corrected files change nothing.
Purchase lines cement 100x250 + sand 10x100 = 26,000 order total;
the same lines file again must not double it, a corrected cement
quantity must be refused by name; delivery/invoice 60 cement ->
payable 15,000. Claim work A40x1000 = 40,000 + materials 30,000 =
gross 70,000, retention 3,500, advance 7,000, net 59,500. Cost:
actual 60,000 + to-complete 210,000 = 270,000 forecast, remaining
230,000, margin 30,000, commitments 110,000, headroom 120,000.
"""

import json
import unittest
from decimal import Decimal
from typing import Any, cast

from claimward.domain import from_jsonable
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal

MAT_CSV = (
    b"reference,name,boq_code,unit,delivered_qty,installed_qty,"
    b"unit_value,contract_pct,recorded_on\n"
    b"MAT-1,Bricks,C,m2,40,0,1000,75,2027-01-04\n"
)
DIARY_CSV = (
    b"diary_date,weather,stopped_hours,work_done,resource_kind,"
    b"resource_name,count,hours_each,idle_hours\n"
    b"2027-01-05,clear,0,excavation,labor,carpenters,10,8,8\n"
    b"2027-01-05,clear,0,excavation,equipment,crane,1,8,2\n"
)
RFI_CSV = (
    b"reference,kind,submitted_date,due_date,revision,description,"
    b"third_party,blocked_items\n"
    b"RFI-1,rfi,2027-01-04,2027-01-06,,Beam depth,not_required,B\n"
)
LINES_CSV = b"description,unit,qty_ordered,unit_price\ncement,t,100,250\nsand,m3,10,100\n"


class WeekFiveImportExportTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self) -> None:
        self.store.close()

    def post(
        self,
        path: str,
        form: dict[str, list[str]] | None = None,
        files: dict[str, tuple[str, bytes]] | None = None,
    ) -> tuple[int, str, bytes, dict[str, str]]:
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return cast(
            "tuple[int, str, bytes, dict[str, str]]",
            self.app.handle("POST", path, form, files),
        )

    def ok(
        self,
        path: str,
        form: dict[str, list[str]] | None = None,
        files: dict[str, tuple[str, bytes]] | None = None,
    ) -> dict[str, str]:
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def refused(
        self,
        path: str,
        form: dict[str, list[str]],
        files: dict[str, tuple[str, bytes]],
        needle: str,
    ) -> None:
        status, _, payload, _ = self.post(path, form, files)
        self.assertIn(status, (200, 400), payload.decode())
        self.assertIn(needle, payload.decode())

    def csv_text(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, path)
        return payload.decode("utf-8-sig")

    def test_five_by_file_same_and_corrected_never_double(self) -> None:
        h = self.ok("/contracts", dict(CONTRACT_FORM, completion_date=["2027-01-08"]))
        cid = int(h["Location"].rsplit("/", 1)[1])
        s, _, pl, _ = self.post(
            f"/contracts/{cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(s, 200, pl.decode())
        pid = pl.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [pid]})

        # Materials by file: 30,000; same and corrected change nothing.
        self.ok(
            f"/contracts/{cid}/materials/import",
            {"encoding": ["utf-8"]},
            files={"materials_file": ("mat.csv", MAT_CSV)},
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("30000.00"))
        self.refused(
            f"/contracts/{cid}/materials/import",
            {"encoding": ["utf-8"]},
            {"materials_file": ("mat.csv", MAT_CSV)},
            "MAT-1",
        )
        self.refused(
            f"/contracts/{cid}/materials/import",
            {"encoding": ["utf-8"]},
            {"materials_file": ("mat.csv", MAT_CSV.replace(b",40,0,", b",50,0,"))},
            "MAT-1",
        )
        self.assertEqual(len(self.store.list_materials(cid)), 1)
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("30000.00"))

        # Diary by file: 80/72/8 and 8/6/2; same and corrected refused.
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/site-diary/import",
            {"encoding": ["utf-8"]},
            files={"diary_file": ("diary.csv", DIARY_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("1 imported", payload.decode())
        totals = self.store.site_diary_totals(cid)
        self.assertEqual(totals["labor_gross"], D("80"))
        self.assertEqual(totals["labor_productive"], D("72"))
        self.assertEqual(totals["equipment_gross"], D("8"))
        self.refused(
            f"/contracts/{cid}/site-diary/import",
            {"encoding": ["utf-8"]},
            {"diary_file": ("diary.csv", DIARY_CSV)},
            "0 imported",
        )
        self.refused(
            f"/contracts/{cid}/site-diary/import",
            {"encoding": ["utf-8"]},
            {"diary_file": ("diary.csv", DIARY_CSV.replace(b"carpenters,10", b"carpenters,12"))},
            "0 imported",
        )
        self.assertEqual(self.store.site_diary_totals(cid)["labor_gross"], D("80"))
        self.assertEqual(len(self.store.list_site_diary(cid)), 1)

        # RFI by file blocks B; same and corrected change nothing.
        self.ok(
            f"/contracts/{cid}/temporary-works/import",
            {"encoding": ["utf-8"]},
            files={"register_file": ("reg.csv", RFI_CSV)},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])
        self.refused(
            f"/contracts/{cid}/temporary-works/import",
            {"encoding": ["utf-8"]},
            {"register_file": ("reg.csv", RFI_CSV)},
            "RFI-1",
        )
        self.refused(
            f"/contracts/{cid}/temporary-works/import",
            {"encoding": ["utf-8"]},
            {"register_file": ("reg.csv", RFI_CSV.replace(b"2027-01-06", b"2027-01-09"))},
            "RFI-1",
        )
        rows = self.store.list_temporary_works(cid)
        self.assertEqual(len(rows), 1)
        self.assertEqual(str(rows[0]["due_date"]), "2027-01-06")

        # Purchase lines by file: 26,000; same file must not double.
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-1"],
                "supplier": ["sup"],
                "ordered_on": ["2027-01-04"],
                "payment_terms_days": ["14"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/import-lines",
            {"encoding": ["utf-8"]},
            files={"lines_file": ("lines.csv", LINES_CSV)},
        )
        self.assertEqual(self.store.purchase_match(po["id"])["po_total"], D("26000"))
        self.refused(
            f"/purchase-orders/{po['id']}/import-lines",
            {"encoding": ["utf-8"]},
            {"lines_file": ("lines.csv", LINES_CSV)},
            "cement",
        )
        self.refused(
            f"/purchase-orders/{po['id']}/import-lines",
            {"encoding": ["utf-8"]},
            {"lines_file": ("lines.csv", LINES_CSV.replace(b"cement,t,100", b"cement,t,120"))},
            "cement",
        )
        self.assertEqual(len(self.store.list_purchase_orders(cid)[0]["lines"]), 2)
        self.assertEqual(self.store.purchase_match(po["id"])["po_total"], D("26000"))
        cement = next(
            line for line in self.store.list_purchase_orders(cid)[0]["lines"] if line["description"] == "cement"
        )
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-1"], "delivered_on": ["2027-01-06"], f"qty_{cement['id']}": ["60"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-1"],
                "invoiced_on": ["2027-01-07"],
                f"qty_{cement['id']}": ["60"],
                f"price_{cement['id']}": ["250"],
            },
        )
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("15000"))

        # Claim: 40,000 work + 30,000 materials = 70,000 gross.
        h = self.ok(
            f"/contracts/{cid}/claims",
            {
                "period_from": ["2027-01-04"],
                "period_to": ["2027-01-08"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
            },
        )
        claim_id = int(h["Location"].rsplit("/", 1)[1])
        number = self.store.get_claim(claim_id)["number"]
        meas = (
            "claim_no,item_code,quantity_current,measured_date,location,notes\n"
            f"{number},A,40,2027-01-05,axis-a,excavation\n"
            f"{number},B,0,2027-01-05,axis-b,blocked by RFI-1\n"
            f"{number},C,0,2027-01-05,axis-c,no work\n"
        ).encode()
        self.ok(
            f"/claims/{claim_id}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("m.csv", meas)},
        )
        self.ok(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-01-08"]})
        self.ok(f"/claims/{claim_id}/certify", {"certificate_date": ["2027-01-08"]})
        claim = self.store.get_claim(claim_id)
        summary: dict[str, Any] = cast(
            "dict[str, Any]",
            from_jsonable(json.loads(claim["certified_snapshot_json"]))["summary"],
        )
        self.assertEqual(summary["gross_current"], D("70000.00"))
        self.assertEqual(summary["net_current"], D("59500.00"))

        # Cost position on screen; export carries the same figures.
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-1"],
                "as_of_date": ["2027-01-08"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["60000"],
                "cost_to_complete": ["210000"],
                "commitments_subcontract": ["60000"],
                "commitments_purchase": ["45000"],
                "commitments_other": ["5000"],
            },
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["remaining_value"], D("230000"))
        self.assertEqual(cost["margin"], D("30000"))
        self.assertEqual(cost["commitments_headroom"], D("120000"))

        self.assertIn("MAT-1", self.csv_text(f"/contracts/{cid}/materials.csv"))
        self.assertIn("30000", self.csv_text(f"/contracts/{cid}/materials.csv"))
        self.assertIn("carpenters", self.csv_text(f"/contracts/{cid}/site-diary.csv"))
        self.assertIn("RFI-1", self.csv_text(f"/contracts/{cid}/temporary-works.csv"))
        self.assertIn("cement", self.csv_text(f"/purchase-orders/{po['id']}/match.csv"))
        self.assertIn("15000", self.csv_text(f"/purchase-orders/{po['id']}/match.csv"))
        self.assertIn("270000", self.csv_text(f"/contracts/{cid}/cost-position.csv"))


if __name__ == "__main__":
    unittest.main()

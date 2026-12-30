"""Archived contract refuses create/correct/cancel on the agreed five.

Hand counts (sheet 3056), one row per screen before archiving:
materials claim cumulative 40*1000*75% = 30,000.00 on site 40;
diary 1 day labor 120/112/8 equipment 20/15/5; RFI-1 standing 1
awaiting 1 blocked [A, B]; cost forecast 95,000+180,000 = 275,000
commitments 110,000; PO-1 total 100*250 = 25,000 payable
min(100,60,80)*250 = 15,000 terms 30. After archiving every
create/correct/cancel on the five screens is refused by name and
every count reads the same. Cost position correction is a new
position; RFI correction is the decision endpoint.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal
MAT = {
    "reference": ["MAT-1"],
    "name": ["طوب Bricks"],
    "boq_code": ["C"],
    "unit": ["m2"],
    "delivered_qty": ["40"],
    "installed_qty": ["0"],
    "unit_value": ["1000"],
    "contract_pct": ["75"],
    "recorded_on": ["2027-01-04"],
}
DAY1 = {
    "diary_date": ["2027-01-05"],
    "weather": ["clear"],
    "stopped_hours": ["0"],
    "work_done": ["excavation axis A"],
    "resources": ["labor|carpenters|10|8|8\nlabor|steel fixers|5|8|0\nequipment|crane|1|8|2\nequipment|mixer|2|6|3"],
}
RFI = {
    "reference": ["RFI-1"],
    "kind": ["rfi"],
    "submitted_date": ["2027-01-04"],
    "due_date": ["2027-01-06"],
    "revision": [""],
    "description": ["Beam depth at grid B"],
    "third_party": ["not_required"],
    "blocked_items": ["A,B"],
}
COST = {
    "reference": ["CP-1"],
    "as_of_date": ["2027-02-01"],
    "currency": ["جنيه مصري EGP"],
    "actual_cost": ["95000"],
    "cost_to_complete": ["180000"],
    "commitments_subcontract": ["60000"],
    "commitments_purchase": ["45000"],
    "commitments_other": ["5000"],
}


class WeekFiveArchive3056Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def ok(self, path, form=None, files=None):
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def refused(self, label, response):
        status, _, payload, _ = response
        text = payload.decode()
        self.assertEqual(status, 400, f"{label}: {text}")
        self.assertIn("archived", text, label)
        self.assertIn("Nothing was saved", text, label)

    def build_five(self):
        cid = self.cid
        self.ok(f"/contracts/{cid}/materials", dict(MAT))
        self.ok(f"/contracts/{cid}/site-diary", dict(DAY1))
        self.ok(f"/contracts/{cid}/temporary-works", dict(RFI))
        self.ok(f"/contracts/{cid}/cost-positions", dict(COST))
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-1"],
                "supplier": ["مورد الأسمنت"],
                "ordered_on": ["2027-01-02"],
                "payment_terms_days": ["30"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["cement"], "unit": ["bag"], "qty_ordered": ["100"], "unit_price": ["250"]},
        )
        line = self.store.list_purchase_orders(cid)[0]["lines"][0]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-1"], "delivered_on": ["2027-01-04"], f"qty_{line['id']}": ["60"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-1"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{line['id']}": ["80"],
                f"price_{line['id']}": ["260"],
            },
        )
        return po["id"], line["id"]

    def counts(self, po_id):
        cid = self.cid
        mat = self.store.materials_totals(cid)
        diary = self.store.site_diary_totals(cid)
        rfi = self.store.temporary_works_totals(cid, as_of="2027-01-07")
        cost = self.store.cost_position_summary(cid)
        match = self.store.purchase_match(po_id)
        return {
            "mat_rows": len(self.store.list_materials(cid)),
            "mat_on_site": mat["on_site_qty"],
            "mat_claim_cum": mat["claim_cum"],
            "diary_days": diary["days"],
            "diary_labor": (diary["labor_gross"], diary["labor_productive"], diary["labor_idle"]),
            "diary_equip": (diary["equipment_gross"], diary["equipment_productive"], diary["equipment_idle"]),
            "rfi_rows": len(self.store.list_temporary_works(cid)),
            "rfi_standing": rfi["standing"],
            "rfi_awaiting": rfi["awaiting_pm"],
            "rfi_blocked": self.store.blocked_boq_items(cid),
            "cost_rows": len(self.store.list_cost_positions(cid)),
            "cost_forecast": cost["forecast_final_cost"],
            "cost_commitments": cost["commitments_total"],
            "po_rows": len(self.store.list_purchase_orders(cid)),
            "po_total": match["po_total"],
            "po_payable": match["payable_total"],
            "po_terms": self.store.list_purchase_orders(cid)[0]["payment_terms_days"],
        }

    def test_archived_refuses_create_correct_cancel_on_five(self):
        cid = self.cid
        po_id, line_id = self.build_five()
        before = self.counts(po_id)
        self.assertEqual(before["mat_claim_cum"], D("30000.00"))
        self.assertEqual(before["mat_on_site"], D("40"))
        self.assertEqual(before["diary_days"], 1)
        self.assertEqual(before["diary_labor"], (D("120"), D("112"), D("8")))
        self.assertEqual(before["diary_equip"], (D("20"), D("15"), D("5")))
        self.assertEqual(before["rfi_standing"], 1)
        self.assertEqual(before["rfi_awaiting"], 1)
        self.assertEqual(before["rfi_blocked"], ["A", "B"])
        self.assertEqual(before["cost_forecast"], D("275000"))
        self.assertEqual(before["cost_commitments"], D("110000"))
        self.assertEqual(before["po_total"], D("25000"))
        self.assertEqual(before["po_payable"], D("15000"))
        self.assertEqual(before["po_terms"], 30)

        mat_id = self.store.list_materials(cid)[0]["id"]
        diary_id = self.store.list_site_diary(cid)[0]["id"]
        rfi_id = self.store.list_temporary_works(cid)[0]["id"]
        cost_id = self.store.list_cost_positions(cid)[0]["id"]
        match = self.store.purchase_match(po_id)
        dn_id = match["deliveries"][0]["id"]
        inv_id = match["invoices"][0]["id"]

        self.ok(f"/contracts/{cid}/archive", {"archived": ["1"], "reason": ["أرشفة 3056"]})

        attempts = [
            ("materials create", f"/contracts/{cid}/materials", dict(MAT, reference=["MAT-2"])),
            (
                "materials correct",
                f"/materials/{mat_id}/correct",
                dict(MAT, installed_qty=["10"], reason=["installed"]),
            ),
            ("materials cancel", f"/materials/{mat_id}/cancel", {"reason": ["wrong entry"]}),
            ("diary create", f"/contracts/{cid}/site-diary", dict(DAY1, diary_date=["2027-01-06"])),
            (
                "diary correct",
                f"/site-diary/{diary_id}/correct",
                dict(DAY1, weather=["rain"], reason=["weather fixed"]),
            ),
            ("diary cancel", f"/site-diary/{diary_id}/cancel", {"reason": ["recorded twice"]}),
            ("rfi create", f"/contracts/{cid}/temporary-works", dict(RFI, reference=["RFI-2"])),
            (
                "rfi decision",
                f"/temporary-works/{rfi_id}/decision",
                {"decision": ["approved"], "decision_date": ["2027-01-07"]},
            ),
            ("rfi cancel", f"/temporary-works/{rfi_id}/cancel", {"reason": ["withdrawn"]}),
            ("cost create", f"/contracts/{cid}/cost-positions", dict(COST, reference=["CP-2"])),
            ("cost cancel", f"/cost-positions/{cost_id}/cancel", {"reason": ["superseded"]}),
            (
                "po create",
                f"/contracts/{cid}/purchase-orders",
                {
                    "reference": ["PO-2"],
                    "supplier": ["x"],
                    "ordered_on": ["2027-01-03"],
                    "payment_terms_days": ["30"],
                },
            ),
            (
                "po correct terms",
                f"/purchase-orders/{po_id}/correct",
                {"payment_terms_days": ["45"], "reason": ["supplier agreed"]},
            ),
            ("po cancel", f"/purchase-orders/{po_id}/cancel", {"reason": ["order dropped"]}),
            (
                "po add line",
                f"/purchase-orders/{po_id}/lines",
                {"description": ["steel"], "unit": ["t"], "qty_ordered": ["10"], "unit_price": ["40000"]},
            ),
            (
                "po delivery",
                f"/purchase-orders/{po_id}/deliveries",
                {"reference": ["DN-2"], "delivered_on": ["2027-01-05"], f"qty_{line_id}": ["10"]},
            ),
            (
                "po invoice",
                f"/purchase-orders/{po_id}/invoices",
                {
                    "reference": ["INV-2"],
                    "invoiced_on": ["2027-01-07"],
                    f"qty_{line_id}": ["10"],
                    f"price_{line_id}": ["250"],
                },
            ),
            ("delivery cancel", f"/deliveries/{dn_id}/cancel", {"reason": ["counted twice"]}),
            ("invoice cancel", f"/supplier-invoices/{inv_id}/cancel", {"reason": ["wrong invoice"]}),
        ]
        for label, path, form in attempts:
            self.refused(label, self.post(path, form))
            self.assertEqual(self.counts(po_id), before, label)

        imports = [
            (
                "materials import",
                f"/contracts/{cid}/materials/import",
                {
                    "materials_file": (
                        "mat.csv",
                        b"reference,name,boq_code,unit,delivered_qty,installed_qty,unit_value,contract_pct,recorded_on\nMAT-9,Sand,A,m3,10,0,200,50,2027-01-05\n",
                    )
                },
            ),
            (
                "diary import",
                f"/contracts/{cid}/site-diary/import",
                {
                    "diary_file": (
                        "diary.csv",
                        b"diary_date,weather,stopped_hours,work_done,resource_kind,resource_name,count,hours_each,idle_hours\n2027-01-08,clear,0,work,labor,crew,2,8,0\n",
                    )
                },
            ),
            (
                "rfi import",
                f"/contracts/{cid}/temporary-works/import",
                {
                    "register_file": (
                        "reg.csv",
                        b"reference,kind,submitted_date,due_date,revision,description,third_party,blocked_items\nRFI-9,rfi,2027-01-06,2027-01-09,,Grid,not_required,A\n",
                    )
                },
            ),
            (
                "po import lines",
                f"/purchase-orders/{po_id}/import-lines",
                {"lines_file": ("lines.csv", b"description,unit,qty_ordered,unit_price\nsand,m3,10,100\n")},
            ),
        ]
        for label, path, files in imports:
            self.refused(label, self.post(path, {"encoding": ["utf-8"]}, files=files))
            self.assertEqual(self.counts(po_id), before, label)

        # Unarchive: the same create works again, count moves by one.
        self.ok(f"/contracts/{cid}/archive", {"archived": ["0"], "reason": ["رجوع 3056"]})
        self.ok(f"/contracts/{cid}/materials", dict(MAT, reference=["MAT-2"]))
        self.assertEqual(len(self.store.list_materials(cid)), 2)


if __name__ == "__main__":
    unittest.main()

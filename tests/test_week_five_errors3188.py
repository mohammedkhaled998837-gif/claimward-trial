"""Agreed-five week, then every error path through the screen.

Hand calculation first: the five-week ends with materials claim
cumulative 6,000.00, diary 1 entry labor 96/80 equipment 16/12,
nothing blocked, cost forecast 270,000 margin 30,000 remaining
239,000 commitments 60,000 headroom 179,000, purchase order total
20,000 payable 15,000 on 1 line, 2 claims claim 2 net 7,650.00.
Each invalid write below must refuse naming the problem and save
nothing, so every number stays. A cost position in another
currency is recorded but not converted: margin and headroom are
undefined (None), never computed across currencies. Valid writes
afterwards still work: materials installed 31 -> (60-31)x250x80%
= 5,800; a second diary day labor 4x8=32 -> totals 128/112; a
fresh RFI blocks A until approved; a new cost position
65,000+205,000 = 270,000 final, margin 30,000; delivery of 5 more
rolls (received 65, invoiced 70, ordered 80) -> payable
65x250 = 16,250.
"""

from decimal import Decimal

from tests.test_week_five3049 import MAT, WeekFiveTest

D = Decimal
DIARY = {
    "diary_date": ["2027-01-08"],
    "weather": ["clear"],
    "stopped_hours": ["0"],
    "work_done": ["error paths"],
    "resources": ["labor|crew|12|8|16"],
}
TW = {
    "reference": ["RFI-ERR"],
    "kind": ["rfi"],
    "submitted_date": ["2027-01-08"],
    "due_date": ["2027-01-10"],
    "revision": [""],
    "description": ["error paths"],
    "third_party": ["not_required"],
    "blocked_items": ["A"],
}
COST = {
    "reference": ["CP-ERR"],
    "as_of_date": ["2027-01-08"],
    "currency": ["جنيه مصري EGP"],
    "actual_cost": ["60000"],
    "cost_to_complete": ["210000"],
    "commitments_subcontract": ["0"],
    "commitments_purchase": ["0"],
    "commitments_other": ["0"],
}


class WeekFiveErrorsTest(WeekFiveTest):
    def refused(self, path: str, form: dict[str, list[str]]) -> None:
        status, _, payload, _ = self.post(path, form)
        self.assertEqual(status, 400, payload.decode())
        self.assertTrue(
            "refused" in payload.decode() or "nothing" in payload.decode(),
            payload.decode(),
        )

    def test_error_paths_save_nothing(self) -> None:
        super().test_five_together_one_week()
        cid = int(self.store.list_contracts()[0]["id"])
        po = self.store.list_purchase_orders(cid)[0]
        line_id = po["lines"][0]["id"]

        # 1. Materials on site.
        self.refused(f"/contracts/{cid}/materials", dict(MAT, reference=["MAT-E1"], installed_qty=["70"]))
        self.refused(f"/contracts/{cid}/materials", dict(MAT, reference=["MAT-E2"], contract_pct=["101"]))
        self.refused(f"/contracts/{cid}/materials", dict(MAT))
        self.refused(f"/contracts/{cid}/materials", dict(MAT, reference=["MAT-E3"], unit_value=[""]))
        self.refused(
            f"/contracts/{cid}/materials",
            dict(MAT, reference=["MAT-E4"], delivered_qty=["-5"], installed_qty=["0"]),
        )

        # 2. Site diary.
        self.refused(f"/contracts/{cid}/site-diary", dict(DIARY, resources=["labor|crew|12|8|200"]))
        self.refused(f"/contracts/{cid}/site-diary", dict(DIARY, diary_date=["2027-02-29"]))
        self.refused(f"/contracts/{cid}/site-diary", dict(DIARY, weather=[""]))
        self.refused(f"/contracts/{cid}/site-diary", dict(DIARY, diary_date=["2027-01-05"]))
        self.refused(f"/contracts/{cid}/site-diary", dict(DIARY, stopped_hours=["-1"]))

        # 3. RFI / submittals / drawings.
        self.refused(f"/contracts/{cid}/temporary-works", dict(TW, reference=["RFI-FIVE"]))
        self.refused(f"/contracts/{cid}/temporary-works", dict(TW, blocked_items=["ZZ"]))
        self.refused(f"/contracts/{cid}/temporary-works", dict(TW, reference=[""]))
        self.refused(f"/contracts/{cid}/temporary-works", dict(TW, due_date=["2027-01-01"]))

        # 4. Cost to complete.
        self.refused(f"/contracts/{cid}/cost-positions", dict(COST, reference=["CP-FIVE"]))
        self.refused(f"/contracts/{cid}/cost-positions", dict(COST, actual_cost=["-1"]))
        self.refused(f"/contracts/{cid}/cost-positions", dict(COST, cost_to_complete=[""]))
        self.refused(f"/contracts/{cid}/cost-positions", dict(COST, commitments_other=["-5"]))

        # 5. Purchase orders, three-way.
        self.refused(
            f"/contracts/{cid}/purchase-orders",
            {"reference": ["PO-FIVE"], "supplier": ["s"], "ordered_on": ["2027-01-08"], "payment_terms_days": ["14"]},
        )
        self.refused(
            f"/contracts/{cid}/purchase-orders",
            {"reference": ["PO-E1"], "supplier": [""], "ordered_on": ["2027-01-08"], "payment_terms_days": ["14"]},
        )
        self.refused(
            f"/contracts/{cid}/purchase-orders",
            {"reference": ["PO-E2"], "supplier": ["s"], "ordered_on": ["2027-01-08"], "payment_terms_days": ["-3"]},
        )
        # Same line identity (description + unit) as the recorded
        # line, even in another letter case: the order total must
        # never double, on screen exactly as on import.
        self.refused(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["ROLLS"], "unit": ["Roll"], "qty_ordered": ["10"], "unit_price": ["250"]},
        )
        self.refused(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["other"], "unit": ["roll"], "qty_ordered": ["0"], "unit_price": ["250"]},
        )
        self.refused(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-E1"], "delivered_on": ["2027-01-08"], f"qty_{line_id}": ["-5"]},
        )
        self.refused(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-FIVE"], "delivered_on": ["2027-01-08"], f"qty_{line_id}": ["5"]},
        )
        self.refused(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-FIVE"],
                "invoiced_on": ["2027-01-08"],
                f"qty_{line_id}": ["5"],
                f"price_{line_id}": ["250"],
            },
        )
        self.refused(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-E1"],
                "invoiced_on": ["2027-01-08"],
                f"qty_{line_id}": ["5"],
                f"price_{line_id}": ["-1"],
            },
        )

        # Nothing moved: every hand-calculated number stands.
        self.assertEqual(len(self.store.list_materials(cid)), 1)
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("6000.00"))
        self.assertEqual(len(self.store.list_site_diary(cid)), 1)
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("96"), D("80")))
        self.assertEqual((totals["equipment_gross"], totals["equipment_productive"]), (D("16"), D("12")))
        self.assertEqual(len(self.store.list_temporary_works(cid)), 2)
        self.assertEqual(self.store.blocked_boq_items(cid), [])
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("270000.00"))
        self.assertEqual(cost["margin"], D("30000.00"))
        self.assertEqual(cost["remaining_value"], D("239000.00"))
        self.assertEqual(cost["commitments_headroom"], D("179000.00"))
        self.assertEqual(len(self.store.list_purchase_orders(cid)), 1)
        match = self.store.purchase_match(po["id"])
        self.assertEqual(len(match["lines"]), 1)
        self.assertEqual(match["po_total"], D("20000.00"))
        self.assertEqual(match["payable_total"], D("15000.00"))
        claims = self.store.list_claims(cid)
        self.assertEqual(len(claims), 2)
        self.assertEqual(self.summary(int(claims[-1]["id"]))["net_current"], D("7650.00"))

        # Another currency: recorded, never converted silently.
        self.ok(f"/contracts/{cid}/cost-positions", dict(COST, currency=["USD"]))
        cost = self.store.cost_position_summary(cid)
        self.assertFalse(cost["converted"])
        self.assertIsNone(cost["margin"])
        self.assertIsNone(cost["commitments_headroom"])

        # Valid writes still work after every refusal.
        mat = self.store.list_materials(cid)[0]
        self.ok(f"/materials/{mat['id']}/correct", dict(MAT, installed_qty=["31"], reason=["one more installed"]))
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("5800.00"))
        self.ok(f"/contracts/{cid}/site-diary", dict(DIARY, resources=["labor|crew|4|8|0"]))
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("128"), D("112")))
        self.ok(f"/contracts/{cid}/temporary-works", dict(TW))
        self.assertEqual(self.store.blocked_boq_items(cid), ["A"])
        rfi = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "RFI-ERR")
        self.refused(
            f"/temporary-works/{rfi['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-01"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["A"])
        self.ok(
            f"/temporary-works/{rfi['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-09"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), [])
        self.refused(
            f"/temporary-works/{rfi['id']}/decision",
            {"decision": ["rejected"], "decision_date": ["2027-01-10"]},
        )
        self.ok(
            f"/contracts/{cid}/cost-positions",
            dict(
                COST,
                reference=["CP-ERR2"],
                as_of_date=["2027-01-09"],
                actual_cost=["65000"],
                cost_to_complete=["205000"],
            ),
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("270000.00"))
        self.assertEqual(cost["margin"], D("30000.00"))
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-ERR2"], "delivered_on": ["2027-01-09"], f"qty_{line_id}": ["5"]},
        )
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("16250.00"))

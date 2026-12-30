"""Audit guard contexts: built once, copied, still isolated.

Hand calculation first (Decimal): BOQ 300,000. Materials 40
delivered, 10 installed, unit 300, contract 75% -> on site 30,
claim cum 30x300x75% = 6,750.00. Diary labor 12x8 idle 6 =
96/90, equipment 3x8 idle 4 = 24/20. RFI blocks B. Cost actual
70,000 + to complete 190,000 = 260,000 forecast, margin 40,000,
commitments 25,000+10,000+5,000 = 40,000, remaining value
300,000, headroom 260,000. Purchase 50x400 = 20,000; 30
received and invoiced at 400 -> payable 12,000.

The dedup-registers audit guard opens one context per register
(143).  Each context used to build a fresh Store -- full schema
plus every migration -- then a contract and a BOQ import, which
made the guard the slowest file in the suite.  Contexts must
copy one built template instead: migrations run once however
many contexts open, and a copy is still isolated, so an entry
recorded in one context is absent from the next and the five
totals above come out of a copied context unchanged.
"""

import unittest
from decimal import Decimal
from unittest import mock

import claimward.store as store_module
import tests.test_dedup_registers_audit3337 as audit

D = Decimal


class AuditSpeed3369Test(unittest.TestCase):
    def test_contexts_copy_one_template_and_stay_isolated(self) -> None:
        audit.reset_template()
        real = store_module.apply_migrations
        with mock.patch.object(store_module, "apply_migrations", wraps=real) as migrations:
            first = audit.Ctx()
            week = audit.Ctx()
            third = audit.Ctx()
        self.assertEqual(migrations.call_count, 1)
        try:
            self.assertEqual(first.cid, week.cid)

            # Isolation: a material in the first context is absent
            # from the copied week context.
            status, _, payload, _ = first.post(
                f"/contracts/{first.cid}/materials",
                {
                    "reference": "MAT-3369-ISO",
                    "name": "rolls",
                    "boq_code": "B",
                    "unit": "roll",
                    "delivered_qty": "5",
                    "installed_qty": "0",
                    "unit_value": "100",
                    "contract_pct": "50",
                    "recorded_on": "2027-01-05",
                },
            )
            self.assertEqual(status, 303, payload.decode())
            self.assertEqual(len(first.store.list_materials(first.cid)), 1)
            self.assertEqual(week.store.list_materials(week.cid), [])

            cid = week.cid

            def ok(path: str, form: dict[str, str]) -> None:
                status, _, payload, _ = week.post(path, form)
                self.assertEqual(status, 303, payload.decode())

            # 1. Materials on site.
            ok(
                f"/contracts/{cid}/materials",
                {
                    "reference": "MAT-3369",
                    "name": "rolls",
                    "boq_code": "B",
                    "unit": "roll",
                    "delivered_qty": "40",
                    "installed_qty": "10",
                    "unit_value": "300",
                    "contract_pct": "75",
                    "recorded_on": "2027-01-05",
                },
            )
            self.assertEqual(week.store.materials_totals(cid)["claim_cum"], D("6750.00"))

            # 2. Site diary.
            ok(
                f"/contracts/{cid}/site-diary",
                {
                    "diary_date": "2027-01-05",
                    "weather": "clear",
                    "stopped_hours": "0",
                    "work_done": "excavation",
                    "resources": "labor|crew|12|8|6\nequipment|crane|3|8|4",
                },
            )
            totals = week.store.site_diary_totals(cid)
            self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("96"), D("90")))
            self.assertEqual((totals["equipment_gross"], totals["equipment_productive"]), (D("24"), D("20")))

            # 3. RFI blocks B.
            ok(
                f"/contracts/{cid}/temporary-works",
                {
                    "reference": "RFI-3369",
                    "kind": "rfi",
                    "submitted_date": "2027-01-04",
                    "due_date": "2027-01-06",
                    "revision": "",
                    "description": "concrete grade",
                    "third_party": "not_required",
                    "blocked_items": "B",
                },
            )
            self.assertEqual(week.store.blocked_boq_items(cid), ["B"])

            # 4. Cost to complete.
            ok(
                f"/contracts/{cid}/cost-positions",
                {
                    "reference": "CP-3369",
                    "as_of_date": "2027-01-06",
                    "currency": "جنيه مصري EGP",
                    "actual_cost": "70000",
                    "cost_to_complete": "190000",
                    "commitments_subcontract": "25000",
                    "commitments_purchase": "10000",
                    "commitments_other": "5000",
                },
            )
            cost = week.store.cost_position_summary(cid)
            self.assertEqual(cost["forecast_final_cost"], D("260000"))
            self.assertEqual(cost["margin"], D("40000"))
            self.assertEqual(cost["commitments_total"], D("40000"))
            self.assertEqual(cost["commitments_headroom"], D("260000"))

            # 5. Purchase order three-way match.
            ok(
                f"/contracts/{cid}/purchase-orders",
                {
                    "reference": "PO-3369",
                    "supplier": "supplier",
                    "ordered_on": "2027-01-04",
                    "payment_terms_days": "10",
                },
            )
            po = week.store.list_purchase_orders(cid)[0]
            ok(
                f"/purchase-orders/{po['id']}/lines",
                {"description": "rolls", "unit": "roll", "qty_ordered": "50", "unit_price": "400"},
            )
            line_id = week.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
            ok(
                f"/purchase-orders/{po['id']}/deliveries",
                {"reference": "DN-3369", "delivered_on": "2027-01-05", f"qty_{line_id}": "30"},
            )
            ok(
                f"/purchase-orders/{po['id']}/invoices",
                {
                    "reference": "INV-3369",
                    "invoiced_on": "2027-01-08",
                    f"qty_{line_id}": "30",
                    f"price_{line_id}": "400",
                },
            )
            match = week.store.purchase_match(po["id"])
            self.assertEqual(match["po_total"], D("20000"))
            self.assertEqual(match["payable_total"], D("12000"))

            # The third copy saw none of the week's entries.
            self.assertEqual(third.store.list_materials(third.cid), [])
            self.assertEqual(third.store.blocked_boq_items(third.cid), [])
        finally:
            first.store.close()
            week.store.close()
            third.store.close()

    def test_parse_forms_reads_only_the_forms(self) -> None:
        page = (
            "<nav>" + "<a href='/x'>link</a>" * 500 + "</nav>"
            "<form action='/contracts/1/materials' method='post'>"
            "<input type='hidden' name='csrf_token' value='t'>"
            "<input name='reference' required>"
            "<select name='kind' required><option value=''>choose</option>"
            "<option value='rfi'>RFI</option></select>"
            "<textarea name='description'></textarea>"
            "<input type='checkbox' name='flag'>"
            "</form>"
            "<p>entry card text</p>"
            "<form action='/materials/1/cancel' method='post'>"
            "<input name='reason' required></form>"
        )
        forms = audit.parse_forms(page)
        self.assertEqual([f["action"] for f in forms], ["/contracts/1/materials", "/materials/1/cancel"])
        self.assertEqual(
            [f["name"] for f in forms[0]["fields"]],
            ["csrf_token", "reference", "kind", "description", "flag"],
        )
        self.assertEqual(forms[0]["fields"][2]["options"], ["", "rfi"])
        self.assertTrue(forms[0]["fields"][1]["required"])
        self.assertEqual(audit.parse_forms("<p>no forms</p>"), [])


if __name__ == "__main__":
    unittest.main()

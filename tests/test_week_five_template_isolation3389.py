"""Audit template copies: isolated, built once, closed cleanly.

Hand calculation first (Decimal): BOQ 300,000. Materials 50
delivered, 20 installed, unit 200, contract 80% -> on site 30,
claim cum 30x200x80% = 4,800.00. Diary labor 10x8 idle 4 =
80/76, equipment 2x8 idle 2 = 16/14. RFI blocks B. Cost actual
80,000 + to complete 160,000 = 240,000 forecast, margin 60,000,
commitments 20,000+10,000+10,000 = 40,000, headroom 260,000.
Purchase 40x500 = 20,000; 25 received and invoiced at 500 ->
payable 12,500.

The audit guard copies one built template per register (3369).
Isolation angles that copy must survive: concurrent first
contexts still build the template once (migrations once, not
once per racing thread); resetting the template closes the old
one instead of abandoning its connection; a context closes its
copy idempotently; and mutating, archiving and closing one
copy leaves the template and later copies pristine, so the
five totals above come out of a later copy unchanged.
"""

import threading
import time
import unittest
from decimal import Decimal
from unittest import mock

import claimward.store as store_module
import tests.test_dedup_registers_audit3337 as audit

D = Decimal


def reset_template() -> None:
    reset = getattr(audit, "reset_template", None)
    if reset is not None:
        reset()
    else:
        audit._TEMPLATE = None


class TemplateIsolation3389Test(unittest.TestCase):
    def test_concurrent_first_contexts_build_template_once(self) -> None:
        reset_template()
        real = store_module.apply_migrations

        def slow(conn: object) -> None:
            time.sleep(0.05)
            real(conn)

        barrier = threading.Barrier(8)
        contexts: list[audit.Ctx] = []
        errors: list[BaseException] = []

        def open_context() -> None:
            try:
                barrier.wait(timeout=10)
                contexts.append(audit.Ctx())
            except BaseException as exc:  # noqa: BLE001 - reported below
                errors.append(exc)

        with mock.patch.object(store_module, "apply_migrations", side_effect=slow) as migrations:
            threads = [threading.Thread(target=open_context) for _ in range(8)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=30)
        try:
            self.assertEqual(errors, [])
            self.assertEqual(len(contexts), 8)
            self.assertEqual(migrations.call_count, 1)
            self.assertEqual({ctx.cid for ctx in contexts}, {contexts[0].cid})
        finally:
            for ctx in contexts:
                ctx.store.close()

    def test_reset_closes_old_template_and_copy_close_is_idempotent(self) -> None:
        self.assertTrue(
            hasattr(audit, "reset_template"),
            "resetting the template must close the old one explicitly",
        )
        first = audit.Ctx()
        old_store = audit._TEMPLATE[0]
        audit.reset_template()
        with self.assertRaises(Exception):
            old_store.conn.execute("SELECT 1")
        # A context closes its own copy, twice is harmless, and
        # closing a copy never closes the template.
        first.close()
        first.close()
        week = audit.Ctx()
        try:
            self.assertEqual(week.store.get_contract(week.cid)["id"], week.cid)
        finally:
            week.close()

    def test_mutated_archived_closed_copy_leaves_later_copy_pristine(self) -> None:
        poison = audit.Ctx()
        status, _, payload, _ = poison.post(
            f"/contracts/{poison.cid}/materials",
            {
                "reference": "MAT-3389-POISON",
                "name": "rolls",
                "boq_code": "B",
                "unit": "roll",
                "delivered_qty": "99",
                "installed_qty": "0",
                "unit_value": "999",
                "contract_pct": "100",
                "recorded_on": "2027-01-05",
            },
        )
        self.assertEqual(status, 303, payload.decode())
        poison.store.conn.execute("UPDATE contracts SET archived = 1")
        poison.store.conn.commit()
        poison.store.close()

        week = audit.Ctx()
        try:
            self.assertFalse(week.store.get_contract(week.cid).get("archived"))
            self.assertEqual(week.store.list_materials(week.cid), [])
            cid = week.cid

            def ok(path: str, form: dict[str, str]) -> None:
                status, _, payload, _ = week.post(path, form)
                self.assertEqual(status, 303, payload.decode())

            ok(
                f"/contracts/{cid}/materials",
                {
                    "reference": "MAT-3389",
                    "name": "rolls",
                    "boq_code": "B",
                    "unit": "roll",
                    "delivered_qty": "50",
                    "installed_qty": "20",
                    "unit_value": "200",
                    "contract_pct": "80",
                    "recorded_on": "2027-01-05",
                },
            )
            self.assertEqual(week.store.materials_totals(cid)["claim_cum"], D("4800.00"))

            ok(
                f"/contracts/{cid}/site-diary",
                {
                    "diary_date": "2027-01-05",
                    "weather": "clear",
                    "stopped_hours": "0",
                    "work_done": "excavation",
                    "resources": "labor|crew|10|8|4\nequipment|crane|2|8|2",
                },
            )
            totals = week.store.site_diary_totals(cid)
            self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("80"), D("76")))
            self.assertEqual((totals["equipment_gross"], totals["equipment_productive"]), (D("16"), D("14")))

            ok(
                f"/contracts/{cid}/temporary-works",
                {
                    "reference": "RFI-3389",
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

            ok(
                f"/contracts/{cid}/cost-positions",
                {
                    "reference": "CP-3389",
                    "as_of_date": "2027-01-06",
                    "currency": "جنيه مصري EGP",
                    "actual_cost": "80000",
                    "cost_to_complete": "160000",
                    "commitments_subcontract": "20000",
                    "commitments_purchase": "10000",
                    "commitments_other": "10000",
                },
            )
            cost = week.store.cost_position_summary(cid)
            self.assertEqual(cost["forecast_final_cost"], D("240000"))
            self.assertEqual(cost["margin"], D("60000"))
            self.assertEqual(cost["commitments_total"], D("40000"))
            self.assertEqual(cost["commitments_headroom"], D("260000"))

            ok(
                f"/contracts/{cid}/purchase-orders",
                {
                    "reference": "PO-3389",
                    "supplier": "supplier",
                    "ordered_on": "2027-01-04",
                    "payment_terms_days": "10",
                },
            )
            po = week.store.list_purchase_orders(cid)[0]
            ok(
                f"/purchase-orders/{po['id']}/lines",
                {"description": "rolls", "unit": "roll", "qty_ordered": "40", "unit_price": "500"},
            )
            line_id = week.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
            ok(
                f"/purchase-orders/{po['id']}/deliveries",
                {"reference": "DN-3389", "delivered_on": "2027-01-05", f"qty_{line_id}": "25"},
            )
            ok(
                f"/purchase-orders/{po['id']}/invoices",
                {
                    "reference": "INV-3389",
                    "invoiced_on": "2027-01-08",
                    f"qty_{line_id}": "25",
                    f"price_{line_id}": "500",
                },
            )
            match = week.store.purchase_match(po["id"])
            self.assertEqual(match["po_total"], D("20000"))
            self.assertEqual(match["payable_total"], D("12500"))
        finally:
            week.store.close()


if __name__ == "__main__":
    unittest.main()

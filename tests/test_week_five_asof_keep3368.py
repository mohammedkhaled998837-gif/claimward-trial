"""Agreed five in one week: actions keep the entered RFI as-of.

Hand calculation first (Decimal): materials 60 delivered, 15
installed, unit 200 at 80%: on site 45, claim cum 45 x 200 x 80%
= 7,200.00. Diary labor 12x8 idle 24 = 96/72, equipment 4x8 idle
8 = 32/24, second day labor 3x8 = 24/24: totals 2 days, labor
120/96, equipment 32/24. Cost actual 70,000 + to-complete
150,000 = 220,000 forecast, margin 80,000, commitments 40,000,
headroom 260,000. Purchase 40 x 500 ordered, 25 delivered and
invoiced at 500: payable 12,500 due 2027-01-07 + 14 days =
2027-01-21.

RFI A due 2027-02-12 blocks B, RFI B due 2027-02-08 blocks C.
Viewed as of the entered 2027-02-10: standing 2, awaiting 2,
overdue 1 (B only), blocked B,C. Every action taken from that
screen — decision, cancel, restore, create, and an error's
back link — must keep the entered as-of; dropping it silently
re-judges overdue as of today. After approving A, cancelling
and restoring B, and creating RFI C due 2027-02-01 blocking B,
judged at 2027-02-10: standing 3, approved 1, awaiting 2,
overdue 2 (B and C), blocked B,C.
"""

import re
import unittest
from decimal import Decimal
from typing import Any, cast

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal
AS_OF = "2027-02-10"


class WeekFiveAsofKeepTest(unittest.TestCase):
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
        return cast(
            "tuple[int, str, bytes, dict[str, str]]",
            self.app.handle("POST", path, form, files),
        )

    def ok(self, path: str, form: dict[str, list[str]] | None = None) -> dict[str, str]:
        status, _, payload, headers = self.post(path, form)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def get(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode("utf-8-sig")

    def assert_keeps_as_of(self, headers: dict[str, str], cid: int) -> str:
        location = headers["Location"]
        self.assertEqual(
            location,
            f"/contracts/{cid}/temporary-works?as_of={AS_OF}",
            "action redirect drops the entered as-of date",
        )
        screen = self.get(location)
        self.assertIn(f"(as of {AS_OF})", screen)
        return screen

    def test_actions_keep_entered_as_of_on_the_five(self) -> None:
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

        # 1. Materials: claim cum 7,200.00.
        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-3368"],
                "name": ["أسمنت أسبوع"],
                "boq_code": ["B"],
                "unit": ["طن"],
                "delivered_qty": ["60"],
                "installed_qty": ["15"],
                "unit_value": ["200"],
                "contract_pct": ["80"],
                "recorded_on": ["2027-02-01"],
            },
        )
        totals = self.store.materials_totals(cid)
        self.assertEqual((totals["standing"], totals["claim_cum"]), (1, D("7200.00")))
        self.assertIn("7,200.00", self.get(f"/contracts/{cid}/materials"))

        # 2. Diary: labor 120/96, equipment 32/24, 2 days.
        for day, work, resources in (
            ("2027-02-01", "صبة أسبوع", "labor|نجارين|12|8|24\nequipment|ونش|4|8|8"),
            ("2027-02-02", "حفر أسبوع", "labor|عمال|3|8|0"),
        ):
            self.ok(
                f"/contracts/{cid}/site-diary",
                {
                    "diary_date": [day],
                    "weather": ["مشمس"],
                    "stopped_hours": ["0"],
                    "work_done": [work],
                    "resources": [resources],
                },
            )
        diary = self.store.site_diary_totals(cid)
        self.assertEqual(
            (diary["days"], diary["labor_gross"], diary["labor_productive"]),
            (2, D("120"), D("96")),
        )
        self.assertIn("120", self.get(f"/contracts/{cid}/site-diary"))

        # 3. RFI at the entered as-of: overdue 1, blocked B,C.
        for ref, desc, due, blocked in (
            ("RFI-A3368", "اعتماد حديد", "2027-02-12", "B"),
            ("RFI-B3368", "عينة دهانات", "2027-02-08", "C"),
        ):
            self.ok(
                f"/contracts/{cid}/temporary-works",
                {
                    "reference": [ref],
                    "kind": ["rfi"],
                    "submitted_date": ["2027-02-01"],
                    "due_date": [due],
                    "revision": [""],
                    "description": [desc],
                    "third_party": ["not_required"],
                    "blocked_items": [blocked],
                },
            )
        rfi = self.store.temporary_works_totals(cid, as_of=AS_OF)
        self.assertEqual((rfi["standing"], rfi["awaiting_pm"], rfi["overdue"]), (2, 2, 1))
        self.assertEqual(self.store.blocked_boq_items(cid), ["B", "C"])
        screen = self.get(f"/contracts/{cid}/temporary-works?as_of={AS_OF}")
        self.assertIn(f"(as of {AS_OF})", screen)
        # Every POST form on the screen carries the entered as-of,
        # so submitting any of them can keep it.
        forms = re.findall(r"<form method='post'.*?</form>", screen, re.S)
        self.assertGreaterEqual(len(forms), 5)
        for form_html in forms:
            self.assertIn(
                f"<input type='hidden' name='as_of' value='{AS_OF}'>",
                form_html,
                "a form on the RFI screen does not carry the entered as-of",
            )
        rows = {r["reference"]: r["id"] for r in self.store.list_temporary_works(cid)}

        # Approve A from the as-of screen: redirect keeps as-of,
        # blocked frees B, overdue still 1 judged at 2027-02-10.
        headers = self.ok(
            f"/temporary-works/{rows['RFI-A3368']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-02-09"], "as_of": [AS_OF]},
        )
        screen = self.assert_keeps_as_of(headers, cid)
        self.assertIn("Blocked BOQ items now: <strong class='num'>C</strong>", screen)

        # Cancel then restore B: as-of kept both ways.
        headers = self.ok(
            f"/temporary-works/{rows['RFI-B3368']}/cancel",
            {"reason": ["اتأجلت"], "as_of": [AS_OF]},
        )
        screen = self.assert_keeps_as_of(headers, cid)
        self.assertIn("Blocked BOQ items now: <strong class='num'>none</strong>", screen)
        headers = self.ok(
            f"/temporary-works/{rows['RFI-B3368']}/restore",
            {"reason": ["رجعت"], "as_of": [AS_OF]},
        )
        self.assert_keeps_as_of(headers, cid)

        # Create C due before the as-of: overdue becomes 2.
        headers = self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-C3368"],
                "kind": ["submittal"],
                "submitted_date": ["2027-01-28"],
                "due_date": ["2027-02-01"],
                "revision": [""],
                "description": ["تقديم متأخر"],
                "third_party": ["not_required"],
                "blocked_items": ["B"],
                "as_of": [AS_OF],
            },
        )
        screen = self.assert_keeps_as_of(headers, cid)
        rfi = self.store.temporary_works_totals(cid, as_of=AS_OF)
        self.assertEqual(
            (rfi["standing"], rfi["approved"], rfi["awaiting_pm"], rfi["overdue"]),
            (3, 1, 2, 2),
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B", "C"])
        self.assertIn("Blocked BOQ items now: <strong class='num'>B, C</strong>", screen)

        # An error's back link keeps the as-of too, and nothing
        # was recorded by the refused decision.
        status, _, payload, _ = self.post(
            f"/temporary-works/{rows['RFI-B3368']}/decision",
            {"decision": ["approved"], "decision_date": ["not-a-date"], "as_of": [AS_OF]},
        )
        self.assertNotEqual(status, 303)
        self.assertIn(f"/contracts/{cid}/temporary-works?as_of={AS_OF}", payload.decode())
        rfi = self.store.temporary_works_totals(cid, as_of=AS_OF)
        self.assertEqual((rfi["approved"], rfi["awaiting_pm"]), (1, 2))

        # A garbage as-of is never carried into a redirect.
        headers = self.ok(
            f"/temporary-works/{rows['RFI-B3368']}/cancel",
            {"reason": ["إلغاء أخير"], "as_of": ["garbage"]},
        )
        self.assertEqual(headers["Location"], f"/contracts/{cid}/temporary-works")

        # 4. Cost: forecast 220,000, margin 80,000, headroom 260,000.
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["موقف تكلفة أسبوع"],
                "as_of_date": ["2027-02-10"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["70000"],
                "cost_to_complete": ["150000"],
                "commitments_subcontract": ["25000"],
                "commitments_purchase": ["15000"],
                "commitments_other": ["0"],
            },
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("220000"))
        self.assertEqual(cost["margin"], D("80000"))
        self.assertEqual(cost["commitments_headroom"], D("260000"))
        self.assertIn("220,000", self.get(f"/contracts/{cid}/cash-flow-forecasts"))

        # 5. Purchase: payable 12,500 due 2027-01-21.
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-3368"],
                "supplier": ["شركة مواد الأسبوع"],
                "ordered_on": ["2027-01-04"],
                "payment_terms_days": ["14"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {
                "description": ["حديد تسليح"],
                "unit": ["طن"],
                "qty_ordered": ["40"],
                "unit_price": ["500"],
            },
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-3368"], "delivered_on": ["2027-01-06"], f"qty_{line_id}": ["25"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-3368"],
                "invoiced_on": ["2027-01-07"],
                f"qty_{line_id}": ["25"],
                f"price_{line_id}": ["500"],
            },
        )
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("12500"))
        screen = self.get(f"/contracts/{cid}/purchase-orders")
        self.assertIn("12,500", screen)
        self.assertIn("2027-01-21", screen)

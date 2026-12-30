"""Agreed five in one week: action redirects keep the entered search.

Hand calculation first (Decimal): materials needle 60 delivered,
25 installed, unit 300 at 75%: on site 35, claim cum
35 x 300 x 75% = 7,875.00; filler 10/10 at 100 x 50% = 0.
Diary needle labor 10x8 idle 8 = 80/72, equipment 2x8 idle 2 =
16/14; filler labor 5x8 = 40/40: totals 2 days, labor 120/112,
equipment 16/14. RFI needle due 2027-02-08 blocks B, filler due
2027-02-12 blocks C; at the entered as-of 2027-02-10 standing 2,
awaiting 2, overdue 1, blocked B,C. Cost needle actual 70,000 +
to complete 170,000 = 240,000 forecast, margin 60,000,
commitments 9,000+11,000+5,000 = 25,000, headroom 275,000.
Purchase needle 40 x 500 = 20,000; 25 received and invoiced at
500: payable 12,500 due 2027-01-10 + 15 days = 2027-01-25.

On every screen the engineer searches for the needle record only,
then acts from that searched screen. The redirect back must keep
the entered search (RFI: the entered as-of and the search), so
the engineer stays on the filtered register instead of landing
silently on the whole register; an error's back link keeps it
too. "Show all" still clears the search on purpose.
"""

import re
import unittest
from decimal import Decimal
from typing import Any, cast
from urllib.parse import quote

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal
Q = "اسبوع"
AS_OF = "2027-02-10"


class WeekFiveRedirectKeepTest(unittest.TestCase):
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

    def searched(self, path: str, needle: str, filler: str) -> str:
        screen = self.get(path)
        self.assertIn(needle, screen)
        self.assertNotIn(filler, screen)
        forms = re.findall(r"<form method='post'.*?</form>", screen, re.S)
        self.assertGreaterEqual(len(forms), 3)
        for form_html in forms:
            self.assertIn(
                f"<input type='hidden' name='q' value='{Q}'>",
                form_html,
                "a form on the searched screen does not carry the entered search",
            )
        return screen

    def assert_keeps_search(self, headers: dict[str, str], path: str, needle: str, filler: str) -> str:
        location = headers["Location"]
        self.assertEqual(
            location,
            f"{path}?q={quote(Q)}",
            "action redirect drops the entered search",
        )
        screen = self.get(location)
        self.assertIn(needle, screen)
        self.assertNotIn(filler, screen)
        return screen

    def test_redirects_keep_entered_search_on_the_five(self) -> None:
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

        with self.subTest(screen="materials"):
            for ref, name, delivered, installed, value, pct in (
                ("MAT-3387", "أسمنت أسبوع", "60", "25", "300", "75"),
                ("MAT-OTHER", "رمل عادي", "10", "10", "100", "50"),
            ):
                self.ok(
                    f"/contracts/{cid}/materials",
                    {
                        "reference": [ref],
                        "name": [name],
                        "boq_code": ["B"],
                        "unit": ["طن"],
                        "delivered_qty": [delivered],
                        "installed_qty": [installed],
                        "unit_value": [value],
                        "contract_pct": [pct],
                        "recorded_on": ["2027-02-01"],
                    },
                )
            totals = self.store.materials_totals(cid)
            self.assertEqual((totals["standing"], totals["claim_cum"]), (2, D("7875.00")))
            path = f"/contracts/{cid}/materials"
            self.searched(f"{path}?q={quote(Q)}", "أسمنت أسبوع", "رمل عادي")
            row_id = {r["reference"]: r["id"] for r in self.store.list_materials(cid)}["MAT-3387"]
            headers = self.ok(f"/materials/{row_id}/cancel", {"reason": ["اتأجل"], "q": [Q]})
            self.assert_keeps_search(headers, path, "أسمنت أسبوع", "رمل عادي")
            self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("0.00"))
            headers = self.ok(f"/materials/{row_id}/restore", {"reason": ["رجع"], "q": [Q]})
            self.assert_keeps_search(headers, path, "أسمنت أسبوع", "رمل عادي")
            self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("7875.00"))
            status, _, payload, _ = self.post(f"/materials/{row_id}/cancel", {"reason": [""], "q": [Q]})
            self.assertNotEqual(status, 303)
            self.assertIn(f"{path}?q={quote(Q)}", payload.decode())

        with self.subTest(screen="site-diary"):
            for day, work, resources in (
                ("2027-02-01", "صبة أسبوع", "labor|نجارين|10|8|8\nequipment|ونش|2|8|2"),
                ("2027-02-02", "حفر عادي", "labor|عمال|5|8|0"),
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
                (2, D("120"), D("112")),
            )
            self.assertEqual(
                (diary["equipment_gross"], diary["equipment_productive"]),
                (D("16"), D("14")),
            )
            path = f"/contracts/{cid}/site-diary"
            self.searched(f"{path}?q={quote(Q)}", "صبة أسبوع", "حفر عادي")
            row_id = {r["diary_date"]: r["id"] for r in self.store.list_site_diary(cid)}["2027-02-01"]
            headers = self.ok(f"/site-diary/{row_id}/cancel", {"reason": ["اتأجل"], "q": [Q]})
            self.assert_keeps_search(headers, path, "صبة أسبوع", "حفر عادي")
            diary = self.store.site_diary_totals(cid)
            self.assertEqual((diary["days"], diary["labor_gross"]), (1, D("40")))
            headers = self.ok(f"/site-diary/{row_id}/restore", {"reason": ["رجع"], "q": [Q]})
            self.assert_keeps_search(headers, path, "صبة أسبوع", "حفر عادي")
            self.assertEqual(self.store.site_diary_totals(cid)["days"], 2)
            status, _, payload, _ = self.post(f"/site-diary/{row_id}/cancel", {"reason": [""], "q": [Q]})
            self.assertNotEqual(status, 303)
            self.assertIn(f"{path}?q={quote(Q)}", payload.decode())

        with self.subTest(screen="temporary-works"):
            for ref, desc, due, blocked in (
                ("RFI-3387", "اعتماد أسبوع", "2027-02-08", "B"),
                ("RFI-OTHER", "عينة عادية", "2027-02-12", "C"),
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
            path = f"/contracts/{cid}/temporary-works"
            screen = self.searched(f"{path}?as_of={AS_OF}&q={quote(Q)}", "اعتماد أسبوع", "عينة عادية")
            for form_html in re.findall(r"<form method='post'.*?</form>", screen, re.S):
                self.assertIn(f"<input type='hidden' name='as_of' value='{AS_OF}'>", form_html)
            row_id = {r["reference"]: r["id"] for r in self.store.list_temporary_works(cid)}["RFI-3387"]
            headers = self.ok(
                f"/temporary-works/{row_id}/decision",
                {
                    "decision": ["approved"],
                    "decision_date": ["2027-02-09"],
                    "as_of": [AS_OF],
                    "q": [Q],
                },
            )
            self.assertEqual(headers["Location"], f"{path}?as_of={AS_OF}&q={quote(Q)}")
            screen = self.get(headers["Location"])
            self.assertIn("اعتماد أسبوع", screen)
            self.assertNotIn("عينة عادية", screen)
            self.assertIn("Blocked BOQ items now: <strong class='num'>C</strong>", screen)
            headers = self.ok(
                f"/temporary-works/{row_id}/withdraw-decision",
                {"reason": ["اتسحب"], "as_of": [AS_OF], "q": [Q]},
            )
            self.assertEqual(headers["Location"], f"{path}?as_of={AS_OF}&q={quote(Q)}")
            self.assertEqual(self.store.blocked_boq_items(cid), ["B", "C"])
            status, _, payload, _ = self.post(
                f"/temporary-works/{row_id}/decision",
                {
                    "decision": ["approved"],
                    "decision_date": ["not-a-date"],
                    "as_of": [AS_OF],
                    "q": [Q],
                },
            )
            self.assertNotEqual(status, 303)
            self.assertIn(f"{path}?as_of={AS_OF}&amp;q={quote(Q)}", payload.decode())

        with self.subTest(screen="cost"):
            for ref, as_of, actual, complete in (
                ("موقف عادي", "2027-01-01", "10000", "20000"),
                ("موقف أسبوع", "2027-02-01", "70000", "170000"),
            ):
                self.ok(
                    f"/contracts/{cid}/cost-positions",
                    {
                        "reference": [ref],
                        "as_of_date": [as_of],
                        "currency": ["جنيه مصري EGP"],
                        "actual_cost": [actual],
                        "cost_to_complete": [complete],
                        "commitments_subcontract": ["9000"],
                        "commitments_purchase": ["11000"],
                        "commitments_other": ["5000"],
                    },
                )
            cost = self.store.cost_position_summary(cid)
            self.assertEqual(cost["forecast_final_cost"], D("240000"))
            self.assertEqual(cost["margin"], D("60000"))
            self.assertEqual(cost["commitments_total"], D("25000"))
            self.assertEqual(cost["commitments_headroom"], D("275000"))
            path = f"/contracts/{cid}/cash-flow-forecasts"
            self.searched(f"{path}?q={quote(Q)}", "موقف أسبوع", "موقف عادي")
            row_id = {r["reference"]: r["id"] for r in self.store.list_cost_positions(cid)}["موقف أسبوع"]
            headers = self.ok(f"/cost-positions/{row_id}/cancel", {"reason": ["اتأجل"], "q": [Q]})
            self.assert_keeps_search(headers, path, "موقف أسبوع", "موقف عادي")
            self.assertEqual(self.store.cost_position_summary(cid)["current"]["reference"], "موقف عادي")
            headers = self.ok(f"/cost-positions/{row_id}/restore", {"reason": ["رجع"], "q": [Q]})
            self.assert_keeps_search(headers, path, "موقف أسبوع", "موقف عادي")
            self.assertEqual(self.store.cost_position_summary(cid)["margin"], D("60000"))
            status, _, payload, _ = self.post(f"/cost-positions/{row_id}/cancel", {"reason": [""], "q": [Q]})
            self.assertNotEqual(status, 303)
            self.assertIn(f"{path}?q={quote(Q)}", payload.decode())

        with self.subTest(screen="purchase-orders"):
            for ref, supplier in (("PO-3387", "شركة أسبوع"), ("PO-OTHER", "شركة عادية")):
                self.ok(
                    f"/contracts/{cid}/purchase-orders",
                    {
                        "reference": [ref],
                        "supplier": [supplier],
                        "ordered_on": ["2027-01-04"],
                        "payment_terms_days": ["15"],
                    },
                )
            orders = {o["reference"]: o for o in self.store.list_purchase_orders(cid)}
            po_id = orders["PO-3387"]["id"]
            self.ok(
                f"/purchase-orders/{po_id}/lines",
                {
                    "description": ["حديد تسليح"],
                    "unit": ["طن"],
                    "qty_ordered": ["40"],
                    "unit_price": ["500"],
                },
            )
            line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
            # list order is by id; find the needle line explicitly.
            for order in self.store.list_purchase_orders(cid):
                if order["reference"] == "PO-3387":
                    line_id = order["lines"][0]["id"]
            self.ok(
                f"/purchase-orders/{po_id}/deliveries",
                {"reference": ["DN-3387"], "delivered_on": ["2027-01-06"], f"qty_{line_id}": ["25"]},
            )
            self.ok(
                f"/purchase-orders/{po_id}/invoices",
                {
                    "reference": ["INV-3387"],
                    "invoiced_on": ["2027-01-10"],
                    f"qty_{line_id}": ["25"],
                    f"price_{line_id}": ["500"],
                },
            )
            self.assertEqual(self.store.purchase_match(po_id)["payable_total"], D("12500"))
            path = f"/contracts/{cid}/purchase-orders"
            screen = self.searched(f"{path}?q={quote(Q)}", "شركة أسبوع", "شركة عادية")
            self.assertIn("12,500", screen)
            self.assertIn("2027-01-25", screen)
            headers = self.ok(f"/purchase-orders/{po_id}/cancel", {"reason": ["اتأجل"], "q": [Q]})
            self.assert_keeps_search(headers, path, "شركة أسبوع", "شركة عادية")
            headers = self.ok(f"/purchase-orders/{po_id}/restore", {"reason": ["رجع"], "q": [Q]})
            screen = self.assert_keeps_search(headers, path, "شركة أسبوع", "شركة عادية")
            self.assertIn("12,500", screen)
            self.assertEqual(self.store.purchase_match(po_id)["payable_total"], D("12500"))
            status, _, payload, _ = self.post(f"/purchase-orders/{po_id}/cancel", {"reason": [""], "q": [Q]})
            self.assertNotEqual(status, 303)
            self.assertIn(f"{path}?q={quote(Q)}", payload.decode())

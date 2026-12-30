"""Agreed five in one week: clearing a search restores the register.

Hand calculation first (Decimal): each register holds a needle and
a filler; a search for the needle word shows 1 of 2, and following
the rendered "Show all" clear link must bring both records back
with the same totals. Materials needle 40 delivered, 10 installed,
unit 300 at 75%: on site 30, claim cum 30 x 300 x 75% = 6,750.00;
filler 5/5 claims nothing. Diary needle labor 10x8 idle 16 = 80/64,
equipment 3x8 idle 8 = 24/16; filler labor 2x8 = 16/16: totals
2 days, labor 96/80, equipment 24/16. RFI needle due 2027-01-06
awaiting blocks B, filler due 2027-01-04 awaiting blocks C: as of
the entered 2027-01-05, standing 2, awaiting 2, overdue 1 (filler
only). Cost needle 50,000 + 190,000 = 240,000 forecast, margin
60,000, commitments 40,000, headroom 260,000. Purchase needle
50 x 400 ordered, 30 delivered and invoiced at 400: payable
12,000 due 2027-01-06 + 10 days = 2027-01-16.

Clearing is not a reset of the screen: on the RFI screen the
engineer entered an as-of date, and the clear link must keep it —
dropping it silently recomputes overdue as of today.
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
NEEDLE = "قنطرة"


class WeekFiveSearchClearTest(unittest.TestCase):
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

    def clear_href(self, screen: str) -> str:
        match = re.search(r"<a href='([^']*)'>اعرض الكل — Show all</a>", screen)
        self.assertIsNotNone(match, "no Show all clear link on the searched screen")
        assert match is not None
        return match.group(1).replace("&amp;", "&")

    def assert_cleared(self, searched: str, needle: str, filler: str) -> str:
        # The search matched the needle only, 1 of the 2 records.
        self.assertIn("Showing 1 of 2", searched)
        self.assertIn(needle, searched)
        self.assertNotIn(filler, searched)
        # Follow the clear link exactly as rendered: whole register
        # back, no count line, query gone from the box.
        cleared = self.get(self.clear_href(searched))
        self.assertIn(needle, cleared)
        self.assertIn(filler, cleared)
        self.assertNotIn("Showing", cleared)
        self.assertNotIn(f"value='{NEEDLE}'", cleared)
        return cleared

    def test_search_clear_restores_all_five(self) -> None:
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

        # 1. Materials: needle claims 6,750.00, filler nothing.
        for ref, name, delivered, installed, value, pct in (
            ("MAT-A", "قنطرة إسمنت", "40", "10", "300", "75"),
            ("MAT-B", "رمل نظيف", "5", "5", "100", "50"),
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
                    "recorded_on": ["2027-01-05"],
                },
            )
        totals = self.store.materials_totals(cid)
        self.assertEqual((totals["standing"], totals["claim_cum"]), (2, D("6750.00")))
        screen = self.get(f"/contracts/{cid}/materials?q={quote(NEEDLE)}")
        self.assertIn("6,750.00", screen)
        cleared = self.assert_cleared(screen, "قنطرة إسمنت", "رمل نظيف")
        self.assertIn("6,750.00", cleared)

        # 2. Diary: totals labor 96/80, equipment 24/16, 2 days.
        for day, work, resources in (
            ("2027-01-05", "قنطرة صبة", "labor|نجارين|10|8|16\nequipment|ونش|3|8|8"),
            ("2027-01-06", "أعمال حفر", "labor|عمال|2|8|0"),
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
        totals = self.store.site_diary_totals(cid)
        self.assertEqual(
            (totals["days"], totals["labor_gross"], totals["labor_productive"]),
            (2, D("96"), D("80")),
        )
        screen = self.get(f"/contracts/{cid}/site-diary?q={quote(NEEDLE)}")
        cleared = self.assert_cleared(screen, "قنطرة صبة", "أعمال حفر")
        self.assertIn("96", cleared)

        # 3. RFI: entered as-of 2027-01-05, overdue 1 (filler only).
        # Clearing the search must keep that as-of, not reset to
        # today and silently change the overdue count.
        for ref, desc, due, blocked in (
            ("RFI-A", "قنطرة اعتماد حديد", "2027-01-06", "B"),
            ("RFI-B", "عينة دهانات", "2027-01-04", "C"),
        ):
            self.ok(
                f"/contracts/{cid}/temporary-works",
                {
                    "reference": [ref],
                    "kind": ["rfi"],
                    "submitted_date": ["2027-01-03"],
                    "due_date": [due],
                    "revision": [""],
                    "description": [desc],
                    "third_party": ["not_required"],
                    "blocked_items": [blocked],
                },
            )
        totals = self.store.temporary_works_totals(cid, as_of="2027-01-05")
        self.assertEqual(
            (totals["standing"], totals["awaiting_pm"], totals["overdue"]),
            (2, 2, 1),
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B", "C"])
        screen = self.get(f"/contracts/{cid}/temporary-works?as_of=2027-01-05&q={quote(NEEDLE)}")
        self.assertIn("(as of 2027-01-05)", screen)
        href = self.clear_href(screen)
        self.assertIn(
            "as_of=2027-01-05",
            href,
            "clear link drops the entered as-of date",
        )
        cleared = self.assert_cleared(screen, "قنطرة اعتماد حديد", "عينة دهانات")
        self.assertIn("(as of 2027-01-05)", cleared)

        # 4. Cost: forecast 240,000, margin 60,000, headroom 260,000.
        for ref, as_of, actual, complete in (
            ("موقف قديم", "2027-01-02", "1000", "1000"),
            ("قنطرة موقف التكلفة", "2027-01-06", "50000", "190000"),
        ):
            self.ok(
                f"/contracts/{cid}/cost-positions",
                {
                    "reference": [ref],
                    "as_of_date": [as_of],
                    "currency": ["جنيه مصري EGP"],
                    "actual_cost": [actual],
                    "cost_to_complete": [complete],
                    "commitments_subcontract": ["30000"],
                    "commitments_purchase": ["10000"],
                    "commitments_other": ["0"],
                },
            )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("240000"))
        self.assertEqual(cost["margin"], D("60000"))
        self.assertEqual(cost["commitments_headroom"], D("260000"))
        screen = self.get(f"/contracts/{cid}/cash-flow-forecasts?q={quote(NEEDLE)}")
        self.assertIn("240,000", screen)
        cleared = self.assert_cleared(screen, "قنطرة موقف التكلفة", "موقف قديم")
        self.assertIn("240,000", cleared)

        # 5. Purchase: payable 12,000 due 2027-01-16.
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-A"],
                "supplier": ["قنطرة شركة المواد"],
                "ordered_on": ["2027-01-04"],
                "payment_terms_days": ["10"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {
                "description": ["حديد تسليح"],
                "unit": ["طن"],
                "qty_ordered": ["50"],
                "unit_price": ["400"],
            },
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-A"], "delivered_on": ["2027-01-05"], f"qty_{line_id}": ["30"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-A"],
                "invoiced_on": ["2027-01-06"],
                f"qty_{line_id}": ["30"],
                f"price_{line_id}": ["400"],
            },
        )
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-B"],
                "supplier": ["مورد آخر"],
                "ordered_on": ["2027-01-04"],
                "payment_terms_days": ["30"],
            },
        )
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("12000"))
        screen = self.get(f"/contracts/{cid}/purchase-orders?q={quote(NEEDLE)}")
        self.assertIn("12,000", screen)
        self.assertIn("2027-01-16", screen)
        cleared = self.assert_cleared(screen, "قنطرة شركة المواد", "مورد آخر")
        self.assertIn("12,000", cleared)
        self.assertIn("2027-01-16", cleared)


if __name__ == "__main__":
    unittest.main()

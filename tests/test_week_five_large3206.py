"""Agreed five in one week on a 30,000-line BOQ, timed.

Hand calculation first (Decimal): BOQ 30,000 lines qty 1 x rate
10 = 300,000 = contract amount (one line coded B, rest
L00001..L29999). Materials on B delivered 120, installed 45,
unit 250, contract 80% -> on site 75, claim cum 15,000.00.
Diary labor 14x8 idle 10 = 112/102, equipment 5x7 idle 5 =
35/30. RFI blocks B; submittal approved. Cost actual 88,000 +
to complete 172,000 = 260,000 forecast, margin 40,000,
commitments 60,000, remaining 300,000, headroom 240,000.
Purchase 200x125 = 25,000; 140 received/invoiced at 125 ->
payable 17,500, still 60, due 2027-01-10 + 21 days =
2027-01-31. Same file again: refused, totals unchanged. The
contract page names shown-of-total and every item stays
reachable; it must not be megabytes of table.
"""

import time
import unittest
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

LINES = 30_000


def large_boq() -> bytes:
    rows = ["code,description,unit,qty,rate", "B,Concrete,m3,1,10"]
    rows += [f"L{i:05d},Item {i},m,1,10" for i in range(1, LINES)]
    return ("\n".join(rows) + "\n").encode()


class WeekFiveLargeTest(unittest.TestCase):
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
        return self.app.handle("POST", path, form, files)  # type: ignore[return-value]

    def ok(self, path: str, form: dict[str, list[str]] | None = None) -> dict[str, str]:
        status, _, payload, headers = self.post(path, form)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def get(self, path: str) -> tuple[int, str]:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        return status, payload.decode("utf-8-sig")

    def test_five_on_large_boq_week(self) -> None:
        # Process CPU time, not wall clock: the bound guards the
        # work this code does on a 30,000-line BOQ, and wall clock
        # under coverage on a loaded machine measures other
        # processes' contention instead (72.2s wall vs 39.5s alone
        # under coverage, 13.6s alone without, on 2026-12-30).
        started = time.process_time()
        headers = self.ok("/contracts", dict(CONTRACT_FORM))
        cid = int(headers["Location"].rsplit("/", 1)[1])
        data = large_boq()
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", data)},
        )
        self.assertEqual(status, 200, payload.decode()[:500])
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
        self.assertEqual(len(self.store.list_items(cid)), LINES)

        # Same large file again: refused by name, nothing doubles.
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", data)},
        )
        self.assertEqual(status, 400, payload.decode()[:500])
        self.assertIn("already imported", payload.decode())
        self.assertEqual(len(self.store.list_items(cid)), LINES)

        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-L"],
                "name": ["rolls"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["120"],
                "installed_qty": ["45"],
                "unit_value": ["250"],
                "contract_pct": ["80"],
                "recorded_on": ["2027-01-05"],
            },
        )
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-05"],
                "weather": ["clear"],
                "stopped_hours": ["1"],
                "work_done": ["excavation"],
                "resources": ["labor|crew|14|8|10\nequipment|crane|5|7|5"],
            },
        )
        for ref, kind, blocked in (("RFI-L", "rfi", "B"), ("SUB-L", "submittal", "L00001")):
            self.ok(
                f"/contracts/{cid}/temporary-works",
                {
                    "reference": [ref],
                    "kind": [kind],
                    "submitted_date": ["2027-01-04"],
                    "due_date": ["2027-01-06"],
                    "revision": [""],
                    "description": ["beam depth"],
                    "third_party": ["not_required"],
                    "blocked_items": [blocked],
                },
            )
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-L")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-05"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-L"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["88000"],
                "cost_to_complete": ["172000"],
                "commitments_subcontract": ["30000"],
                "commitments_purchase": ["20000"],
                "commitments_other": ["10000"],
            },
        )
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-L"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-01-06"],
                "payment_terms_days": ["21"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["rolls"], "unit": ["roll"], "qty_ordered": ["200"], "unit_price": ["125"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-L"], "delivered_on": ["2027-01-07"], f"qty_{line_id}": ["140"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-L"],
                "invoiced_on": ["2027-01-10"],
                f"qty_{line_id}": ["140"],
                f"price_{line_id}": ["125"],
            },
        )

        # Hand-calculated totals on the five screens.
        self.assertIn("15,000.00", self.get(f"/contracts/{cid}/materials")[1])
        diary = self.get(f"/contracts/{cid}/site-diary")[1]
        for needle in (">112<", ">102<", ">35<", ">30<"):
            self.assertIn(needle, diary)
        self.assertIn("RFI-L", self.get(f"/contracts/{cid}/temporary-works?as_of=2027-01-07")[1])
        cost = self.get(f"/contracts/{cid}/cash-flow-forecasts")[1]
        for needle in ("260,000.00", "40,000.00", "60,000.00", "240,000.00"):
            self.assertIn(needle, cost)
        po_screen = self.get(f"/contracts/{cid}/purchase-orders")[1]
        for needle in ("25,000.00", "17,500.00", "2027-01-31"):
            self.assertIn(needle, po_screen)

        # Contract page at 30,000 items: bounded, counts named,
        # last item reachable with its delete form, bad page named.
        status, page1 = self.get(f"/contracts/{cid}")
        self.assertEqual(status, 200)
        self.assertLess(len(page1.encode()), 1_000_000)
        self.assertIn("300,000.00", page1)  # BOQ total, all items
        self.assertIn("of 30,000", page1)
        self.assertNotIn("L29999", page1)
        status, last = self.get(f"/contracts/{cid}?boq_page=150")
        self.assertEqual(status, 200)
        self.assertIn("L29999", last)
        self.assertIn("of 30,000", last)
        for bad in ("abc", "0", "-1", "151"):
            status, body = self.get(f"/contracts/{cid}?boq_page={bad}")
            self.assertEqual(status, 400, bad)
            self.assertIn("boq_page", body)

        # Whole large week well inside a generous bound; the
        # measured time is recorded in the task sheet.
        self.assertLess(time.process_time() - started, 60)


if __name__ == "__main__":
    unittest.main()

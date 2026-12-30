"""Agreed five in one week: printed sheets name screen and contract.

Hand calculation first (Decimal): BOQ 300,000 on each contract.
Contract one: materials 30 delivered, 6 installed, unit 250,
contract 80% -> on site 24, claim cum 24x250x80% = 4,800.00.
Diary labor 10x8 idle 5 = 80/75, equipment 2x8 idle 2 = 16/14.
RFI blocks B; the submittal is approved and blocks nothing. Cost
actual 60,000 + to complete 200,000 = 260,000 forecast, margin
40,000, commitments 50,000, headroom 250,000. Purchase 40x500 =
20,000; 25 received and invoiced at 500 -> payable 12,500, due
invoice 2027-01-08 + 10 entered days = 2027-01-18.
Contract two: materials 10 delivered, 4 installed, unit 100,
contract 50% -> on site 6, claim cum 6x100x50% = 300.00. Diary
labor 5x8 idle 4 = 40/36, equipment 1x8 idle 1 = 8/7. RFI blocks
A. Cost actual 10,000 + to complete 90,000 = 100,000 forecast,
margin 200,000, commitments 5,000, headroom 295,000. Purchase
10x100 = 1,000; 4 received and invoiced at 100 -> payable 400,
due 2027-01-18.

The contractor prints the five screens of both contracts for the
consultant. Each printed sheet must say which screen and which
contract it came from: the document title (the browser print-to-PDF
file name) and the print-only line beside the print date both name
the screen in Arabic and English and the contract as entered, so
ten sheets from two contracts never arrive indistinguishable.
"""

import re
import unittest
from datetime import date
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

SCREENS = (
    ("materials", "المواد في الموقع — Materials on site"),
    ("site-diary", "يومية الموقع — Site diary"),
    (
        "temporary-works?as_of=2027-01-07",
        "RFI وsubmittals ومراجعات الرسومات واعتماد الأعمال المؤقتة"
        " — RFI, submittals, drawing revisions &amp; temporary works",
    ),
    (
        "cash-flow-forecasts",
        "تكلفة الإتمام وتوقعات التدفق النقدي — Cost to complete &amp; cash flow forecasts",
    ),
    (
        "purchase-orders",
        "أوامر الشراء والاستلام والفواتير — Purchase orders, deliveries, supplier invoices",
    ),
)


class WeekFivePrintTitleTest(unittest.TestCase):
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

    def ok(self, path: str, form: dict[str, list[str]] | None = None, files: Any = None) -> dict[str, str]:
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def get(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode("utf-8-sig")

    def contract_week(self, name: str, tag: str, spec: dict[str, Any]) -> int:
        form = dict(CONTRACT_FORM)
        form["name"] = [name]
        headers = self.ok("/contracts", form)
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})

        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": [f"MAT-{tag}"],
                "name": ["rolls"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": [spec["delivered"]],
                "installed_qty": [spec["installed"]],
                "unit_value": [spec["unit_value"]],
                "contract_pct": [spec["contract_pct"]],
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
                "resources": [spec["resources"]],
            },
        )
        for ref, kind, blocked in (
            (f"RFI-{tag}", "rfi", spec["blocked"]),
            (f"SUB-{tag}", "submittal", "C"),
        ):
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
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == f"SUB-{tag}")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-05"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), [spec["blocked"]])

        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": [f"CP-{tag}"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": [spec["actual"]],
                "cost_to_complete": [spec["to_complete"]],
                "commitments_subcontract": [spec["commit_sub"]],
                "commitments_purchase": [spec["commit_po"]],
                "commitments_other": [spec["commit_other"]],
            },
        )
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": [f"PO-{tag}"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-01-06"],
                "payment_terms_days": ["10"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {
                "description": ["rolls"],
                "unit": ["roll"],
                "qty_ordered": [spec["po_qty"]],
                "unit_price": [spec["po_price"]],
            },
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {
                "reference": [f"DN-{tag}"],
                "delivered_on": ["2027-01-07"],
                f"qty_{line_id}": [spec["po_received"]],
            },
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": [f"INV-{tag}"],
                "invoiced_on": ["2027-01-08"],
                f"qty_{line_id}": [spec["po_received"]],
                f"price_{line_id}": [spec["po_price"]],
            },
        )
        return cid

    def test_printed_sheets_name_screen_and_contract(self) -> None:
        one = self.contract_week(
            CONTRACT_FORM["name"][0],
            "ONE",
            {
                "delivered": "30",
                "installed": "6",
                "unit_value": "250",
                "contract_pct": "80",
                "resources": "labor|crew|10|8|5\nequipment|crane|2|8|2",
                "blocked": "B",
                "actual": "60000",
                "to_complete": "200000",
                "commit_sub": "30000",
                "commit_po": "15000",
                "commit_other": "5000",
                "po_qty": "40",
                "po_price": "500",
                "po_received": "25",
            },
        )
        two_name = "عقد محطة المياه — Water Station"
        two = self.contract_week(
            two_name,
            "TWO",
            {
                "delivered": "10",
                "installed": "4",
                "unit_value": "100",
                "contract_pct": "50",
                "resources": "labor|crew|5|8|4\nequipment|crane|1|8|1",
                "blocked": "A",
                "actual": "10000",
                "to_complete": "90000",
                "commit_sub": "3000",
                "commit_po": "1000",
                "commit_other": "1000",
                "po_qty": "10",
                "po_price": "100",
                "po_received": "4",
            },
        )

        totals = {
            one: {
                "materials": ["4,800.00"],
                "site-diary": [">80<", ">75<", ">16<", ">14<"],
                "temporary-works?as_of=2027-01-07": [
                    "RFI-ONE",
                    "Blocked BOQ items now: <strong class='num'>B</strong>",
                ],
                "cash-flow-forecasts": ["260,000.00", "40,000.00", "250,000.00"],
                "purchase-orders": ["20,000.00", "12,500.00", "2027-01-18"],
            },
            two: {
                "materials": ["300.00"],
                "site-diary": [">40<", ">36<", ">8<", ">7<"],
                "temporary-works?as_of=2027-01-07": [
                    "RFI-TWO",
                    "Blocked BOQ items now: <strong class='num'>A</strong>",
                ],
                "cash-flow-forecasts": ["100,000.00", "200,000.00", "295,000.00"],
                "purchase-orders": ["1,000.00", "400.00", "2027-01-18"],
            },
        }
        names = {one: CONTRACT_FORM["name"][0], two: two_name}
        today = date.today().isoformat()
        titles: list[str] = []
        for cid in (one, two):
            for slug, heading in SCREENS:
                with self.subTest(contract=cid, screen=slug):
                    html = self.get(f"/contracts/{cid}/{slug}")
                    for needle in totals[cid][slug]:
                        self.assertIn(needle, html)
                    # The document title is the print-to-PDF file
                    # name: screen (Arabic and English, as the
                    # heading reads) and contract as entered.
                    match = re.search(r"<title>([^<]*)</title>", html)
                    self.assertIsNotNone(match)
                    assert match is not None
                    title = match.group(1)
                    titles.append(title)
                    self.assertIn(heading, title)
                    self.assertIn(names[cid], title)
                    # The print-only line beside the print date
                    # names the same screen and contract on paper.
                    self.assertIn(
                        f"class='printonly'>طُبع في — Printed on {today} — {heading} — {names[cid]}</p>",
                        html,
                    )
        # Ten sheets, ten distinct titles.
        self.assertEqual(len(set(titles)), 10)


if __name__ == "__main__":
    unittest.main()

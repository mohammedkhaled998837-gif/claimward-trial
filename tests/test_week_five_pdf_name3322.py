"""Agreed five in one week: print-to-PDF file names.

Hand calculation first (Decimal): BOQ 300,000. Materials 30
delivered, 6 installed, unit 250, contract 80% -> on site 24,
claim cum 24x250x80% = 4,800.00. Diary labor 10x8 idle 5 =
80/75, equipment 2x8 idle 2 = 16/14. RFI blocks B; the submittal
is approved and blocks nothing. Cost actual 60,000 + to complete
200,000 = 260,000 forecast, margin 40,000, headroom 250,000.
Purchase 40x500 = 20,000; 25 received and invoiced at 500 ->
payable 12,500, due invoice 2027-01-08 + 10 entered days =
2027-01-18.

The contractor prints the five screens to PDF for the
consultant. The document title becomes the PDF file name, so it
must work as a file name: it carries the print date, so a sheet
reprinted after a correction on another day does not land on the
earlier sheet's name, and it holds no character a file system
forbids in a name, so a contract entered with a slash or colon
is not mangled by the browser. The print-only line on paper
keeps the contract name exactly as entered.
"""

import re
import unittest
from datetime import date
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM
from tests.test_week_five_print_title3298 import SCREENS

# Characters Windows forbids in a file name.
ILLEGAL = '/\\:*?"<>|'


class WeekFivePdfNameTest(unittest.TestCase):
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

    def test_pdf_file_names_carry_date_and_no_illegal_characters(self) -> None:
        name = "عقد الشمال/الجنوب: مرحلة 2"
        cid = self.contract_week(
            name,
            "PDF",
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
        totals = {
            "materials": ["4,800.00"],
            "site-diary": [">80<", ">75<", ">16<", ">14<"],
            "temporary-works?as_of=2027-01-07": [
                "RFI-PDF",
                "Blocked BOQ items now: <strong class='num'>B</strong>",
            ],
            "cash-flow-forecasts": ["260,000.00", "40,000.00", "250,000.00"],
            "purchase-orders": ["20,000.00", "12,500.00", "2027-01-18"],
        }
        today = date.today().isoformat()
        titles: list[str] = []
        for slug, heading in SCREENS:
            with self.subTest(screen=slug):
                html = self.get(f"/contracts/{cid}/{slug}")
                for needle in totals[slug]:
                    self.assertIn(needle, html)
                match = re.search(r"<title>([^<]*)</title>", html)
                self.assertIsNotNone(match)
                assert match is not None
                title = match.group(1)
                titles.append(title)
                # The title becomes the PDF file name: screen,
                # contract (illegal characters replaced, not
                # dropped), and the print date.
                self.assertIn(heading, title)
                self.assertIn("عقد الشمال-الجنوب- مرحلة 2", title)
                self.assertIn(today, title)
                for char in ILLEGAL:
                    self.assertNotIn(char, title)
                # On paper the name stays exactly as entered.
                self.assertIn(
                    f"class='printonly'>طُبع في — Printed on {today} — {heading} — {name}</p>",
                    html,
                )
        self.assertEqual(len(set(titles)), 5)


if __name__ == "__main__":
    unittest.main()

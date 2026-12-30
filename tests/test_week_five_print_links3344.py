"""Agreed five in one week: no screen link reaches the paper copy.

Hand calculation first (Decimal): BOQ/contract 300,000. Materials
delivered 36, installed 9, unit 200, contract 75% -> on site 27,
claim cum 27x200x75% = 4,050.00. Diary labor 12x8 idle 6 = 96/90,
equipment 3x8 idle 4 = 24/20. RFI blocks B; the approved submittal
blocks nothing. Cost actual 70,000 + to complete 190,000 = 260,000
forecast, margin 40,000, commitments 50,000, remaining 300,000,
headroom 250,000; a forecast month renders the receipts comparison.
Purchase 30x400 = 12,000; 18 received and invoiced at 400 -> payable
7,200, still to deliver 12, due 2027-01-09 + 12 entered days =
2027-01-21.

README promises navigation and export links do not print. Every
anchor on the five screens is screen navigation or a CSV export, so
each one must sit inside a noprint element (or carry noprint itself)
while staying reachable on screen, and the totals above must print.
"""

import unittest
from html.parser import HTMLParser
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class _AnchorAudit(HTMLParser):
    """Collect (href, print_protected) for every anchor in a page."""

    def __init__(self) -> None:
        super().__init__()
        self.stack: list[tuple[str, bool]] = []
        self.anchors: list[tuple[str, bool]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        classes = (dict(attrs).get("class") or "").split()
        protected = "noprint" in classes or any(p for _, p in self.stack)
        if tag == "a":
            self.anchors.append((dict(attrs).get("href") or "", protected))
        if tag not in ("br", "hr", "img", "input", "link", "meta"):
            self.stack.append((tag, protected))

    def handle_endtag(self, tag: str) -> None:
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break


class WeekFivePrintLinksTest(unittest.TestCase):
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

    def test_no_link_prints_on_the_five_screens(self) -> None:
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

        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-LNK"],
                "name": ["membrane"],
                "boq_code": ["B"],
                "unit": ["roll"],
                "delivered_qty": ["36"],
                "installed_qty": ["9"],
                "unit_value": ["200"],
                "contract_pct": ["75"],
                "recorded_on": ["2027-01-05"],
            },
        )
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-05"],
                "weather": ["clear"],
                "stopped_hours": ["1.5"],
                "work_done": ["excavation"],
                "resources": ["labor|crew|12|8|6\nequipment|crane|3|8|4"],
            },
        )
        for ref, kind, blocked in (("RFI-LNK", "rfi", "B"), ("SUB-LNK", "submittal", "C")):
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
        sub = next(r for r in self.store.list_temporary_works(cid) if r["reference"] == "SUB-LNK")
        self.ok(
            f"/temporary-works/{sub['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-05"]},
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["B"])

        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-LNK"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["70000"],
                "cost_to_complete": ["190000"],
                "commitments_subcontract": ["25000"],
                "commitments_purchase": ["15000"],
                "commitments_other": ["10000"],
            },
        )
        self.ok(
            f"/contracts/{cid}/cash-flow-forecasts",
            {
                "reference": ["FC-LNK"],
                "forecast_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "lines": ["2027-02 = 80000"],
            },
        )
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-LNK"],
                "supplier": ["supplier"],
                "ordered_on": ["2027-01-06"],
                "payment_terms_days": ["12"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["membrane"], "unit": ["roll"], "qty_ordered": ["30"], "unit_price": ["400"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-LNK"], "delivered_on": ["2027-01-08"], f"qty_{line_id}": ["18"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-LNK"],
                "invoiced_on": ["2027-01-09"],
                f"qty_{line_id}": ["18"],
                f"price_{line_id}": ["400"],
            },
        )

        screens = {
            f"/contracts/{cid}/materials": ["4,050.00"],
            f"/contracts/{cid}/site-diary": [">96<", ">90<", ">24<", ">20<"],
            f"/contracts/{cid}/temporary-works?as_of=2027-01-07": [
                "RFI-LNK",
                "Blocked BOQ items now: <strong class='num'>B</strong>",
            ],
            f"/contracts/{cid}/cash-flow-forecasts": ["260,000.00", "40,000.00", "50,000.00", "250,000.00"],
            f"/contracts/{cid}/purchase-orders": ["12,000.00", "7,200.00", "2027-01-21"],
        }
        for path, totals in screens.items():
            with self.subTest(path=path):
                html = self.get(path)
                for needle in totals:
                    self.assertIn(needle, html)
                audit = _AnchorAudit()
                audit.feed(html)
                # Links stay reachable on screen (export included)...
                self.assertTrue(
                    any(href.endswith(".csv") for href, _ in audit.anchors),
                    f"no CSV export link left on screen on {path}",
                )
                # ...but none of them may reach paper.
                printing = [href for href, protected in audit.anchors if not protected]
                self.assertEqual(printing, [], f"links would print on {path}: {printing}")


if __name__ == "__main__":
    unittest.main()

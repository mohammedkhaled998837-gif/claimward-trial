"""The five agreed items, reached from the contract page, one week.

Hand calculation (before the program is asked): BOQ A 100x1000 +
B 200x500 + C 50x2000 = 300,000, nothing certified yet.
Materials: 40 delivered, 10 installed, unit value 1,000, contract
75% -> on site 30, claim cumulative 30 x 1,000 x 75% = 22,500.00.
Diary: labor 10 x 8h idle 8 = 80 gross / 72 productive; crane
1 x 8h idle 2 = 8 / 6.
RFI due 2027-01-06 blocks item B; at as_of 2027-01-07 overdue = 1.
Cost: actual 95,000 + to complete 180,000 = 275,000 forecast final,
margin 25,000, commitments 60,000+45,000+5,000 = 110,000, remaining
300,000, headroom 190,000.
Purchase: 100 x 250 = 25,000 ordered; 60 received and invoiced at
250 -> payable 15,000, still to deliver 40, due 2027-01-09 + 14
user-entered terms days = 2027-01-23.
Each export must carry the same totals as its screen.
"""

import csv
import io
import re
import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


def links(html: str) -> dict[str, str]:
    return {
        href: re.sub(r"<[^>]+>", "", text).strip()
        for href, text in re.findall(r"<a href='([^']+)'>(.*?)</a>", html, re.S)
    }


class WeekFiveNavTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self) -> None:
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def ok(self, path, form=None, files=None):
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def get(self, path) -> str:
        status, _, payload, _ = self.app.handle("GET", path)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def get_csv(self, path: str) -> str:
        # The five exports start with the UTF-8 BOM so Excel on
        # Windows reads the Arabic as entered; a CSV reader must
        # decode utf-8-sig or the mark stays glued to the first
        # header name. Assert the mark, then decode it away.
        status, _, payload, _ = self.app.handle("GET", path)
        self.assertEqual(status, 200, payload.decode("utf-8-sig"))
        self.assertTrue(payload.startswith(b"\xef\xbb\xbf"), f"{path}: no UTF-8 BOM")
        return payload.decode("utf-8-sig")

    def test_five_from_contract_page_and_back_exports_match(self) -> None:
        headers = self.ok("/contracts", dict(CONTRACT_FORM))
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview_id]})

        # From the contract page, each of the five is one named link.
        contract_links = links(self.get(f"/contracts/{cid}"))
        expected = {
            f"/contracts/{cid}/materials": "Materials on site",
            f"/contracts/{cid}/site-diary": "Site diary",
            f"/contracts/{cid}/temporary-works": "RFI",
            f"/contracts/{cid}/cash-flow-forecasts": "Cost to complete",
            f"/contracts/{cid}/purchase-orders": "purchase orders",
        }
        for href, name in expected.items():
            self.assertIn(href, contract_links)
            self.assertIn(name, contract_links[href], f"{href} link does not name {name}")

        # 1. Materials on site.
        self.ok(
            f"/contracts/{cid}/materials",
            {
                "reference": ["MAT-3052"],
                "name": ["طوب Bricks"],
                "boq_code": ["C"],
                "unit": ["m2"],
                "delivered_qty": ["40"],
                "installed_qty": ["10"],
                "unit_value": ["1000"],
                "contract_pct": ["75"],
                "recorded_on": ["2027-01-05"],
            },
        )
        # 2. Site diary.
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-05"],
                "weather": ["clear"],
                "stopped_hours": ["0"],
                "work_done": ["brickwork axis C"],
                "resources": ["labor|carpenters|10|8|8\nequipment|crane|1|8|2"],
            },
        )
        # 3. RFI blocking item B.
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-3052"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-04"],
                "due_date": ["2027-01-06"],
                "revision": [""],
                "description": ["Beam depth at grid B"],
                "third_party": ["not_required"],
                "blocked_items": ["B"],
            },
        )
        # 4. Cost to complete.
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-3052"],
                "as_of_date": ["2027-01-06"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["95000"],
                "cost_to_complete": ["180000"],
                "commitments_subcontract": ["60000"],
                "commitments_purchase": ["45000"],
                "commitments_other": ["5000"],
            },
        )
        # 5. Purchase order, partial delivery, supplier invoice.
        self.ok(
            f"/contracts/{cid}/purchase-orders",
            {
                "reference": ["PO-3052"],
                "supplier": ["material supplier"],
                "ordered_on": ["2027-01-06"],
                "payment_terms_days": ["14"],
            },
        )
        po = self.store.list_purchase_orders(cid)[0]
        self.ok(
            f"/purchase-orders/{po['id']}/lines",
            {"description": ["waterproofing"], "unit": ["roll"], "qty_ordered": ["100"], "unit_price": ["250"]},
        )
        line_id = self.store.list_purchase_orders(cid)[0]["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-3052"], "delivered_on": ["2027-01-08"], f"qty_{line_id}": ["60"]},
        )
        self.ok(
            f"/purchase-orders/{po['id']}/invoices",
            {
                "reference": ["INV-3052"],
                "invoiced_on": ["2027-01-09"],
                f"qty_{line_id}": ["60"],
                f"price_{line_id}": ["250"],
            },
        )

        # Each screen: back link to the contract, hand-calc totals.
        screens = {
            f"/contracts/{cid}/materials": ["22,500.00", f"/contracts/{cid}/materials.csv"],
            f"/contracts/{cid}/site-diary": [">80<", ">72<", ">8<", ">6<", f"/contracts/{cid}/site-diary.csv"],
            f"/contracts/{cid}/temporary-works?as_of=2027-01-07": [
                "RFI-3052",
                "overdue",
                f"/contracts/{cid}/temporary-works.csv",
            ],
            f"/contracts/{cid}/cash-flow-forecasts": [
                "275,000.00",
                "25,000.00",
                "110,000.00",
                "190,000.00",
                f"/contracts/{cid}/cost-position.csv",
            ],
            f"/contracts/{cid}/purchase-orders": [
                "25,000.00",
                "15,000.00",
                "2027-01-23",
                f"/purchase-orders/{po['id']}/match.csv",
            ],
        }
        for path, needles in screens.items():
            html = self.get(path)
            self.assertIn(f"href='/contracts/{cid}'", html, f"{path} has no way back to the contract")
            for needle in needles:
                self.assertIn(needle, html, f"{path} missing {needle}")

        # Exports carry the same totals as the screens.
        rows = list(csv.DictReader(io.StringIO(self.get_csv(f"/contracts/{cid}/materials.csv"))))
        self.assertEqual(rows[0]["on_site_qty"], "30")
        self.assertEqual(rows[0]["claim_cum"], "22500.00")

        rows = list(csv.DictReader(io.StringIO(self.get_csv(f"/contracts/{cid}/site-diary.csv"))))
        by_kind = {r["resource_kind"]: r for r in rows}
        self.assertEqual((by_kind["labor"]["gross_hours"], by_kind["labor"]["productive_hours"]), ("80", "72"))
        self.assertEqual((by_kind["equipment"]["gross_hours"], by_kind["equipment"]["productive_hours"]), ("8", "6"))

        rows = list(csv.DictReader(io.StringIO(self.get_csv(f"/contracts/{cid}/temporary-works.csv"))))
        self.assertEqual(rows[0]["reference"], "RFI-3052")
        self.assertEqual(rows[0]["blocked_items"], "B")

        rows = {
            r["field"]: Decimal(r["amount"])
            for r in csv.DictReader(io.StringIO(self.get_csv(f"/contracts/{cid}/cost-position.csv")))
            if r["field"] not in ("reference", "as_of_date")
        }
        self.assertEqual(rows["remaining_value"], Decimal("300000"))
        self.assertEqual(rows["forecast_final_cost"], Decimal("275000"))
        self.assertEqual(rows["margin"], Decimal("25000"))
        self.assertEqual(rows["commitments_total"], Decimal("110000"))
        self.assertEqual(rows["commitments_headroom"], Decimal("190000"))

        match_csv = self.get_csv(f"/purchase-orders/{po['id']}/match.csv")
        self.assertIn("PO-3052", match_csv)
        self.assertIn("40", match_csv)  # still to deliver
        self.assertIn("2027-01-23", match_csv)
        self.assertIn("15000", match_csv)  # payable total, as on screen


if __name__ == "__main__":
    unittest.main()

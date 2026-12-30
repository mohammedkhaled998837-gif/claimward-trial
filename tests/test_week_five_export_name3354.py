"""Agreed five in one week: CSV export file names.

Hand calculation first (Decimal): BOQ 300,000. Materials 40
delivered, 10 installed, unit 300, contract 75% -> on site 30,
claim cum 30x300x75% = 6,750.00. Diary labor 12x8 idle 6 =
96/90, equipment 3x8 idle 4 = 24/20. RFI blocks B; the
submittal is approved and blocks nothing. Cost actual 70,000 +
to complete 190,000 = 260,000 forecast, margin 40,000,
commitments 25,000+10,000+5,000 = 40,000, headroom 260,000.
Purchase 50x400 = 20,000; 30 received and invoiced at 400 ->
payable 12,000, due invoice 2027-01-08 + 10 entered days =
2027-01-18.

The contractor exports the five screens' CSV files for the
consultant, for two contracts in the same week. Each downloaded
name must say which screen, which contract and which day it
came from, so the second contract's export, or a re-export
after a correction on another day, does not land on the earlier
file's name in the downloads folder.
"""

import re
import unittest
from datetime import date
from typing import Any

from tests.test_week_five_pdf_name3322 import ILLEGAL, WeekFivePdfNameTest

SPEC: dict[str, Any] = {
    "delivered": "40",
    "installed": "10",
    "unit_value": "300",
    "contract_pct": "75",
    "resources": "labor|crew|12|8|6\nequipment|crane|3|8|4",
    "blocked": "B",
    "actual": "70000",
    "to_complete": "190000",
    "commit_sub": "25000",
    "commit_po": "10000",
    "commit_other": "5000",
    "po_qty": "50",
    "po_price": "400",
    "po_received": "30",
}


class WeekFiveExportNameTest(WeekFivePdfNameTest):
    def export_name(self, path: str) -> tuple[str, str]:
        status, _, payload, headers = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        disposition = headers.get("Content-Disposition", "")
        match = re.fullmatch(r"attachment; filename=([^\s;]+)", disposition)
        self.assertIsNotNone(match, f"{path}: Content-Disposition={disposition!r}")
        assert match is not None
        return match.group(1), payload.decode("utf-8-sig")

    def five_names(self, cid: int) -> dict[str, str]:
        po_id = self.store.list_purchase_orders(cid)[0]["id"]
        paths = {
            "materials": f"/contracts/{cid}/materials.csv",
            "site-diary": f"/contracts/{cid}/site-diary.csv",
            "temporary-works": f"/contracts/{cid}/temporary-works.csv",
            "cost-position": f"/contracts/{cid}/cost-position.csv",
            "purchase-match": f"/purchase-orders/{po_id}/match.csv",
        }
        names: dict[str, str] = {}
        for stem, path in paths.items():
            with self.subTest(export=stem, contract=cid):
                name, body = self.export_name(path)
                names[stem] = name
                # Screen, contract and export day in the name,
                # and nothing a file system forbids.
                self.assertTrue(name.startswith(f"{stem}-"), name)
                self.assertIn(f"-{cid}-", name)
                self.assertIn(date.today().isoformat(), name)
                self.assertTrue(name.endswith(".csv"), name)
                for char in ILLEGAL:
                    self.assertNotIn(char, name)
                self.assertTrue(body.strip(), path)
        return names

    def test_export_names_carry_screen_contract_and_day(self) -> None:
        cid = self.contract_week("North contract", "EXP", SPEC)
        totals = {
            "materials": ["6,750.00"],
            "site-diary": [">96<", ">90<", ">24<", ">20<"],
            "temporary-works?as_of=2027-01-07": [
                "RFI-EXP",
                "Blocked BOQ items now: <strong class='num'>B</strong>",
            ],
            "cash-flow-forecasts": ["260,000.00", "40,000.00"],
            "purchase-orders": ["20,000.00", "12,000.00", "2027-01-18"],
        }
        for slug, needles in totals.items():
            html = self.get(f"/contracts/{cid}/{slug}")
            for needle in needles:
                self.assertIn(needle, html)
        first = self.five_names(cid)
        self.assertEqual(len(set(first.values())), 5)

        other = self.contract_week(
            "South contract",
            "EXQ",
            dict(SPEC, delivered="10", installed="4", po_qty="20", po_received="5"),
        )
        second = self.five_names(other)
        # No name from the second contract collides with the first.
        self.assertTrue(set(first.values()).isdisjoint(second.values()))


if __name__ == "__main__":
    unittest.main()

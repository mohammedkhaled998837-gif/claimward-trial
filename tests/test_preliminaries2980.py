"""Preliminaries: fixed items claimed in full, time-related items
claimed in proportion to the elapsed period the user writes; the
program invents no kind, amount or period.

Hand calculation: P-1 mobilisation fixed 120000 -> earned 120000,
remaining 0. P-2 site staff time-related 600000 over 300 days,
elapsed 75 -> 150000 earned (25.00%), 450000 remaining. P-3 tower
crane time-related 240000 over 240 days, elapsed 300 -> capped at
240000 earned, named over-period, never claimed twice. Totals
standing 3, amount 960000, earned 510000, remaining 450000; fixed
earned 120000, time-related earned 390000. Correcting P-2 elapsed
75 -> 90 gives earned 180000 and totals earned 540000. Cancelling
P-3 leaves standing 2 and earned 300000.
"""

import unittest
from decimal import Decimal
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

D = Decimal


class PreliminariesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)
        headers = self.ok("/contracts", dict(CONTRACT_FORM))
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self) -> None:
        self.store.close()

    def post(self, path: str, form: dict[str, Any] | None = None) -> Any:
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def ok(self, path: str, form: dict[str, Any] | None = None) -> Any:
        status, _, payload, headers = self.post(path, form)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def add(self, ref: str, **over: str) -> None:
        form = {
            "reference": [ref],
            "description": ["site staff"],
            "kind": ["time_related"],
            "amount": ["600000"],
            "total_days": ["300"],
            "elapsed_days": ["75"],
        }
        form.update({k: [v] for k, v in over.items()})
        self.ok(f"/contracts/{self.cid}/preliminaries", form)

    def row(self, ref: str) -> dict[str, Any]:
        return next(r for r in self.store.list_preliminaries(self.cid) if r["reference"] == ref)

    def test_preliminaries_hand_calc(self) -> None:
        self.add(
            "P-1",
            description="mobilisation",
            kind="fixed",
            amount="120000",
            total_days="",
            elapsed_days="",
        )
        self.add("P-2")
        self.add(
            "P-3",
            description="tower crane",
            amount="240000",
            total_days="240",
            elapsed_days="300",
        )
        p1, p2, p3 = self.row("P-1"), self.row("P-2"), self.row("P-3")
        self.assertEqual((p1["earned"], p1["remaining"]), (D("120000"), D("0")))
        self.assertEqual((p2["earned"], p2["remaining"]), (D("150000"), D("450000")))
        self.assertEqual(p2["earned_pct"], D("25.00"))
        self.assertEqual((p3["earned"], p3["remaining"]), (D("240000"), D("0")))
        self.assertTrue(p3["over_period"])
        self.assertFalse(p2["over_period"])
        totals = self.store.preliminaries_totals(self.cid)
        self.assertEqual(totals["standing"], 3)
        self.assertEqual(totals["amount"], D("960000"))
        self.assertEqual(totals["earned"], D("510000"))
        self.assertEqual(totals["remaining"], D("450000"))
        self.assertEqual(totals["fixed_earned"], D("120000"))
        self.assertEqual(totals["time_earned"], D("390000"))
        self.assertEqual(totals["over_period_refs"], ["P-3"])
        # Screen and CSV carry the same numbers.
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/preliminaries", {}, None)
        self.assertEqual(status, 200, payload.decode()[:200])
        self.assertIn("P-2", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/preliminaries.csv", {}, None)
        self.assertEqual(status, 200)
        lines = payload.decode("utf-8-sig").strip().splitlines()
        self.assertEqual(len(lines), 4)
        self.assertIn("150000", lines[2])
        # Correct elapsed with a reason: earned follows the new period.
        self.ok(
            f"/preliminaries/{p2['id']}/correct",
            {"elapsed_days": ["90"], "reason": ["valuation date moved"]},
        )
        self.assertEqual(self.row("P-2")["earned"], D("180000"))
        self.assertEqual(self.store.preliminaries_totals(self.cid)["earned"], D("540000"))
        # Cancel and restore.
        self.ok(f"/preliminaries/{p3['id']}/cancel", {"reason": ["crane off hire"]})
        totals = self.store.preliminaries_totals(self.cid)
        self.assertEqual((totals["standing"], totals["cancelled"]), (2, 1))
        self.assertEqual(totals["earned"], D("300000"))
        self.ok(f"/preliminaries/{p3['id']}/restore", {"reason": ["crane back"]})
        self.assertEqual(self.store.preliminaries_totals(self.cid)["standing"], 3)

    def test_refusals_store_nothing(self) -> None:
        self.add("P-2")
        cases = [
            ({"reference": "p-2"}, "P-2"),
            ({"reference": "P-9", "kind": ""}, "kind"),
            ({"reference": "P-9", "kind": "weekly"}, "kind"),
            ({"reference": "P-9", "amount": ""}, "amount"),
            ({"reference": "P-9", "amount": "0"}, "amount"),
            ({"reference": "P-9", "total_days": ""}, "total_days"),
            ({"reference": "P-9", "total_days": "0"}, "total_days"),
            ({"reference": "P-9", "elapsed_days": ""}, "elapsed_days"),
            ({"reference": "P-9", "elapsed_days": "-1"}, "elapsed_days"),
            ({"reference": "P-9", "kind": "fixed"}, "total_days"),
        ]
        for over, needle in cases:
            form = {
                "reference": ["P-9"],
                "description": ["site staff"],
                "kind": ["time_related"],
                "amount": ["600000"],
                "total_days": ["300"],
                "elapsed_days": ["75"],
            }
            form.update({k: [v] for k, v in over.items()})
            status, _, payload, _ = self.post(f"/contracts/{self.cid}/preliminaries", form)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(needle, payload.decode())
        self.assertEqual(len(self.store.list_preliminaries(self.cid)), 1)


if __name__ == "__main__":
    unittest.main()

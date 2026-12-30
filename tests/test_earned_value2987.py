"""Earned value by month: PV/EV/AC written by the user, Decimal.

Hand calculation:
- 2026-12 PV 0 EV 0 AC 0 -> CV 0, SV 0, CPI/SPI undefined.
- 2027-01 PV 100000 EV 90000 AC 95000 -> CV -5000, SV -10000,
  CPI 90000/95000 = 0.9474, SPI 0.9000.
- 2027-02 PV 200000 EV 210000 AC 190000 -> CV 20000, SV 10000,
  CPI 210000/190000 = 1.1053, SPI 1.0500. Latest standing month.
Correcting January AC to 90000 -> CV 0, CPI 1.0000.
"""

import unittest
from decimal import Decimal
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

D = Decimal


class EarnedValueTest(unittest.TestCase):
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

    def add(self, month: str, pv: str, ev: str, ac: str) -> None:
        self.ok(
            f"/contracts/{self.cid}/earned-value",
            {"month": [month], "pv": [pv], "ev": [ev], "ac": [ac]},
        )

    def row(self, month: str) -> dict[str, Any]:
        return next(r for r in self.store.list_earned_value(self.cid) if r["month"] == month)

    def test_earned_value_hand_calc(self) -> None:
        self.add("2026-12", "0", "0", "0")
        self.add("2027-01", "100000", "90000", "95000")
        self.add("2027-02", "200000", "210000", "190000")
        dec = self.row("2026-12")
        self.assertEqual((dec["cv"], dec["sv"]), (D("0"), D("0")))
        self.assertIsNone(dec["cpi"])
        self.assertIsNone(dec["spi"])
        jan = self.row("2027-01")
        self.assertEqual((jan["cv"], jan["sv"]), (D("-5000"), D("-10000")))
        self.assertEqual(jan["cpi"], D("0.9474"))
        self.assertEqual(jan["spi"], D("0.9000"))
        feb = self.row("2027-02")
        self.assertEqual((feb["cv"], feb["sv"]), (D("20000"), D("10000")))
        self.assertEqual(feb["cpi"], D("1.1053"))
        self.assertEqual(feb["spi"], D("1.0500"))
        totals = self.store.earned_value_totals(self.cid)
        self.assertEqual(totals["standing"], 3)
        self.assertEqual(totals["latest_month"], "2027-02")
        self.assertEqual(totals["latest_cpi"], D("1.1053"))
        self.assertEqual(totals["latest_spi"], D("1.0500"))
        # Screen and CSV carry the same numbers; undefined is named.
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/earned-value", {})
        self.assertEqual(status, 200)
        self.assertIn("undefined", payload.decode())
        self.assertIn("1.1053", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/earned-value.csv", {})
        self.assertEqual(status, 200)
        lines = payload.decode("utf-8-sig").strip().splitlines()
        self.assertEqual(len(lines), 4)
        self.assertIn("undefined", lines[1])
        self.assertIn("1.1053", lines[3])
        # Correct January AC with a reason.
        self.ok(
            f"/earned-value/{jan['id']}/correct",
            {"pv": ["100000"], "ev": ["90000"], "ac": ["90000"], "reason": ["cost accrual fixed"]},
        )
        jan = self.row("2027-01")
        self.assertEqual(jan["cv"], D("0"))
        self.assertEqual(jan["cpi"], D("1.0000"))
        # Cancel February: latest falls back to January; restore it.
        self.ok(f"/earned-value/{feb['id']}/cancel", {"reason": ["wrong month"]})
        totals = self.store.earned_value_totals(self.cid)
        self.assertEqual((totals["standing"], totals["latest_month"]), (2, "2027-01"))
        self.ok(f"/earned-value/{feb['id']}/restore", {"reason": ["month confirmed"]})
        self.assertEqual(self.store.earned_value_totals(self.cid)["latest_month"], "2027-02")

    def test_refusals_store_nothing(self) -> None:
        self.add("2027-01", "100000", "90000", "95000")
        cases = [
            ({"month": "2027-01"}, "2027-01"),
            ({"month": "2027-13"}, "month"),
            ({"month": "Jan 2027"}, "month"),
            ({"pv": ""}, "pv"),
            ({"ev": ""}, "ev"),
            ({"ac": "-1"}, "ac"),
        ]
        for over, needle in cases:
            form = {"month": ["2027-02"], "pv": ["1"], "ev": ["1"], "ac": ["1"]}
            form.update({k: [v] for k, v in over.items()})
            status, _, payload, _ = self.post(f"/contracts/{self.cid}/earned-value", form)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(needle, payload.decode())
        self.assertEqual(len(self.store.list_earned_value(self.cid)), 1)


if __name__ == "__main__":
    unittest.main()

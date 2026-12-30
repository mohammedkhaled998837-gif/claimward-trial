"""Cost codes: budget vs actual vs open commitments.

Hand calculation (amounts written by the user from cost records;
forecast = actual + open committed, variance = budget - forecast):
- CC-100 Concrete: budget 500000, actual 320000, committed 150000
  -> forecast 470000, variance 30000, 94.00% of budget.
- CC-200 Steel: budget 200000, actual 210000, committed 20000
  -> forecast 230000, variance -30000, 115.00%, over budget.
- CC-300 Prelims: budget 100000, actual 0, committed 0
  -> forecast 0, variance 100000, 0.00%.
Totals: budget 800000, actual 530000, committed 170000,
forecast 700000, variance 100000, over-budget [CC-200].
Correcting CC-100 committed to 180000: forecast 500000,
variance 0, 100.00%; totals forecast 730000, variance 70000.
Cancelling CC-200: budget 600000, actual 320000, committed
180000, forecast 500000, variance 100000, over-budget [].
"""

import unittest
from decimal import Decimal
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

D = Decimal


class CostCodesTest(unittest.TestCase):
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

    def add(self, code: str, description: str, budget: str, actual: str, committed: str) -> None:
        self.ok(
            f"/contracts/{self.cid}/cost-codes",
            {
                "code": [code],
                "description": [description],
                "budget": [budget],
                "actual": [actual],
                "committed": [committed],
            },
        )

    def row(self, code: str) -> dict[str, Any]:
        return next(r for r in self.store.list_cost_codes(self.cid) if r["code"] == code)

    def test_cost_codes_hand_calc(self) -> None:
        self.add("CC-100", "Concrete", "500000", "320000", "150000")
        self.add("CC-200", "Steel", "200000", "210000", "20000")
        self.add("CC-300", "Prelims", "100000", "0", "0")
        cc100 = self.row("CC-100")
        self.assertEqual(cc100["forecast"], D("470000"))
        self.assertEqual(cc100["variance"], D("30000"))
        self.assertEqual(cc100["percent_of_budget"], D("94.00"))
        self.assertFalse(cc100["over_budget"])
        cc200 = self.row("CC-200")
        self.assertEqual(cc200["forecast"], D("230000"))
        self.assertEqual(cc200["variance"], D("-30000"))
        self.assertEqual(cc200["percent_of_budget"], D("115.00"))
        self.assertTrue(cc200["over_budget"])
        cc300 = self.row("CC-300")
        self.assertEqual(cc300["forecast"], D("0"))
        self.assertEqual(cc300["variance"], D("100000"))
        self.assertEqual(cc300["percent_of_budget"], D("0.00"))
        totals = self.store.cost_code_totals(self.cid)
        self.assertEqual(totals["standing"], 3)
        self.assertEqual(totals["budget"], D("800000"))
        self.assertEqual(totals["actual"], D("530000"))
        self.assertEqual(totals["committed"], D("170000"))
        self.assertEqual(totals["forecast"], D("700000"))
        self.assertEqual(totals["variance"], D("100000"))
        self.assertEqual(totals["over_budget_codes"], ["CC-200"])
        # Correct CC-100 committed: forecast meets the budget exactly.
        self.ok(
            f"/cost-codes/{cc100['id']}/correct",
            {
                "budget": ["500000"],
                "actual": ["320000"],
                "committed": ["180000"],
                "reason": ["extra pour ordered"],
            },
        )
        cc100 = self.row("CC-100")
        self.assertEqual(cc100["forecast"], D("500000"))
        self.assertEqual(cc100["variance"], D("0"))
        self.assertEqual(cc100["percent_of_budget"], D("100.00"))
        self.assertFalse(cc100["over_budget"])
        totals = self.store.cost_code_totals(self.cid)
        self.assertEqual(totals["forecast"], D("730000"))
        self.assertEqual(totals["variance"], D("70000"))
        # Cancel CC-200: totals drop it; restore brings it back.
        self.ok(f"/cost-codes/{cc200['id']}/cancel", {"reason": ["package removed"]})
        totals = self.store.cost_code_totals(self.cid)
        self.assertEqual(totals["budget"], D("600000"))
        self.assertEqual(totals["actual"], D("320000"))
        self.assertEqual(totals["committed"], D("180000"))
        self.assertEqual(totals["forecast"], D("500000"))
        self.assertEqual(totals["variance"], D("100000"))
        self.assertEqual(totals["over_budget_codes"], [])
        self.ok(f"/cost-codes/{cc200['id']}/restore", {"reason": ["package back"]})
        self.assertEqual(self.store.cost_code_totals(self.cid)["forecast"], D("730000"))
        # Screen and CSV carry the same numbers.
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/cost-codes", {}, None)
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("CC-200", text)
        self.assertIn("230000", text)
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/cost-codes.csv", {}, None)
        self.assertEqual(status, 200)
        csv_text = payload.decode()
        self.assertIn("CC-100,Concrete,500000,320000,180000,500000,0,100.00", csv_text)
        self.assertIn("CC-200", csv_text)

    def test_cost_codes_refusals_store_nothing(self) -> None:
        self.add("CC-100", "Concrete", "500000", "320000", "150000")
        base = {
            "code": ["CC-900"],
            "description": ["x"],
            "budget": ["1000"],
            "actual": ["0"],
            "committed": ["0"],
        }
        cases = [
            ({**base, "code": [""]}, "code"),
            ({**base, "description": [""]}, "description"),
            ({**base, "budget": [""]}, "budget"),
            ({**base, "actual": [""]}, "actual"),
            ({**base, "committed": [""]}, "committed"),
            ({**base, "budget": ["-1"]}, "budget"),
            ({**base, "actual": ["-1"]}, "actual"),
            ({**base, "code": ["cc-100"]}, "CC-100"),
        ]
        for form, named in cases:
            status, _, payload, _ = self.post(f"/contracts/{self.cid}/cost-codes", form)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(named, payload.decode())
        self.assertEqual(len(self.store.list_cost_codes(self.cid)), 1)

    def test_extreme_percent_does_not_break_the_list(self) -> None:
        # Tiny budget against a near-cap actual: the percent is huge
        # but the list, page and CSV must still render.
        self.add("CC-EXT", "extreme", "0." + "0" * 40 + "1", "999999999999999", "0")
        rows = self.store.list_cost_codes(self.cid)
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["over_budget"])
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/cost-codes", {}, None)
        self.assertEqual(status, 200)
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/cost-codes.csv", {}, None)
        self.assertEqual(status, 200)


if __name__ == "__main__":
    unittest.main()

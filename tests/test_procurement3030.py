"""Long-lead procurement: required-on-site vs order + lead weeks.

Hand calculation:
- LL-1 required 2027-06-01, lead 12 weeks, ordered 2027-02-01:
  expected arrival 2027-04-26 (84 days), float 36 days,
  latest order date 2027-03-09.
- LL-2 required 2027-05-15, lead 16 weeks, not ordered: latest
  order 2027-01-23 (112 days before); as of 2027-02-01 it is
  overdue to order by 9 days.
- LL-3 required 2027-04-01, lead 8 weeks, ordered 2027-02-20:
  expected 2027-04-17, float -16 days, late arrival named.
- Correct LL-3 order date to 2027-02-01: expected 2027-03-29,
  float 3 days, no longer late.
- Deliver LL-1 on 2027-04-30: delivered 32 days before required.
"""

import unittest
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class ProcurementTest(unittest.TestCase):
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

    def form(self, **over: str) -> dict[str, Any]:
        base = {
            "reference": "LL-1",
            "item": "Generators",
            "supplier": "Power Co",
            "required_on_site": "2027-06-01",
            "lead_weeks": "12",
            "order_date": "2027-02-01",
            "delivered_on": "",
        }
        base.update(over)
        return {k: [v] for k, v in base.items()}

    def row(self, reference: str) -> dict[str, Any]:
        return next(r for r in self.store.list_procurement(self.cid) if r["reference"] == reference)

    def seed(self) -> None:
        self.ok(f"/contracts/{self.cid}/procurement", self.form())
        self.ok(
            f"/contracts/{self.cid}/procurement",
            self.form(
                reference="LL-2",
                item="Switchgear",
                supplier="=SUM(A1)",
                required_on_site="2027-05-15",
                lead_weeks="16",
                order_date="",
            ),
        )
        self.ok(
            f"/contracts/{self.cid}/procurement",
            self.form(
                reference="LL-3",
                item="Lifts",
                supplier="Lift Co",
                required_on_site="2027-04-01",
                lead_weeks="8",
                order_date="2027-02-20",
            ),
        )

    def test_procurement_hand_calc(self) -> None:
        self.seed()
        ll1 = self.row("LL-1")
        self.assertEqual(ll1["expected_arrival"], "2027-04-26")
        self.assertEqual(ll1["float_days"], 36)
        self.assertEqual(ll1["latest_order_date"], "2027-03-09")
        ll2 = self.row("LL-2")
        self.assertEqual(ll2["latest_order_date"], "2027-01-23")
        self.assertIsNone(ll2["expected_arrival"])
        self.assertIsNone(ll2["float_days"])
        ll3 = self.row("LL-3")
        self.assertEqual(ll3["expected_arrival"], "2027-04-17")
        self.assertEqual(ll3["float_days"], -16)
        totals = self.store.procurement_totals(self.cid, "2027-02-01")
        self.assertEqual(totals["standing"], 3)
        self.assertEqual(totals["ordered"], 2)
        self.assertEqual(totals["not_ordered"], 1)
        self.assertEqual(totals["delivered"], 0)
        self.assertEqual(totals["late_arrival"], ["LL-3"])
        self.assertEqual(totals["overdue_to_order"], [("LL-2", 9)])
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/procurement?as_of=2027-02-01", {}, None)
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("2027-04-26", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/procurement.csv", {}, None)
        self.assertEqual(status, 200, payload.decode())
        text = payload.decode("utf-8-sig")
        self.assertEqual(len(text.strip().splitlines()), 4)
        self.assertIn("'=SUM(A1)", text)

    def test_correct_deliver_cancel_restore(self) -> None:
        self.seed()
        ll3 = self.row("LL-3")
        self.ok(
            f"/procurement/{ll3['id']}/correct",
            {
                "item": ["Lifts"],
                "supplier": ["Lift Co"],
                "required_on_site": ["2027-04-01"],
                "lead_weeks": ["8"],
                "order_date": ["2027-02-01"],
                "delivered_on": [""],
                "reason": ["order placed earlier than recorded"],
            },
        )
        ll3 = self.row("LL-3")
        self.assertEqual(ll3["expected_arrival"], "2027-03-29")
        self.assertEqual(ll3["float_days"], 3)
        self.assertEqual(self.store.procurement_totals(self.cid, "2027-02-01")["late_arrival"], [])
        ll1 = self.row("LL-1")
        self.ok(
            f"/procurement/{ll1['id']}/correct",
            {
                "item": ["Generators"],
                "supplier": ["Power Co"],
                "required_on_site": ["2027-06-01"],
                "lead_weeks": ["12"],
                "order_date": ["2027-02-01"],
                "delivered_on": ["2027-04-30"],
                "reason": ["delivered to site"],
            },
        )
        ll1 = self.row("LL-1")
        self.assertEqual(ll1["delivered_late_days"], -32)
        totals = self.store.procurement_totals(self.cid, "2027-02-01")
        self.assertEqual(totals["delivered"], 1)
        ll2 = self.row("LL-2")
        self.ok(f"/procurement/{ll2['id']}/cancel", {"reason": ["scope removed"]})
        totals = self.store.procurement_totals(self.cid, "2027-02-01")
        self.assertEqual(totals["standing"], 2)
        self.assertEqual(totals["overdue_to_order"], [])
        self.ok(f"/procurement/{ll2['id']}/restore", {"reason": ["scope back"]})
        totals = self.store.procurement_totals(self.cid, "2027-02-01")
        self.assertEqual(totals["standing"], 3)
        self.assertEqual(totals["overdue_to_order"], [("LL-2", 9)])

    def test_refusals_store_nothing(self) -> None:
        self.seed()
        for over, needle in (
            ({"reference": "LL-9", "lead_weeks": ""}, "lead_weeks"),
            ({"reference": "ll-1"}, "already recorded"),
            ({"reference": "LL-9", "order_date": "", "delivered_on": "2027-03-01"}, "delivered_on"),
            ({"reference": "LL-9", "delivered_on": "2027-01-01"}, "delivered_on"),
            ({"reference": "LL-9", "lead_weeks": "twelve"}, "lead_weeks"),
            ({"reference": "LL-9", "required_on_site": ""}, "required_on_site"),
        ):
            status, _, payload, _ = self.post(f"/contracts/{self.cid}/procurement", self.form(**over))
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(needle, payload.decode())
        self.assertEqual(len(self.store.list_procurement(self.cid)), 3)


if __name__ == "__main__":
    unittest.main()

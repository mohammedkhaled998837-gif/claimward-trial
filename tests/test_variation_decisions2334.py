"""Variation decision register (SPD GCC 42.3-42.4).

Hand figures: VD-1 unreasonable ordered, EGP quotation 90000,
forecast change 60000; VD-2 unreasonable not ordered, EGP
30000; VD-3 unreasonable ordered, USD 5000, forecast -1000;
VD-4 urgent, compensation event recorded; VD-5 urgent, not yet
recorded. Standing 5, unreasonable 3, urgent 2, ordered 2, not
ordered 1, compensation recorded 1, not yet 1, quotation EGP
120000 / USD 5000, forecast EGP 60000 / USD -1000. Cancel VD-5:
standing 4, urgent 1, not yet 0; restore back. Correct VD-2 to
ordered with forecast 20000: ordered 3, not ordered 0, forecast
EGP 80000, history keeps not_ordered.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

URGENT = {
    "path": ["urgent_no_quotation"],
    "quotation_reference": [""],
    "quotation_amount": [""],
    "currency": [""],
    "order_state": [""],
    "order_reference": [""],
    "order_date": [""],
    "forecast_amount": [""],
    "forecast_basis": [""],
    "urgency_reason": ["Burst main flooding the trench as typed"],
    "compensation_state": ["recorded"],
    "compensation_reference": ["CE-9 as typed"],
}


class VariationDecisions2334Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    def create(self, **over):
        form = {
            "reference": ["VD-1"],
            "variation": ["Extra drainage run as typed"],
            "decision_date": ["2027-03-10"],
            "path": ["unreasonable_quotation"],
            "quotation_reference": ["Q-1 as typed"],
            "quotation_amount": ["90000"],
            "currency": ["EGP"],
            "order_state": ["ordered"],
            "order_reference": ["VO-1 as typed"],
            "order_date": ["2027-03-11"],
            "forecast_amount": ["60000"],
            "forecast_basis": ["PM forecast of cost effects as typed"],
            "urgency_reason": [""],
            "compensation_state": [""],
            "compensation_reference": [""],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/variation-decisions", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/variation-decisions/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def seed(self):
        rows = [
            {},
            {
                "reference": ["VD-2"],
                "quotation_reference": ["Q-2 as typed"],
                "quotation_amount": ["30000"],
                "order_state": ["not_ordered"],
                "order_reference": [""],
                "order_date": [""],
                "forecast_amount": [""],
                "forecast_basis": [""],
            },
            {
                "reference": ["VD-3"],
                "quotation_reference": ["Q-3 as typed"],
                "quotation_amount": ["5000"],
                "currency": ["USD"],
                "forecast_amount": ["-1000"],
            },
            {"reference": ["VD-4"], **URGENT},
            {
                "reference": ["VD-5"],
                **URGENT,
                "compensation_state": ["not_yet_recorded"],
                "compensation_reference": [""],
            },
        ]
        for row in rows:
            status, _, payload, _ = self.create(**row)
            self.assertEqual(status, 303, payload.decode())

    def totals(self):
        return self.store.variation_decision_totals(self.cid)

    def test_hand_calc_cancel_restore_correct(self):
        self.seed()
        totals = self.totals()
        self.assertEqual(totals["standing"], 5)
        self.assertEqual(totals["unreasonable_quotation"], 3)
        self.assertEqual(totals["urgent_no_quotation"], 2)
        self.assertEqual(totals["ordered"], 2)
        self.assertEqual(totals["not_ordered"], 1)
        self.assertEqual(totals["compensation_recorded"], 1)
        self.assertEqual(totals["compensation_not_yet"], 1)
        self.assertEqual(
            totals["quotation_by_currency"],
            {"EGP": Decimal("120000"), "USD": Decimal("5000")},
        )
        self.assertEqual(
            totals["forecast_by_currency"],
            {"EGP": Decimal("60000"), "USD": Decimal("-1000")},
        )
        rows = self.store.list_variation_decisions(self.cid)
        by_ref = {r["reference"]: r for r in rows}
        status, _, payload, _ = self.act(by_ref["VD-5"]["id"], "cancel", reason="decision withdrawn")
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual(
            (totals["standing"], totals["urgent_no_quotation"], totals["compensation_not_yet"]),
            (4, 1, 0),
        )
        status, _, payload, _ = self.act(by_ref["VD-5"]["id"], "restore", reason="decision reinstated")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals()["standing"], 5)
        status, _, payload, _ = self.act(
            by_ref["VD-2"]["id"],
            "correct",
            path="unreasonable_quotation",
            quotation_reference="Q-2 as typed",
            quotation_amount="30000",
            currency="EGP",
            order_state="ordered",
            order_reference="VO-2 as typed",
            order_date="2027-03-12",
            forecast_amount="20000",
            forecast_basis="PM forecast as typed",
            urgency_reason="",
            compensation_state="",
            compensation_reference="",
            reason="ordered on the PM forecast",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual((totals["ordered"], totals["not_ordered"]), (3, 0))
        self.assertEqual(totals["forecast_by_currency"]["EGP"], Decimal("80000"))
        row = self.store.get_variation_decision(by_ref["VD-2"]["id"])
        self.assertIn("not_ordered", row["history"])
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/variation-decisions")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("GCC 42.3", text)
        self.assertIn("GCC 42.4", text)
        self.assertIn("VD-4", text)
        self.assertIn("Compensation Event", text)

    def test_refusals_store_nothing(self):
        self.seed()
        cases = [
            {"reference": [" vd-1 "]},
            {"reference": ["VD-9"], "variation": [""]},
            {"reference": ["VD-9"], "decision_date": [""]},
            {"reference": ["VD-9"], "path": [""]},
            {"reference": ["VD-9"], "quotation_reference": [""]},
            {"reference": ["VD-9"], "quotation_amount": [""]},
            {"reference": ["VD-9"], "quotation_amount": ["0"]},
            {"reference": ["VD-9"], "quotation_amount": ["-5"]},
            {"reference": ["VD-9"], "currency": [""]},
            {"reference": ["VD-9"], "order_state": [""]},
            {"reference": ["VD-9"], "order_reference": [""]},
            {"reference": ["VD-9"], "order_date": ["2027-03-09"]},
            {"reference": ["VD-9"], "forecast_amount": [""]},
            {"reference": ["VD-9"], "forecast_amount": ["0"]},
            {"reference": ["VD-9"], "forecast_basis": [""]},
            {"reference": ["VD-9"], "order_state": ["not_ordered"]},
            {"reference": ["VD-9"], "urgency_reason": ["typed"]},
            {"reference": ["VD-9"], "compensation_state": ["recorded"]},
            {"reference": ["VD-9"], **URGENT, "urgency_reason": [""]},
            {"reference": ["VD-9"], **URGENT, "compensation_state": [""]},
            {"reference": ["VD-9"], **URGENT, "compensation_reference": [""]},
            {
                "reference": ["VD-9"],
                **URGENT,
                "compensation_state": ["not_yet_recorded"],
            },
            {"reference": ["VD-9"], **URGENT, "quotation_amount": ["100"]},
            {"reference": ["VD-9"], **URGENT, "forecast_amount": ["100"]},
        ]
        for case in cases:
            status, _, payload, _ = self.create(**case)
            self.assertEqual(status, 400, (case, payload.decode()))
        self.assertEqual(self.totals()["standing"], 5)

    def test_no_token_refused(self):
        status, _, _, _ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/variation-decisions",
            {"reference": ["VD-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

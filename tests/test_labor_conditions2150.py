"""Conditions of labor register (SPD GCC 9.4.2).

Hand figures: LC-1 EGP steel fixers due 300000 paid 300000 on
the engagement end date 2027-03-31, severance 45000, deductions
apply (law), tax informed. LC-2 EGP helpers due 120000 paid
90000, ended 2027-02-28, no deductions, tax not yet -> unpaid
30000 named due on/before the end. LC-3 USD surveyors due/paid
20000, ongoing. Totals EGP due 420000 paid 390000 unpaid 30000
severance 45000; USD due/paid 20000 unpaid 0. Standing 3,
settled 2, unpaid entries 1, tax-not-yet 1. Cancel LC-2: EGP
unpaid 0. Restore, correct LC-2 paid 90000 -> 120000 paid
2027-03-05: unpaid 0 but paid after the end, named late,
history keeps 90000.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class LaborConditionsTest(unittest.TestCase):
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
            "reference": ["LC-1"],
            "group_name": ["steel fixers"],
            "informed_date": ["2027-01-05"],
            "deduction_state": ["deductions_apply"],
            "deduction_basis": ["law"],
            "deduction_conditions": ["social insurance share as stated in the applicable law"],
            "tax_state": ["informed"],
            "tax_informed_date": ["2027-01-05"],
            "engagement_state": ["ended"],
            "engagement_end_date": ["2027-03-31"],
            "notice_state": ["given"],
            "notice_date": ["2027-03-01"],
            "severance_amount": ["45000"],
            "currency": ["EGP"],
            "due_wages": ["300000"],
            "paid_amount": ["300000"],
            "paid_date": ["2027-03-31"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/labor-conditions", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/labor-conditions/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def seed(self):
        rows = [
            {},
            {
                "reference": ["LC-2"],
                "group_name": ["helpers"],
                "informed_date": ["2027-02-01"],
                "deduction_state": ["no_deductions"],
                "deduction_basis": [""],
                "deduction_conditions": [""],
                "tax_state": ["not_yet"],
                "tax_informed_date": [""],
                "engagement_end_date": ["2027-02-28"],
                "notice_state": ["not_required"],
                "notice_date": [""],
                "severance_amount": [""],
                "due_wages": ["120000"],
                "paid_amount": ["90000"],
                "paid_date": ["2027-02-28"],
            },
            {
                "reference": ["LC-3"],
                "group_name": ["surveyors"],
                "informed_date": ["2027-04-01"],
                "deduction_basis": ["specification"],
                "deduction_conditions": ["meal deduction as stated in the Specification"],
                "tax_informed_date": ["2027-04-01"],
                "engagement_state": ["ongoing"],
                "engagement_end_date": [""],
                "notice_state": ["required_not_given"],
                "notice_date": [""],
                "severance_amount": [""],
                "currency": ["USD"],
                "due_wages": ["20000"],
                "paid_amount": ["20000"],
                "paid_date": ["2027-04-15"],
            },
        ]
        for row in rows:
            status, _, payload, _ = self.create(**row)
            self.assertEqual(status, 303, payload.decode())

    def test_hand_figures(self):
        self.seed()
        totals = self.store.labor_conditions_totals(self.cid)
        self.assertEqual(totals["standing"], 3)
        self.assertEqual((totals["settled"], totals["unpaid_entries"]), (2, 1))
        self.assertEqual(totals["tax_not_yet"], 1)
        self.assertEqual(totals["notice_missing"], 1)
        egp = totals["by_currency"]["EGP"]
        self.assertEqual(egp["due"], Decimal("420000"))
        self.assertEqual(egp["paid"], Decimal("390000"))
        self.assertEqual(egp["unpaid"], Decimal("30000"))
        self.assertEqual(egp["severance"], Decimal("45000"))
        usd = totals["by_currency"]["USD"]
        self.assertEqual((usd["due"], usd["paid"], usd["unpaid"]), (Decimal("20000"),) * 2 + (Decimal("0"),))
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/labor-conditions")
        self.assertEqual(status, 200)
        body = payload.decode()
        self.assertIn("GCC 9.4.2", body)
        self.assertIn("30000", body)

    def test_cancel_restore_and_correct_late(self):
        self.seed()
        rows = self.store.list_labor_conditions(self.cid)
        lc2 = next(r for r in rows if r["reference"] == "LC-2")
        status, _, payload, _ = self.act(lc2["id"], "cancel", reason="recorded twice")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.labor_conditions_totals(self.cid)
        self.assertEqual((totals["standing"], totals["unpaid_entries"]), (2, 0))
        self.assertEqual(totals["by_currency"]["EGP"]["unpaid"], Decimal("0"))
        status, _, payload, _ = self.act(lc2["id"], "restore", reason="record was right")
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.act(
            lc2["id"],
            "correct",
            due_wages="120000",
            paid_amount="120000",
            paid_date="2027-03-05",
            reason="balance paid after engagement end",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.labor_conditions_totals(self.cid)
        self.assertEqual((totals["settled"], totals["unpaid_entries"]), (3, 0))
        self.assertEqual(totals["by_currency"]["EGP"]["unpaid"], Decimal("0"))
        row = self.store.get_labor_condition(lc2["id"])
        self.assertIn("90000", row["history"])
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/labor-conditions")
        self.assertIn("late", payload.decode())

    def test_refusals_store_nothing(self):
        self.seed()
        bad = [
            {"reference": ["LC-1\u2060"]},
            {"reference": ["LC-4"], "deduction_conditions": [""]},
            {"reference": ["LC-4"], "deduction_basis": [""]},
            {"reference": ["LC-4"], "deduction_basis": ["custom"]},
            {"reference": ["LC-4"], "deduction_state": ["no_deductions"]},
            {"reference": ["LC-4"], "deduction_state": [""]},
            {"reference": ["LC-4"], "tax_informed_date": [""]},
            {"reference": ["LC-4"], "tax_state": ["not_yet"]},
            {"reference": ["LC-4"], "tax_state": [""]},
            {"reference": ["LC-4"], "engagement_end_date": [""]},
            {"reference": ["LC-4"], "engagement_state": ["ongoing"]},
            {"reference": ["LC-4"], "notice_date": [""]},
            {"reference": ["LC-4"], "severance_amount": [""]},
            {"reference": ["LC-4"], "notice_state": ["not_required"]},
            {"reference": ["LC-4"], "notice_state": [""]},
            {"reference": ["LC-4"], "due_wages": [""]},
            {"reference": ["LC-4"], "due_wages": ["-1"]},
            {"reference": ["LC-4"], "paid_amount": ["-1"]},
            {"reference": ["LC-4"], "paid_date": [""]},
            {"reference": ["LC-4"], "paid_amount": ["0"]},
            {"reference": ["LC-4"], "informed_date": ["2027-13-01"]},
            {"reference": ["LC-4"], "currency": [""]},
            {"reference": ["LC-4"], "group_name": [""]},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.labor_conditions_totals(self.cid)["standing"], 3)


if __name__ == "__main__":
    unittest.main()

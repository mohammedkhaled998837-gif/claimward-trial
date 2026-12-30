"""Value engineering proposals (SPD GCC 42.7).

Hand figures: VE-1 accepted, Contract Price reduction
EGP 200000, PCC percentage 30 typed from the PCC, so the
amount paid to the Contractor is 30% x 200000 = 60000 EGP.
VE-2 accepted, Contract Price increase EGP 50000 with a
life cycle cost reduction of EGP 80000, so the amount paid
is the full increase, 50000 EGP. VE-3 pending (accelerates
completion) and VE-4 rejected (improves quality/safety)
pay nothing. Totals: standing 4, accepted 2, pending 1,
rejected 1; EGP reduction 200000, increase 50000, life
cycle reduction 80000, payable 110000.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class ValueEngineering2091Test(unittest.TestCase):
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
            "reference": ["VE-1"],
            "proposal_date": ["2028-03-01"],
            "proposed_change": ["Precast culvert units instead of in-situ"],
            "difference": ["Units precast off site; same hydraulic section"],
            "cost_benefit": ["Saving on formwork and curing time"],
            "lifecycle_estimate": ["Same design life; joints inspected yearly"],
            "performance_effect": ["No change to load capacity or flow"],
            "proposed_work": ["Supply and install 40 precast units"],
            "execution_program": ["Two weeks, one crane crew"],
            "es_information": ["Fewer wet-concrete deliveries on site"],
            "benefit": ["reduces_price_or_lifecycle"],
            "benefit_other_name": [""],
            "decision": ["accepted"],
            "decision_reference": ["EMP-VE-1"],
            "decision_date": ["2028-03-15"],
            "price_outcome": ["reduction"],
            "currency": ["EGP"],
            "price_amount": ["200000"],
            "pcc_percentage": ["30"],
            "lifecycle_reduction": [""],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/value-engineering", form)

    def build(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference=["VE-2"],
                proposed_change=["Higher-grade pump set"],
                decision_reference=["EMP-VE-2"],
                price_outcome=["increase"],
                price_amount=["50000"],
                pcc_percentage=[""],
                lifecycle_reduction=["80000"],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["VE-3"],
                benefit=["accelerates_completion"],
                decision=["pending"],
                decision_reference=[""],
                decision_date=[""],
                price_outcome=[""],
                currency=[""],
                price_amount=[""],
                pcc_percentage=[""],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["VE-4"],
                benefit=["improves_quality_safety"],
                decision=["rejected"],
                decision_reference=["EMP-VE-4"],
                price_outcome=[""],
                currency=[""],
                price_amount=[""],
                pcc_percentage=[""],
            )[0],
            303,
        )

    def test_hand_figures_and_totals(self):
        self.build()
        rows = {r["reference"]: r for r in self.store.list_value_engineering(self.cid)}
        from claimward.store_value_engineering import payable_amount, proposal_standing

        self.assertEqual(payable_amount(rows["VE-1"]), Decimal("60000"))
        self.assertEqual(payable_amount(rows["VE-2"]), Decimal("50000"))
        self.assertEqual(payable_amount(rows["VE-3"]), Decimal("0"))
        self.assertEqual(payable_amount(rows["VE-4"]), Decimal("0"))
        self.assertIn("GCC 42.7", proposal_standing(rows["VE-1"]))
        self.assertIn("full increase", proposal_standing(rows["VE-2"]))
        totals = self.store.value_engineering_totals(self.cid)
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(totals["per_decision"], {"pending": 1, "accepted": 2, "rejected": 1})
        egp = totals["by_currency"]["EGP"]
        self.assertEqual(egp["reduction"], Decimal("200000"))
        self.assertEqual(egp["increase"], Decimal("50000"))
        self.assertEqual(egp["lifecycle_reduction"], Decimal("80000"))
        self.assertEqual(egp["payable"], Decimal("110000"))
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/value-engineering")
        self.assertEqual(status, 200)
        self.assertIn("GCC 42.7", payload.decode())
        self.assertIn("110000", payload.decode())

    def test_refusals_store_nothing(self):
        self.build()
        bad = (
            {"reference": ["VE-1⁠"]},
            {"reference": ["VE-X1"], "proposed_change": [""]},
            {"reference": ["VE-X2"], "difference": [""]},
            {"reference": ["VE-X3"], "cost_benefit": [""]},
            {"reference": ["VE-X4"], "lifecycle_estimate": [""]},
            {"reference": ["VE-X5"], "performance_effect": [""]},
            {"reference": ["VE-X6"], "proposed_work": [""]},
            {"reference": ["VE-X7"], "execution_program": [""]},
            {"reference": ["VE-X8"], "es_information": [""]},
            {"reference": ["VE-X9"], "benefit": [""]},
            {"reference": ["VE-X10"], "benefit": ["other"], "benefit_other_name": [""]},
            {"reference": ["VE-X11"], "benefit_other_name": ["named but listed"]},
            {"reference": ["VE-X12"], "decision": [""]},
            {"reference": ["VE-X13"], "decision_reference": [""]},
            {"reference": ["VE-X14"], "decision_date": ["2028-02-01"]},
            {
                "reference": ["VE-X15"],
                "decision": ["pending"],
                "decision_reference": [""],
                "decision_date": [""],
            },
            {"reference": ["VE-X16"], "pcc_percentage": [""]},
            {"reference": ["VE-X17"], "pcc_percentage": ["101"]},
            {"reference": ["VE-X18"], "price_amount": ["0"]},
            {
                "reference": ["VE-X19"],
                "price_outcome": ["increase"],
                "pcc_percentage": [""],
                "lifecycle_reduction": [""],
            },
            {
                "reference": ["VE-X20"],
                "price_outcome": ["increase"],
                "pcc_percentage": ["30"],
                "lifecycle_reduction": ["80000"],
            },
            {
                "reference": ["VE-X21"],
                "price_outcome": ["no_change"],
                "price_amount": ["100"],
                "pcc_percentage": [""],
            },
            {"reference": ["VE-X22"], "currency": [""]},
            {"reference": ["VE-X23"], "proposal_date": ["2028-13-01"]},
        )
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.value_engineering_totals(self.cid)["standing"], 4)

    def test_cancel_restore_correct(self):
        self.build()
        rows = {r["reference"]: r for r in self.store.list_value_engineering(self.cid)}
        status, *_ = self.post(f"/value-engineering/{rows['VE-2']['id']}/cancel", {"reason": ["recorded in error"]})
        self.assertEqual(status, 303)
        totals = self.store.value_engineering_totals(self.cid)
        self.assertEqual(totals["standing"], 3)
        self.assertEqual(totals["by_currency"]["EGP"]["payable"], Decimal("60000"))
        status, *_ = self.post(f"/value-engineering/{rows['VE-2']['id']}/restore", {"reason": ["reinstated"]})
        self.assertEqual(status, 303)
        self.assertEqual(
            self.store.value_engineering_totals(self.cid)["by_currency"]["EGP"]["payable"],
            Decimal("110000"),
        )
        status, *_ = self.post(
            f"/value-engineering/{rows['VE-1']['id']}/correct",
            {"pcc_percentage": ["25"], "reason": ["PCC percentage misread"]},
        )
        self.assertEqual(status, 303)
        row = self.store.get_value_engineering(rows["VE-1"]["id"])
        self.assertEqual(Decimal(row["pcc_percentage"]), Decimal("25"))
        self.assertIn("30", row["history"])
        self.assertEqual(
            self.store.value_engineering_totals(self.cid)["by_currency"]["EGP"]["payable"],
            Decimal("100000"),
        )


if __name__ == "__main__":
    unittest.main()

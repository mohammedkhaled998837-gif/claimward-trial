"""Termination payment certificates (SPD GCC 62.1-62.2).

Hand figures: A contractor breach EGP 800000+50000-200000
-10% of 400000 = 610000 due to Contractor, additional LD
does not apply. B contractor breach 100000-300000-20% of
500000 = -300000, a debt payable to the Employer. C
convenience 600000+30000+20000+15000+5000-100000 = 570000.
D employer breach USD 10000-25000 = -15000 excess advance,
not named a debt by GCC 62.2. Totals: standing 4, EGP due
1180000, EGP debt 300000, USD excess 15000.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class TerminationPayments1996Test(unittest.TestCase):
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
            "reference": ["TP-1996A"],
            "basis": ["contractor_fundamental_breach"],
            "termination_date": ["2028-03-01"],
            "certificate_date": ["2028-03-20"],
            "currency": ["EGP"],
            "work_done": ["800000"],
            "materials_ordered": ["50000"],
            "advance_received": ["200000"],
            "work_not_completed": ["400000"],
            "pcc_percent": ["10"],
            "removal_cost": [""],
            "repatriation_cost": [""],
            "protection_cost": [""],
            "description": ["Certificate after contractor breach"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/termination-payments", form)

    def build(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference=["TP-1996B"],
                work_done=["100000"],
                materials_ordered=["0"],
                advance_received=["300000"],
                work_not_completed=["500000"],
                pcc_percent=["20"],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["TP-1996C"],
                basis=["employer_convenience"],
                work_done=["600000"],
                materials_ordered=["30000"],
                advance_received=["100000"],
                work_not_completed=[""],
                pcc_percent=[""],
                removal_cost=["20000"],
                repatriation_cost=["15000"],
                protection_cost=["5000"],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["TP-1996D"],
                basis=["employer_fundamental_breach"],
                currency=["USD"],
                work_done=["10000"],
                materials_ordered=["0"],
                advance_received=["25000"],
                work_not_completed=[""],
                pcc_percent=[""],
                removal_cost=["0"],
                repatriation_cost=["0"],
                protection_cost=["0"],
            )[0],
            303,
        )

    def test_hand_figures_and_totals(self):
        self.build()
        rows = {r["reference"]: r for r in self.store.list_termination_payments(self.cid)}
        from claimward.store_termination_payments import certificate_result

        self.assertEqual(certificate_result(rows["TP-1996A"])[0], Decimal("610000"))
        self.assertIn("additional Liquidated Damages do not apply", certificate_result(rows["TP-1996A"])[1])
        self.assertEqual(certificate_result(rows["TP-1996B"])[0], Decimal("-300000"))
        self.assertIn("debt payable to the Employer", certificate_result(rows["TP-1996B"])[1])
        self.assertEqual(certificate_result(rows["TP-1996C"])[0], Decimal("570000"))
        self.assertEqual(certificate_result(rows["TP-1996D"])[0], Decimal("-15000"))
        self.assertIn("does not name", certificate_result(rows["TP-1996D"])[1])
        totals = self.store.termination_payment_totals(self.cid)
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(
            totals["per_basis"],
            {"contractor_fundamental_breach": 2, "employer_convenience": 1, "employer_fundamental_breach": 1},
        )
        self.assertEqual(totals["by_currency"]["EGP"]["due_contractor"], Decimal("1180000"))
        self.assertEqual(totals["by_currency"]["EGP"]["debt_employer"], Decimal("300000"))
        self.assertEqual(totals["by_currency"]["USD"]["excess_advance"], Decimal("15000"))
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/termination-payments")
        self.assertEqual(status, 200)
        self.assertIn("GCC 62.1", payload.decode())

    def test_refusals_store_nothing(self):
        self.build()
        bad = (
            {"reference": ["TP-1996A⁠"]},
            {"reference": ["TP-X1"], "basis": [""]},
            {"reference": ["TP-X2"], "pcc_percent": [""]},
            {"reference": ["TP-X3"], "work_not_completed": [""]},
            {"reference": ["TP-X4"], "pcc_percent": ["101"]},
            {"reference": ["TP-X5"], "basis": ["employer_convenience"]},
            {
                "reference": ["TP-X6"],
                "basis": ["employer_convenience"],
                "work_not_completed": [""],
                "pcc_percent": [""],
            },
            {"reference": ["TP-X7"], "work_done": ["-1"]},
            {"reference": ["TP-X8"], "certificate_date": ["2028-02-01"]},
            {"reference": ["TP-X9"], "currency": [""]},
        )
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.termination_payment_totals(self.cid)["standing"], 4)

    def test_cancel_restore_correct(self):
        self.build()
        row = [r for r in self.store.list_termination_payments(self.cid) if r["reference"] == "TP-1996D"][0]
        status, *_ = self.post(f"/termination-payments/{row['id']}/cancel", {"reason": ["issued in error"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.store.termination_payment_totals(self.cid)["standing"], 3)
        status, *_ = self.post(f"/termination-payments/{row['id']}/restore", {"reason": ["reissued"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.store.termination_payment_totals(self.cid)["standing"], 4)
        status, *_ = self.post(
            f"/termination-payments/{row['id']}/correct", {"description": ["Corrected description"], "reason": ["typo"]}
        )
        self.assertEqual(status, 303)
        self.assertIn("Corrected description", self.store.get_termination_payment(row["id"])["description"])


if __name__ == "__main__":
    unittest.main()

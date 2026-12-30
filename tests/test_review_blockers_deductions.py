"""Money-integrity regressions: deductions, reprint, retention."""

import unittest
from decimal import Decimal

from claimward import importing
from claimward.domain import ZERO_PREVIOUS, compute_claim
from tests.review_blockers_base import ReviewBlockerBase
from tests.test_web_day import CONTRACT_FORM

D = Decimal


class ReviewBlockerDeductionsTest(ReviewBlockerBase):
    def test_b5_qty_amount_deduction_must_reconcile(self):
        contract_id = self.setup_contract()
        claim = self.create_claim(contract_id, {"A": 40, "B": 100}, ("2027-01-01", "2027-01-31"))
        self.submit(claim)
        ids = self.ids(contract_id)
        status, _, payload, _ = self.post(
            f"/claims/{claim}/deductions",
            {"item_id": [str(ids["B"])], "qty_deducted": ["10"], "amount_deducted": ["999999"], "reason": ["rejected"]},
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.list_deductions(claim), [])
        # The reconciling pair (10 x 500) is accepted and deducted once.
        status, *_ = self.post(
            f"/claims/{claim}/deductions",
            {"item_id": [str(ids["B"])], "qty_deducted": ["10"], "amount_deducted": ["5000"], "reason": ["rejected"]},
        )
        self.assertEqual(status, 303)
        status, *_ = self.post(f"/claims/{claim}/certify")
        self.assertEqual(status, 303)
        _, snapshot = self.store.last_certified(contract_id)
        self.assertEqual(snapshot["summary"]["other_deductions"], D("0"))
        line_b = [line for line in snapshot["lines"] if line["code"] == "B"][0]
        self.assertEqual(line_b["cum_qty"], D(90))

    def test_b5_file_qty_deduction_without_item_is_error(self):
        data = b"item_code,qty_deducted,amount_deducted,reason\n,10,5000,rejected work\n"
        rows, errors, _ = importing.parse_deductions("d.csv", data, ["A", "B"], expected_claim_no=1)
        self.assertEqual(rows, [])
        self.assertTrue(any(e["row"] == 2 for e in errors), errors)

    def test_b5_cross_claim_delete_refused(self):
        contract_id = self.setup_contract()
        claim1 = self.create_claim(contract_id, {"A": 40, "B": 100}, ("2027-01-01", "2027-01-31"))
        self.submit(claim1)
        ids = self.ids(contract_id)
        self.post(
            f"/claims/{claim1}/measurement-sheets",
            {
                "item_id": [str(ids["A"])],
                "location": ["x"],
                "dimensions": [""],
                "count": [""],
                "quantity": ["40"],
                "measured_on": [""],
                "measured_by": [""],
            },
        )
        sheet = self.store.list_measurement_sheets(claim1)[0]
        self.post(
            f"/claims/{claim1}/deductions",
            {"item_id": [str(ids["B"])], "qty_deducted": ["10"], "amount_deducted": ["0"], "reason": ["rejected"]},
        )
        deduction = self.store.list_deductions(claim1)[0]
        status, *_ = self.post(f"/claims/{claim1}/certify")
        self.assertEqual(status, 303)
        claim2 = self.create_claim(contract_id, {"A": 10}, ("2027-02-01", "2027-02-28"))
        self.submit(claim2)
        status, _, payload, _ = self.post(f"/claims/{claim2}/deductions/{deduction['id']}/delete")
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(len(self.store.list_deductions(claim1)), 1)
        status, _, payload, _ = self.post(f"/claims/{claim2}/measurement-sheets/{sheet['id']}/delete")
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(len(self.store.list_measurement_sheets(claim1)), 1)

    # B6 -----------------------------------------------------------------
    def test_b6_certified_reprint_frozen(self):
        contract_id = self.setup_contract()
        claim = self.create_claim(contract_id, {"A": 40, "B": 100, "C": 10}, ("2027-01-01", "2027-01-31"))
        self.certify(claim)
        before = self.text(self.app.handle("GET", f"/claims/{claim}/certified.csv"))
        self.assertIn("retention_pct,5", before)
        form = dict(CONTRACT_FORM, retention_pct=["10"], payment_due_days=["99"])
        self.post(f"/contracts/{contract_id}/settings", form)
        self.post(
            f"/contracts/{contract_id}/variations",
            {
                "number": ["VO-LATE"],
                "title": ["late"],
                "approved": ["yes"],
                "approval_date": ["2027-03-01"],
                "approval_ref": ["ref"],
                "lines": ["D,new,m2,10,100"],
            },
        )
        after = self.text(self.app.handle("GET", f"/claims/{claim}/certified.csv"))
        self.assertIn("retention_pct,5", after)
        self.assertIn("payment_due_days,28", after)
        self.assertIn("revised_contract_value,300000", after)
        self.assertNotIn("VO-LATE", after)
        page = self.text(self.app.handle("GET", f"/claims/{claim}/certified"))
        self.assertNotIn("VO-LATE", page)
        claimed = self.text(self.app.handle("GET", f"/claims/{claim}/claimed.csv"))
        self.assertIn("retention_pct,5", claimed)
        self.assertNotIn("VO-LATE", claimed)

    # B7 -----------------------------------------------------------------
    def test_b7_manual_release_capped_and_mode_bound(self):
        contract = {
            "rounding_rule": "line_half_up_2",
            "contract_amount": "300000",
            "retention_pct": "5",
            "retention_release_mode": "manual",
            "advance_kind": "none",
            "advance_value": None,
            "advance_recovery_method": "manual",
            "advance_recovery_value": None,
            "ld_rate_kind": "none",
            "ld_rate_value": None,
            "ld_cap_kind": "none",
            "ld_cap_value": None,
            "ld_cap_basis": "original",
            "rerate_mode": "no_adjustment",
        }
        lines = [
            {
                "code": "A",
                "description": "a",
                "unit": "m3",
                "rate": D(1000),
                "boq_qty": D(100),
                "prev_cum_qty": D(0),
                "prev_amount": D(0),
                "cum_qty": D(40),
            }
        ]
        result = compute_claim(contract, lines, dict(ZERO_PREVIOUS), retention_release_manual=D("999999"))
        summary = result["summary"]
        self.assertGreaterEqual(summary["retention_held_cum"], D(0))
        self.assertLessEqual(summary["retention_released"], D("2000.00"))
        # Non-manual mode: a manual amount is not honoured.
        contract["retention_release_mode"] = "full_at_final"
        result = compute_claim(contract, lines, dict(ZERO_PREVIOUS), retention_release_manual=D("999999"))
        self.assertEqual(result["summary"]["retention_released"], D(0))

    def test_b7_web_refuses_release_above_held_naming_it(self):
        contract_id = self.setup_contract(retention_release_mode=["manual"])
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/claims",
            self.claim_form(contract_id, {"A": 40}, ("2027-01-01", "2027-01-31"), retention_release=["999999"]),
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("2,000", payload.decode())
        self.assertEqual(self.store.list_claims(contract_id), [])
        # And in a non-manual mode any manual amount is refused.
        # Distinct visible name: duplicate contract names are refused
        # so the second contract names itself apart.
        contract2 = self.setup_contract(name=["عقد مدرسة النور — Al-Noor School (non-manual)"])
        status, _, payload, _ = self.post(
            f"/contracts/{contract2}/claims",
            self.claim_form(contract2, {"A": 40}, ("2027-01-01", "2027-01-31"), retention_release=["100"]),
        )
        self.assertEqual(status, 400, payload.decode())

    # Minors ---------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()

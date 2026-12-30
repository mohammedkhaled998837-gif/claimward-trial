"""Subcontractor date chronology.

A sub-claim cannot be certified before its period starts, and a
subcontract's defects period cannot end before its completion date.
Both refusals name both dates and save nothing; boundary same-day
dates stay accepted.
"""

import unittest

from tests.test_subcontractors import SubcontractorTest


class SubcontractorDates236Test(SubcontractorTest):
    def test_certified_before_period_start_refused(self):
        cid = self.main_contract()
        self.main_claim(cid, ("2026-01-01", "2026-01-31"), {"03.02": 600, "04.01": 0, "03.01": 0})
        sub = self.add_sub(cid, "SUB-D236", "after_certification", 14, 5, "0.00", 0)
        self.add_item(sub, "D-01", "m2", 2400, "150.00", "03.02")
        status, _, payload, headers = self.post(
            f"/subcontractors/{sub}/claims", {"period_from": ["2026-01-01"], "period_to": ["2026-01-31"]}
        )
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        item_id = self.store.list_sub_items(sub)[0]["id"]
        status, *_ = self.post(
            f"/subclaims/{claim_id}/quantities", {f"qty_{item_id}": ["10"], f"sheet_{item_id}": ["MS-D236"]}
        )
        self.assertEqual(status, 303)
        status, *_ = self.post(f"/subclaims/{claim_id}/submit", {})
        self.assertEqual(status, 303)

        status, _, payload, _ = self.post(
            f"/subclaims/{claim_id}/certify",
            {"certified_date": ["2025-12-31"], "main_received_date": [""], "certifier": ["مهندس المكتب الفني"]},
        )
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("2025-12-31", text)
        self.assertIn("2026-01-01", text)
        claim = self.store.get_sub_claim(claim_id)
        self.assertEqual(claim["status"], "submitted")
        self.assertFalse(claim["certified_date"])

        # Boundary: certifying on the period's first day is accepted.
        status, _, payload, _ = self.post(
            f"/subclaims/{claim_id}/certify",
            {"certified_date": ["2026-01-01"], "main_received_date": [""], "certifier": ["مهندس المكتب الفني"]},
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.get_sub_claim(claim_id)["status"], "certified")

    def test_defects_end_before_completion_refused(self):
        cid = self.main_contract()
        form = {
            "code": ["SUB-E236"],
            "name_ar": ["مقاول باطن"],
            "name_en": ["SUB-E236"],
            "scope_ar": ["نطاق"],
            "scope_en": ["scope"],
            "currency": ["EGP"],
            "due_rule": ["after_certification"],
            "due_days": ["14"],
            "retention_pct": ["5"],
            "retention_release": ["as written in subcontract"],
            "advance_amount": ["0"],
            "advance_recovery_pct": ["0"],
            "rounding_rule": ["line_half_up_2"],
            "interest_basis": ["Not agreed - show days late only"],
            "delay_damages": ["None - explicitly none"],
            "tax_withholding": ["None - explicitly none"],
            "stated_price": ["100000"],
            "completion_date": ["2026-03-31"],
            "defects_end_date": ["2026-03-30"],
            "negative_net_rule": ["carry_forward_excess"],
            "tax_pct": ["0"],
            "delay_damages_amount": ["0"],
        }
        status, _, payload, _ = self.post(f"/contracts/{cid}/subcontractors", form)
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("2026-03-30", text)
        self.assertIn("2026-03-31", text)
        self.assertEqual(self.store.list_subcontracts(cid), [])

        # Boundary: defects ending on the completion day is accepted.
        form["defects_end_date"] = ["2026-03-31"]
        status, _, payload, _ = self.post(f"/contracts/{cid}/subcontractors", form)
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_subcontracts(cid)), 1)


if __name__ == "__main__":
    unittest.main()

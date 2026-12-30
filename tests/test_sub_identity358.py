"""Subcontractor identity.

'SUB358', ' sub358 ' and 'SUB<ZWSP>358' are one subcontract, never
three indistinguishable ones splitting its claims and payments.
The same identity applies to a subcontract item code.  Refusals
name the existing code and save nothing; a genuinely different
code still works.
"""

import unittest

from tests.test_subcontractors import SubcontractorTest


class SubIdentity358Test(SubcontractorTest):
    def sub_form(self, code):
        return {
            "code": [code],
            "name_ar": ["مقاول باطن"],
            "name_en": [code],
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
            "completion_date": ["2027-03-31"],
            "defects_end_date": ["2028-03-31"],
            "negative_net_rule": ["carry_forward_excess"],
            "tax_pct": ["0"],
            "delay_damages_amount": ["0"],
        }

    def test_subcontract_code_variants_refused(self):
        cid = self.main_contract()
        status, _, payload, headers = self.post(f"/contracts/{cid}/subcontractors", self.sub_form("SUB358"))
        self.assertEqual(status, 303, payload.decode())
        for variant in (" sub358 ", "SUB\u200b358", "Sub358"):
            status, _, payload, _ = self.post(f"/contracts/{cid}/subcontractors", self.sub_form(variant))
            text = payload.decode()
            self.assertEqual(status, 400, (variant, text))
            self.assertIn("SUB358", text)
            self.assertEqual(len(self.store.list_subcontracts(cid)), 1)
        # A genuinely different code still works.
        status, _, payload, _ = self.post(f"/contracts/{cid}/subcontractors", self.sub_form("SUB359"))
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_subcontracts(cid)), 2)

    def test_sub_item_code_variants_refused(self):
        cid = self.main_contract()
        sub = self.add_sub(cid, "SUB358I", "after_certification", 14, 5, "0.00", 0)
        self.add_item(sub, "S-01", "m2", 100, "10.00", "03.02")
        for variant in ("s-01", "S-\u200b01"):
            status, _, payload, _ = self.post(
                f"/subcontractors/{sub}/items",
                {
                    "code": [variant],
                    "description_ar": ["بند"],
                    "description_en": [variant],
                    "unit": ["m2"],
                    "contract_qty": ["5"],
                    "rate": ["10.00"],
                    "main_item_code": ["03.02"],
                },
            )
            text = payload.decode()
            self.assertEqual(status, 400, (variant, text))
            self.assertIn("S-01", text)
            self.assertEqual(len(self.store.list_sub_items(sub)), 1)
        self.add_item(sub, "S-02", "m2", 50, "10.00", "03.02")
        self.assertEqual(len(self.store.list_sub_items(sub)), 2)


if __name__ == "__main__":
    unittest.main()

"""Huge identity/name texts refused by name.

Claim prepared_by/consultant_name, contract owner (and the other
short identity fields on the contract form), subcontractor names
and payment references past the 300-character name limit are a
paste accident, not a name: refused naming the actual length and
the limit, nothing saved.  A name at exactly the limit still saves.
A payment allocating to another contract's claim names that other
contract instead of a bare sum mismatch.
"""

from decimal import Decimal

from tests.test_web_day import CONTRACT_FORM, WebDayTest

HUGE = "x" * 100428
AT_LIMIT = "y" * 300
OVER_LIMIT = "z" * 301


class Names418Fix428Test(WebDayTest):
    def test_contract_owner_huge_refused_named(self):
        form = dict(CONTRACT_FORM, owner=[HUGE])
        status, _, payload, _ = self.post("/contracts", form)
        self.assertEqual(status, 400)
        text = payload.decode("utf-8")
        self.assertIn("owner", text)
        self.assertIn("100428", text)
        self.assertIn("300", text)
        self.assertEqual(self.store.list_contracts(), [])

    def test_contract_identity_fields_all_named_at_once(self):
        form = dict(
            CONTRACT_FORM, owner=[OVER_LIMIT], consultant=[OVER_LIMIT], engineer=[OVER_LIMIT], project=[OVER_LIMIT]
        )
        status, _, payload, _ = self.post("/contracts", form)
        self.assertEqual(status, 400)
        text = payload.decode("utf-8")
        for field in ("owner", "consultant", "engineer", "project"):
            self.assertIn(field, text)
        self.assertIn("301", text)
        self.assertEqual(self.store.list_contracts(), [])

    def test_contract_owner_at_limit_saves(self):
        form = dict(CONTRACT_FORM, owner=[AT_LIMIT])
        status, _, payload, _ = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode("utf-8"))
        self.assertEqual(self.store.list_contracts()[0]["owner"], AT_LIMIT)

    def test_claim_names_huge_refused_named(self):
        cid = self.create_contract()
        self.import_boq(cid)
        ids = self.item_ids(cid)
        form = {
            "period_from": ["2027-01-01"],
            "period_to": ["31/01/2027"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{ids['A']}": ["40"],
            "prepared_by": [HUGE],
            "consultant_name": [HUGE],
        }
        status, _, payload, _ = self.post(f"/contracts/{cid}/claims", form)
        self.assertEqual(status, 400)
        text = payload.decode("utf-8")
        self.assertIn("prepared_by", text)
        self.assertIn("consultant_name", text)
        self.assertIn("100428", text)
        self.assertEqual(self.store.list_claims(cid), [])

    def test_claim_name_edit_huge_refused_named(self):
        cid = self.create_contract()
        self.import_boq(cid)
        claim = self.create_claim(cid, {"A": 40})
        ids = self.item_ids(cid)
        form = {
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"cum_{ids['A']}": ["40"],
            "prepared_by": [OVER_LIMIT],
            "consultant_name": ["الاستشاري"],
        }
        status, _, payload, _ = self.post(f"/claims/{claim}/quantities", form)
        self.assertEqual(status, 400, payload.decode("utf-8"))
        self.assertIn("prepared_by", payload.decode("utf-8"))
        self.assertNotEqual(self.store.get_claim(claim)["prepared_by"], OVER_LIMIT)

    def test_subcontractor_name_huge_refused_named(self):
        cid = self.create_contract()
        form = {
            "code": ["SUB428"],
            "name_ar": [HUGE],
            "name_en": ["Sub428"],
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
        status, _, payload, _ = self.post(f"/contracts/{cid}/subcontractors", form)
        self.assertEqual(status, 400, payload.decode("utf-8"))
        text = payload.decode("utf-8")
        self.assertIn("name_ar", text)
        self.assertIn("100428", text)
        self.assertEqual(self.store.list_subcontracts(cid), [])

    def _certified_claim(self, cid):
        self.import_boq(cid)
        claim = self.create_claim(cid, {"A": 40, "B": 100, "C": 10})
        self.post(f"/claims/{claim}/submit")
        self.post(f"/claims/{claim}/certify")
        return claim

    def test_payment_reference_huge_refused_named(self):
        cid = self.create_contract()
        claim = self._certified_claim(cid)
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/payments",
            {"reference": [HUGE], "date_paid": ["2027-02-10"], "amount": ["1000"], f"alloc_{claim}": ["1000"]},
        )
        self.assertEqual(status, 400, payload.decode("utf-8"))
        text = payload.decode("utf-8")
        self.assertIn("reference", text)
        self.assertIn("100428", text)
        self.assertEqual(self.store.list_payments(cid), [])
        # At the limit the same payment records.
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/payments",
            {"reference": [AT_LIMIT], "date_paid": ["2027-02-10"], "amount": ["1000"], f"alloc_{claim}": ["1000"]},
        )
        self.assertEqual(status, 303, payload.decode("utf-8"))
        self.assertEqual(self.store.list_payments(cid)[0]["reference"], AT_LIMIT)

    def test_cross_contract_allocation_names_other_contract(self):
        cid1 = self.create_contract()
        claim1 = self._certified_claim(cid1)
        form2 = dict(CONTRACT_FORM, name=["عقد ثان 428"])
        status, _, payload, headers = self.post("/contracts", form2)
        self.assertEqual(status, 303, payload.decode("utf-8"))
        cid2 = int(headers["Location"].rsplit("/", 1)[1])
        claim2 = self._certified_claim(cid2)
        # Payment on contract 1 allocating to contract 2's claim,
        # amount equal to the allocation so the sum itself is right.
        status, _, payload, _ = self.post(
            f"/contracts/{cid1}/payments",
            {"reference": ["PAY428"], "date_paid": ["2027-02-10"], "amount": ["1000"], f"alloc_{claim2}": ["1000"]},
        )
        self.assertEqual(status, 400, payload.decode("utf-8"))
        text = payload.decode("utf-8")
        self.assertIn("another contract", text)
        self.assertIn(str(cid2), text)
        self.assertEqual(self.store.list_payments(cid1), [])
        # The same money to its own claim still records.
        status, _, payload, _ = self.post(
            f"/contracts/{cid1}/payments",
            {"reference": ["PAY428"], "date_paid": ["2027-02-10"], "amount": ["1000"], f"alloc_{claim1}": ["1000"]},
        )
        self.assertEqual(status, 303, payload.decode("utf-8"))
        self.assertEqual(Decimal(self.store.list_payments(cid1)[0]["amount"]), Decimal("1000"))

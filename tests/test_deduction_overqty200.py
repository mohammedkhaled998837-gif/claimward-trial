"""A quantity deduction larger than the claimed cumulative
quantity is refused when recorded (form and file), naming the figures,
instead of being accepted and only stopping certification later."""

from tests.test_web_day import WebDayTest, body_text


class DeductionOverQty200Test(WebDayTest):
    def submitted_claim_a40(self):
        contract_id = self.create_contract()
        self.import_boq(contract_id)
        claim = self.create_claim(contract_id, {"A": 40, "B": 0, "C": 0})
        status, *_ = self.post(f"/claims/{claim}/submit")
        self.assertEqual(status, 303)
        return contract_id, claim

    def deduct(self, claim, item_id, qty, amount, reason):
        return self.post(
            f"/claims/{claim}/deductions",
            {
                "item_id": [str(item_id)],
                "qty_deducted": [str(qty)],
                "amount_deducted": [str(amount)],
                "reason": [reason],
            },
        )

    def test_form_over_claimed_cumulative_refused_with_figures(self):
        contract_id, claim = self.submitted_claim_a40()
        a = self.item_ids(contract_id)["A"]
        # 41 > claimed cumulative 40: refused at record, nothing stored.
        status, _, payload, _ = self.deduct(claim, a, 41, 41000, "زيادة")
        self.assertEqual(status, 400)
        text = body_text((status, None, payload, None))
        for figure in ("41", "40", "1"):
            self.assertIn(figure, text)
        self.assertEqual(self.store.list_deductions(claim), [])
        # 25 fits; a second 16 (25+16=41>40) is refused naming total.
        status, *_ = self.deduct(claim, a, 25, 25000, "جزء أول")
        self.assertEqual(status, 303)
        status, _, payload, _ = self.deduct(claim, a, 16, 16000, "جزء تاني")
        self.assertEqual(status, 400)
        text = payload.decode("utf-8")
        for figure in ("25", "16", "41", "40"):
            self.assertIn(figure, text)
        self.assertEqual(len(self.store.list_deductions(claim)), 1)
        # Exactly the remaining 15 fits and certifies to cum 0.
        status, *_ = self.deduct(claim, a, 15, 15000, "الباقي")
        self.assertEqual(status, 303)
        status, *_ = self.post(f"/claims/{claim}/certify")
        self.assertEqual(status, 303)

    def test_file_over_claimed_cumulative_imports_nothing(self):
        contract_id, claim = self.submitted_claim_a40()
        data = ("claim_no,item_code,quantity_deducted,amount_deducted,reason\n1,A,41,41000,زيادة عن المطلوب\n").encode()
        status, _, payload, _ = self.post(
            f"/claims/{claim}/deductions", {"encoding": ["utf-8"]}, files={"deductions_file": ("deduct200.csv", data)}
        )
        self.assertEqual(status, 400)
        text = payload.decode("utf-8")
        self.assertIn("0 imported", text)
        self.assertIn("41", text)
        self.assertIn("40", text)
        self.assertEqual(self.store.list_deductions(claim), [])

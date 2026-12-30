"""Name the BOQ-vs-contract-amount difference on the contract page.

Hand figures: contract amount 300,000 (CONTRACT_FORM).
- BOQ A 100x1000 + B 200x500 = 200,000 -> difference -100,000,
  -33.33% of the original contract amount (denominator named).
- BOQ A+B+C (BOQ_CSV) = 300,000 -> matches exactly, difference 0.
- No BOQ yet -> difference not computed, never a guessed -100%.
The program changes neither figure; correction stays on screen
(reverse/delete BOQ items, correct contract settings).
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

SHORT_BOQ = ("code,description,unit,qty,rate\nA,حفر Excavation,m3,100,1000\nB,خرسانة Concrete,m3,200,500\n").encode()


class ContractBoqReconciliation182Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def import_boq(self, data):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", data)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})
        self.assertEqual(status, 303, payload.decode())

    def contract_text(self):
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}", {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_no_boq_yet_difference_not_computed(self):
        text = self.contract_text()
        self.assertIn("BOQ vs contract amount", text)
        self.assertIn("no BOQ imported yet", text)
        self.assertIn("difference not computed", text)
        self.assertNotIn("-100.00%", text)

    def test_short_boq_difference_named_with_denominator(self):
        self.import_boq(SHORT_BOQ)
        text = self.contract_text()
        self.assertIn("200,000.00", text)
        self.assertIn("Difference (BOQ − contract): -100,000.00", text)
        self.assertIn("-33.33% of the original contract amount", text)
        self.assertIn("does not change either figure", text)

    def test_exact_boq_matches_contract_amount(self):
        self.import_boq(BOQ_CSV)
        text = self.contract_text()
        self.assertIn("matches the original contract amount exactly", text)
        self.assertIn("Difference (BOQ − contract): 0.00", text)


if __name__ == "__main__":
    unittest.main()

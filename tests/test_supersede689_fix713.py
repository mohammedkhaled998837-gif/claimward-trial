"""Second supersede, leading-zero field names, unapplied VO withdraw.

Hand figures: contract 200,000; BOQ A 100x1000 + B 50x2000.
Claim 1 A40+B20: gross 80,000, retention 5% 4,000, advance
recovery 10% 8,000, net 68,000 certified.  A corrected draft of
claim 1 already exists, so superseding claim 1 again must refuse
by name pointing at that draft instead of crashing on the
(contract, number, version) uniqueness rule.  A payment field
alloc_01 beside alloc_1, and quantity fields current_01/cum_01
beside the canonical names, must refuse by name: only the
canonical field is read, so the typed value would vanish unnamed.
An unapproved, never-applied VO (item X713 does not exist) must
stay withdrawable after claim 1 certifies; no claim stands on it.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

D = Decimal
BOQ = ("code,description,unit,qty,rate\nA,حفر Excavation,m3,100,1000\nB,خرسانة Concrete,m3,50,2000\n").encode()


class Supersede689Fix713Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        if path.endswith("/submit"):
            form.setdefault("submitted_date", ["2027-02-01"])
        if path.endswith("/certify"):
            form.setdefault("certificate_date", ["2027-02-05"])
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def setup_certified(self):
        form = dict(CONTRACT_FORM, contract_amount=["200000"])
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq713.csv", BOQ)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, *_ = self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303)
        ids = {i["code"]: i["id"] for i in self.store.list_items(cid)}
        status, _, payload, headers = self.post(
            f"/contracts/{cid}/claims",
            {
                "period_from": ["2027-01-01"],
                "period_to": ["2027-01-31"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
                f"current_{ids['A']}": ["40"],
                f"current_{ids['B']}": ["20"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        claim1 = int(headers["Location"].rsplit("/", 1)[1])
        self.assertEqual(self.post(f"/claims/{claim1}/submit")[0], 303)
        self.assertEqual(self.post(f"/claims/{claim1}/certify")[0], 303)
        return cid, ids, claim1

    def test_second_supersede_refused_named_pointing_at_draft(self):
        cid, ids, claim1 = self.setup_certified()
        status, _, payload, headers = self.post(f"/claims/{claim1}/supersede")
        self.assertEqual(status, 303, payload.decode())
        corrected = int(headers["Location"].rsplit("/", 1)[1].split("?")[0])
        before = [(c["id"], c["number"], c["version"], c["status"]) for c in self.store.list_claims(cid)]

        status, _, payload, _ = self.post(f"/claims/{claim1}/supersede")
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("corrected version already exists", text)
        self.assertIn("Nothing was changed", text)
        self.assertIn(f"/claims/{corrected}", text)
        after = [(c["id"], c["number"], c["version"], c["status"]) for c in self.store.list_claims(cid)]
        self.assertEqual(after, before)

    def test_leading_zero_alloc_field_refused_named_nothing_saved(self):
        cid, ids, claim1 = self.setup_certified()
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/payments",
            {
                "reference": ["PAY713"],
                "date_paid": ["2027-02-10"],
                "amount": ["1000"],
                f"alloc_{claim1}": ["1000"],
                f"alloc_0{claim1}": ["777777"],
            },
        )
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn(f"alloc_0{claim1}", text)
        self.assertIn("777777", text)
        self.assertIn("nothing was saved", text)
        self.assertEqual(self.store.list_payments(cid), [])

        # A blank leading-zero field entered nothing and stays harmless.
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/payments",
            {
                "reference": ["PAY713"],
                "date_paid": ["2027-02-10"],
                "amount": ["1000"],
                f"alloc_{claim1}": ["1000"],
                f"alloc_0{claim1}": [""],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_payments(cid)), 1)

    def test_leading_zero_quantity_fields_refused_named(self):
        cid, ids, claim1 = self.setup_certified()
        status, _, payload, headers = self.post(f"/claims/{claim1}/supersede")
        self.assertEqual(status, 303, payload.decode())
        corrected = int(headers["Location"].rsplit("/", 1)[1].split("?")[0])
        for field in (f"current_0{ids['A']}", f"cum_0{ids['A']}"):
            status, _, payload, _ = self.post(
                f"/claims/{corrected}/quantities",
                {
                    "delay_days": ["0"],
                    "retention_release": ["0"],
                    "advance_recovery": ["0"],
                    "is_final": ["no"],
                    f"current_{ids['A']}": ["41"],
                    f"current_{ids['B']}": ["20"],
                    field: ["999"],
                },
            )
            text = payload.decode()
            self.assertEqual(status, 400, text)
            self.assertIn(field, text)
            self.assertIn("999", text)
            self.assertIn("Nothing was saved", text)
        lines = self.store.claim_quantities(corrected)
        self.assertEqual(lines[ids["A"]], D("40"))

    def test_unapplied_unapproved_vo_withdrawable_after_certified(self):
        cid, ids, claim1 = self.setup_certified()
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/variations",
            {
                "number": ["VO2-713"],
                "title": ["عزل إضافي"],
                "approved": ["no"],
                "lines": ["X713,عزل مائي,m2,10,1000"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        vo = next(v for v in self.store.list_variations(cid) if v["number"] == "VO2-713")
        self.assertFalse(vo["approved"])
        self.assertFalse(vo["applied"])
        self.assertNotIn("X713", ids)

        status, _, payload, _ = self.post(
            f"/variations/{vo['id']}/withdraw",
            {"withdraw_reason": ["لن يُعتمد"]},
        )
        self.assertEqual(status, 303, payload.decode())
        kept = next(v for v in self.store.list_variations(cid) if v["id"] == vo["id"])
        self.assertTrue(kept["withdrawn"])


if __name__ == "__main__":
    unittest.main()

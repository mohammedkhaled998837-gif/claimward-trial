"""Amending a VO's qty/rate after a submitted/certified claim stands on
its lines must refuse by name, like withdrawing it does.

Hand calc: contract 300,000 (A 100x1000, B 200x500, C 50x2000).
Approved VO-673 adds V673 10x1000 = 10,000, revised 310,000.  Claim 1
claims V673 cum 10: gross 10,000, retention 5% = 500, advance
recovery 10% = 1,000, net 8,500 certified.  Amending the VO down to
1x100 = 100 (revised 300,100) afterwards would leave the certified
10,000 in the cumulative gross with no clawback: 9,900 overpaid
against the revised sum.  The amend must refuse and change nothing;
a title-only amend stays possible, and a draft claim does not freeze
the VO because its figures are not yet submitted.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class VoAmendAfterCertifiedTest(unittest.TestCase):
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

    def create_contract_with_boq(self):
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        contract_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, *_ = self.post(f"/contracts/{contract_id}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303)
        return contract_id

    def record_vo(self, contract_id, number, lines):
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/variations",
            {
                "number": [number],
                "title": ["عزل إضافي"],
                "approved": ["yes"],
                "approval_date": ["2027-01-15"],
                "approval_ref": ["REF-673"],
                "lines": [lines],
                "vo_resolution": ["rate_change"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        return next(v for v in self.store.list_variations(contract_id) if v["number"] == number)

    def create_claim(self, contract_id, current):
        ids = {i["code"]: i["id"] for i in self.store.list_items(contract_id)}
        form = {
            "period_from": ["2027-01-01"],
            "period_to": ["2027-01-31"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
        }
        for code, item_id in ids.items():
            form[f"current_{item_id}"] = [str(current.get(code, 0))]
        status, _, payload, headers = self.post(f"/contracts/{contract_id}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1])

    def amend(self, vo, qty, rate, title="عزل إضافي"):
        line = vo["lines"][0]
        return self.post(
            f"/variations/{vo['id']}/amend",
            {
                "title": [title],
                "approval_date": ["2027-01-15"],
                "approval_ref": ["REF-673"],
                f"line_qty_{line['id']}": [str(qty)],
                f"line_rate_{line['id']}": [str(rate)],
            },
        )

    def revised(self, contract_id):
        return self.store.revised_contract_value(self.store.get_contract(contract_id))

    def test_amend_qty_rate_after_certified_claim_refused_named(self):
        contract_id = self.create_contract_with_boq()
        vo = self.record_vo(contract_id, "VO-673", "V673,عزل مائي,m2,10,1000")
        self.assertEqual(self.revised(contract_id), D("310000"))
        claim_id = self.create_claim(contract_id, {"V673": 10})
        self.assertEqual(self.post(f"/claims/{claim_id}/submit")[0], 303)
        self.assertEqual(self.post(f"/claims/{claim_id}/certify")[0], 303)

        status, _, payload, _ = self.amend(vo, 1, 100)
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("VO-673", text)
        self.assertIn("V673", text)
        self.assertIn("certified", text)
        self.assertIn("nothing was changed", text)
        # Nothing moved: VO value, item qty/rate and revised sum stand.
        kept = self.store.list_variations(contract_id)[0]
        self.assertEqual(D(kept["value"]), D("10000"))
        self.assertEqual(D(kept["lines"][0]["qty_delta"]), D("10"))
        item = next(i for i in self.store.list_items(contract_id) if i["code"] == "V673")
        self.assertEqual(D(item["boq_qty"]), D("10"))
        self.assertEqual(D(item["rate"]), D("1000"))
        self.assertEqual(self.revised(contract_id), D("310000"))

        # A title-only amend (same qty/rate) is still a correction path.
        status, _, payload, _ = self.amend(vo, 10, 1000, title="عزل إضافي مصحح")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.list_variations(contract_id)[0]["title"], "عزل إضافي مصحح")
        self.assertEqual(self.revised(contract_id), D("310000"))

    def test_amend_rate_after_submitted_claim_refused_named(self):
        contract_id = self.create_contract_with_boq()
        vo = self.record_vo(contract_id, "VO-673", "V673,عزل مائي,m2,10,1000")
        claim_id = self.create_claim(contract_id, {"V673": 10})
        self.assertEqual(self.post(f"/claims/{claim_id}/submit")[0], 303)

        status, _, payload, _ = self.amend(vo, 10, 900)
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("submitted", text)
        self.assertEqual(self.revised(contract_id), D("310000"))

    def test_amend_with_only_draft_claim_still_works(self):
        contract_id = self.create_contract_with_boq()
        vo = self.record_vo(contract_id, "VO-673", "V673,عزل مائي,m2,10,1000")
        self.create_claim(contract_id, {"V673": 10})

        # 12x900 = 10,800; revised 310,800.
        status, _, payload, _ = self.amend(vo, 12, 900)
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.revised(contract_id), D("310800"))

    def test_amend_when_certified_claim_does_not_stand_on_vo(self):
        contract_id = self.create_contract_with_boq()
        claim_id = self.create_claim(contract_id, {"A": 10})
        self.assertEqual(self.post(f"/claims/{claim_id}/submit")[0], 303)
        self.assertEqual(self.post(f"/claims/{claim_id}/certify")[0], 303)
        vo = self.record_vo(contract_id, "VO-673", "V673,عزل مائي,m2,10,1000")

        # The certified claim never claimed V673, so correcting the VO
        # to 1x100 = 100 (revised 300,100) cannot overpay it.
        status, _, payload, _ = self.amend(vo, 1, 100)
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.revised(contract_id), D("300100"))

    def test_amend_repriced_item_with_certified_cum_refused(self):
        contract_id = self.create_contract_with_boq()
        # A +13 @1010 reprices the whole item: 113x1010-100,000 = 14,130.
        vo = self.record_vo(contract_id, "VO-673", "A,,,13,1010")
        self.assertEqual(self.revised(contract_id), D("314130"))
        claim_id = self.create_claim(contract_id, {"A": 10})
        self.assertEqual(self.post(f"/claims/{claim_id}/submit")[0], 303)
        self.assertEqual(self.post(f"/claims/{claim_id}/certify")[0], 303)

        status, _, payload, _ = self.amend(vo, 13, 900)
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("certified", text)
        self.assertEqual(self.revised(contract_id), D("314130"))


if __name__ == "__main__":
    unittest.main()

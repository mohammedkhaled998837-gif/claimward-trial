"""Case 12: a correction today on an old document uses its own terms.

Hand figures (gross 10,000 = A 10 x 1000 unless stated):
retention 10% = 1,000.00, net 9,000; after retention becomes 20% a
word-only correction still withholds 1,000.00, difference 0.00.
BOQ rate 100 -> 130, qty 10 corrected to 9: 9 x 100 = 900.00,
not 9 x 130 = 1,170.00.
Price adjustment A=0.5 B=0.5 Io=100 Im=110: Pc=1.05, +500.00;
Im later 120 (Pc 1.10 = +1,000) must not reprice the correction.
Advance recovery 10% of gross = 1,000.00; later 20% keeps 1,000.00.
Delay damages 100/day x 10 = 1,000.00; later 200/day keeps 1,000.00.
Interest 10,000 due 2027-01-29 paid 2027-02-28, 30 days at 12%
actual/365 = 98.63; rate later 24% keeps 98.63, not 197.26.
Sub: gross 10 x 1000 = 10,000, retention 5% = 500, tax 5% = 500,
net 9,000; terms later retention/tax 10% and rate 1300, qty 10 -> 9:
gross 9,000, retention 450, tax 450, net 8,100.
"""

import json
import unittest
from decimal import Decimal

from claimward.domain import from_jsonable
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

D = Decimal


class Case12OldTermsTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def build(self, boq_rate="1000", **over):
        form = dict(
            CONTRACT_FORM,
            contract_amount=["1000000"],
            retention_pct=["0"],
            advance_kind=["amount"],
            advance_value=["0"],
            advance_recovery_method=["manual"],
            advance_recovery_value=[""],
            ld_rate_kind=["none"],
            ld_rate_value=[""],
            ld_cap_kind=["none"],
            ld_cap_value=[""],
            interest_enabled=["yes"],
            interest_rate_pct=["12"],
            interest_day_count=["actual/365"],
            price_adjustment_basis=["off"],
            price_fixed_a=[""],
            price_retention_base=[""],
            price_inputs=[""],
        )
        form.update(over)
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        cid = int(headers["Location"].rsplit("/", 1)[1])
        boq = f"code,description,unit,qty,rate\nA,works,lot,200,{boq_rate}\n".encode()
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("b.csv", boq)}
        )
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.assertEqual(self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})[0], 303)
        item = self.store.list_items(cid)[0]
        return cid, item, form

    def claim(self, cid, item, qty, delay="0", cert="2027-02-01", period=("2027-01-01", "2027-01-31")):
        form = {
            "period_from": [period[0]],
            "period_to": [period[1]],
            "delay_days": [delay],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{item['id']}": [str(qty)],
        }
        status, _, payload, headers = self.post(f"/contracts/{cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.assertEqual(self.post(f"/claims/{claim_id}/submit", {"submitted_date": [period[1]]})[0], 303)
        status, _, payload, _ = self.post(
            f"/claims/{claim_id}/certify", {"certificate_date": [cert], "confirm_overpaid": ["1"]}
        )
        self.assertEqual(status, 303, payload.decode())
        return claim_id

    def correct(self, item, claim_id, qty, delay="0"):
        status, _, payload, headers = self.post(f"/claims/{claim_id}/supersede")
        self.assertEqual(status, 303, payload.decode())
        corrected = int(headers["Location"].rsplit("/", 1)[1].split("?")[0])
        form = {
            "delay_days": [delay],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{item['id']}": [str(qty)],
        }
        status, _, payload, _ = self.post(f"/claims/{corrected}/quantities", form)
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.post(f"/claims/{corrected}/submit", {"submitted_date": ["2027-03-01"]})[0], 303)
        status, _, payload, _ = self.post(
            f"/claims/{corrected}/certify", {"certificate_date": ["2027-03-02"], "confirm_overpaid": ["1"]}
        )
        self.assertEqual(status, 303, payload.decode())
        return corrected

    def summary(self, claim_id):
        claim = self.store.get_claim(claim_id)
        raw = claim["certified_snapshot_json"] or claim["snapshot_json"]
        return from_jsonable(json.loads(raw))["summary"]

    def change_settings(self, cid, form, **over):
        changed = dict(form)
        changed.update(over)
        changed["confirm_settings_history_change"] = ["1"]
        changed["confirm_currency_change"] = ["1"]
        status, _, payload, _ = self.post(f"/contracts/{cid}/settings", changed)
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("Settings corrected", payload.decode())

    def test_retention_word_only_correction_keeps_old_pct(self):
        cid, item, form = self.build(retention_pct=["10"])
        claim_id = self.claim(cid, item, 10)
        self.assertEqual(self.summary(claim_id)["retention_withheld"], D("1000.00"))
        self.change_settings(cid, form, retention_pct=["20"])
        corrected = self.correct(item, claim_id, 10)
        s = self.summary(corrected)
        self.assertEqual(s["retention_withheld"], D("1000.00"))
        self.assertEqual(s["net_current"], D("9000.00"))

    def test_boq_rate_change_qty_correction_at_old_rate(self):
        cid, item, _ = self.build(boq_rate="100")
        claim_id = self.claim(cid, item, 10)
        self.assertEqual(self.summary(claim_id)["gross_current"], D("1000.00"))
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/variations",
            {
                "number": ["VO-12"],
                "title": ["rate"],
                "approved": ["yes"],
                "approval_date": ["2027-02-10"],
                "approval_ref": ["ref 12"],
                "lines": ["A,,,0,130"],
                "vo_resolution": ["rate_change"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        corrected = self.correct(item, claim_id, 9)
        self.assertEqual(self.summary(corrected)["gross_current"], D("900.00"))

    def test_price_index_change_keeps_old_adjustment(self):
        price = {
            "price_adjustment_basis": ["spd-gcc49-formula"],
            "price_fixed_a": ["0.5"],
            "price_retention_base": ["adjusted_certified"],
            "price_inputs": ["حديد | Steel | 0.5 | 100 | 110 | Publisher | Bulletin 2027-01 | 2027-01"],
        }
        cid, item, form = self.build(**price)
        claim_id = self.claim(cid, item, 10)
        self.assertEqual(self.summary(claim_id)["price_adjustment"], D("500.00"))
        self.change_settings(
            cid,
            form,
            price_inputs=["حديد | Steel | 0.5 | 100 | 120 | Publisher | Bulletin 2027-01 | 2027-01"],
        )
        corrected = self.correct(item, claim_id, 10)
        self.assertEqual(self.summary(corrected)["price_adjustment"], D("500.00"))

    def test_advance_recovery_pct_change_keeps_old(self):
        cid, item, form = self.build(
            advance_value=["10000"],
            advance_recovery_method=["percent_of_gross"],
            advance_recovery_value=["10"],
        )
        claim_id = self.claim(cid, item, 10)
        self.assertEqual(self.summary(claim_id)["advance_recovery"], D("1000.00"))
        self.change_settings(cid, form, advance_recovery_value=["20"])
        corrected = self.correct(item, claim_id, 10)
        self.assertEqual(self.summary(corrected)["advance_recovery"], D("1000.00"))

    def test_delay_damages_rate_change_keeps_old(self):
        cid, item, form = self.build(ld_rate_kind=["amount_per_day"], ld_rate_value=["100"])
        claim_id = self.claim(cid, item, 10, delay="10")
        self.assertEqual(self.summary(claim_id)["ld_this"], D("1000.00"))
        self.change_settings(cid, form, ld_rate_value=["200"])
        corrected = self.correct(item, claim_id, 10, delay="10")
        self.assertEqual(self.summary(corrected)["ld_this"], D("1000.00"))

    def test_interest_rate_change_keeps_old_rate(self):
        cid, item, form = self.build()
        claim_id = self.claim(cid, item, 10, cert="2027-01-01", period=("2026-12-01", "2026-12-31"))
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/payments",
            {
                "reference": ["PAY12"],
                "date_paid": ["2027-02-28"],
                "amount": ["10000"],
                f"alloc_{claim_id}": ["10000"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.change_settings(cid, form, interest_rate_pct=["24"])
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{cid}")
        text = payload.decode()
        self.assertIn("98.63", text)
        self.assertNotIn("197.26", text)

    def test_sub_tax_retention_rate_change_keeps_old_terms(self):
        cid, _item, _form = self.build()
        sub_form = {
            "code": ["SUB-12"],
            "name_ar": ["مقاول باطن"],
            "name_en": ["SUB-12"],
            "scope_ar": ["نطاق"],
            "scope_en": ["scope"],
            "currency": ["EGP"],
            "due_rule": ["after_certification"],
            "due_days": ["7"],
            "retention_pct": ["5"],
            "retention_release": ["none"],
            "advance_amount": ["0.00"],
            "advance_recovery_pct": ["0"],
            "rounding_rule": ["line_half_up_2"],
            "interest_basis": ["Not agreed"],
            "delay_damages": ["None"],
            "tax_withholding": ["5%"],
            "stated_price": ["200000"],
            "completion_date": ["2027-12-31"],
            "defects_end_date": ["2028-12-31"],
            "negative_net_rule": ["carry_forward_excess"],
            "overpayment_rule": ["offset_next_claim"],
            "tax_pct": ["5"],
            "delay_damages_amount": ["0"],
        }
        status, _, payload, headers = self.post(f"/contracts/{cid}/subcontractors", sub_form)
        self.assertEqual(status, 303, payload.decode())
        sub_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/subcontractors/{sub_id}/items",
            {
                "code": ["S-01"],
                "description_ar": ["بند"],
                "description_en": ["S-01"],
                "unit": ["lot"],
                "contract_qty": ["200"],
                "rate": ["1000"],
                "main_item_code": ["A"],
            },
        )
        self.assertEqual(status, 303, payload.decode())

        def sub_claim(qty, claim_id=None):
            if claim_id is None:
                status, _, payload, headers = self.post(
                    f"/subcontractors/{sub_id}/claims",
                    {"period_from": ["2027-01-01"], "period_to": ["2027-01-31"]},
                )
                self.assertEqual(status, 303, payload.decode())
                claim_id = int(headers["Location"].rsplit("/", 1)[1])
            sub_item = self.store.list_sub_items(sub_id)[0]
            status, _, payload, _ = self.post(
                f"/subclaims/{claim_id}/quantities",
                {f"qty_{sub_item['id']}": [str(qty)], f"sheet_{sub_item['id']}": ["MS-1"]},
            )
            self.assertEqual(status, 303, payload.decode())
            self.assertEqual(self.post(f"/subclaims/{claim_id}/submit", {})[0], 303)
            status, _, payload, _ = self.post(
                f"/subclaims/{claim_id}/certify",
                {
                    "certified_date": ["2027-02-01"],
                    "main_received_date": [""],
                    "certifier": ["engineer"],
                    "confirm_over_allocation": ["1"],
                    "over_allocation_reason": ["case12"],
                },
            )
            self.assertEqual(status, 303, payload.decode())
            return claim_id

        claim_id = sub_claim(10)
        snap = from_jsonable(json.loads(self.store.get_sub_claim(claim_id)["snapshot_json"]))["summary"]
        self.assertEqual(snap["net_payable"], D("9000.00"))
        # Terms amended after certification (no edit screen exists yet;
        # the row is what _sub_compute reads live).
        self.store.conn.execute("UPDATE subcontracts SET retention_pct='10', tax_pct='10' WHERE id=?", (sub_id,))
        self.store.conn.execute("UPDATE sub_items SET rate='1300' WHERE subcontract_id=?", (sub_id,))
        self.store.conn.commit()
        status, _, payload, headers = self.post(f"/subclaims/{claim_id}/supersede", {"reason": ["re-measure"]})
        self.assertEqual(status, 303, payload.decode())
        corrected = int(headers["Location"].rsplit("/", 1)[1])
        sub_claim(9, corrected)
        snap = from_jsonable(json.loads(self.store.get_sub_claim(corrected)["snapshot_json"]))["summary"]
        self.assertEqual(snap["certified_gross"], D("9000.00"))
        self.assertEqual(snap["retention_withheld"], D("450.00"))
        self.assertEqual(snap["tax_withholding"], D("450.00"))
        self.assertEqual(snap["net_payable"], D("8100.00"))


if __name__ == "__main__":
    unittest.main()

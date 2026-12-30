"""A VO's line qty/rate can be corrected on screen with old->new audit and the
revised sum recomputed; a withdrawn VO stays visible as superseded with its
lines, value and reason instead of being deleted.

Hand calc: contract 300,000; BOQ A 100x1000, B 200x500, C 50x2000.
Approved VO-120: A +13 @1010 -> 113x1010-100,000 = 14,130.00 and new
D 37x123.45 = 4,567.65; value 18,697.65, revised 318,697.65.
Amended to A +10 @1020 -> 110x1020-100,000 = 12,200.00 and D 40x125 =
5,000.00; value 17,200.00, revised 317,200.00.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class VoAmendWithdrawnTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def get(self, path):
        status, _, payload, _ = self.app.handle("GET", path, {})
        self.assertEqual(status, 200)
        return payload.decode("utf-8")

    def create_contract_with_boq(self):
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        contract_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, *_ = self.post(f"/contracts/{contract_id}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303)
        return contract_id

    def record_vo(self, contract_id, number, title, approved, lines):
        form = {
            "number": [number],
            "title": [title],
            "approved": [approved],
            "lines": [lines],
            # The hand calc reprices the whole item quantity, so the
            # named decision is rate_change.
            "vo_resolution": ["rate_change"],
        }
        if approved == "yes":
            form["approval_date"] = ["2027-02-10"]
            form["approval_ref"] = ["REF-120"]
        status, _, payload, _ = self.post(f"/contracts/{contract_id}/variations", form)
        self.assertEqual(status, 303, payload.decode())
        return next(v for v in self.store.list_variations(contract_id) if v["number"] == number)

    def revised(self, contract_id):
        return self.store.revised_contract_value(self.store.get_contract(contract_id))

    def test_amend_lines_qty_rate_recomputes_revised_with_audit(self):
        contract_id = self.create_contract_with_boq()
        vo = self.record_vo(contract_id, "VO-120", "تعديل", "yes", "A,,,13,1010\nD,عزل,m2,37,123.45")
        self.assertEqual(D(vo["value"]), D("18697.65"))
        self.assertEqual(self.revised(contract_id), D("318697.65"))
        page = self.get(f"/contracts/{contract_id}")
        line_a, line_d = vo["lines"]
        # The amend form itself carries qty/rate inputs per line.
        self.assertIn(f"name='line_qty_{line_a['id']}'", page)
        self.assertIn(f"name='line_rate_{line_d['id']}'", page)

        # Blank qty is an error, never filled in; nothing changes.
        status, _, payload, _ = self.post(
            f"/variations/{vo['id']}/amend",
            {
                "title": ["تعديل"],
                "approval_date": ["2027-02-10"],
                "approval_ref": ["REF-120"],
                f"line_qty_{line_a['id']}": [""],
                f"line_rate_{line_a['id']}": ["1020"],
                f"line_qty_{line_d['id']}": ["40"],
                f"line_rate_{line_d['id']}": ["125"],
            },
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.revised(contract_id), D("318697.65"))

        status, _, payload, _ = self.post(
            f"/variations/{vo['id']}/amend",
            {
                "title": ["تعديل مصحح"],
                "approval_date": ["2027-02-11"],
                "approval_ref": ["REF-120-C"],
                f"line_qty_{line_a['id']}": ["10"],
                f"line_rate_{line_a['id']}": ["1020"],
                f"line_qty_{line_d['id']}": ["40"],
                f"line_rate_{line_d['id']}": ["125"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        amended = self.store.list_variations(contract_id)[0]
        self.assertEqual(D(amended["value"]), D("17200.00"))
        self.assertEqual(self.revised(contract_id), D("317200.00"))
        items = {i["code"]: i for i in self.store.list_items(contract_id)}
        self.assertEqual(D(items["A"]["boq_qty"]), D("110"))
        self.assertEqual(D(items["A"]["rate"]), D("1020"))
        self.assertEqual(D(items["D"]["boq_qty"]), D("40"))
        self.assertEqual(D(items["D"]["rate"]), D("125"))
        audit = " ".join(e["details"] for e in self.store.list_audit(contract_id) if e["action"] == "variation_amended")
        for old_new in ("13 -> 10", "1010 -> 1020", "37 -> 40", "123.45 -> 125", "18697.65 -> 17200"):
            self.assertIn(old_new, audit)
        self.assertIn("317,200.00", self.get(f"/contracts/{contract_id}"))

    def test_amend_unapproved_lines_then_approval_uses_new_figures(self):
        contract_id = self.create_contract_with_boq()
        vo = self.record_vo(contract_id, "VO-121", "لسه", "no", "F,بند جديد,m,10,100")
        line = vo["lines"][0]
        status, _, payload, _ = self.post(
            f"/variations/{vo['id']}/amend",
            {
                "title": ["لسه"],
                "approval_date": [""],
                "approval_ref": [""],
                f"line_qty_{line['id']}": ["20"],
                f"line_rate_{line['id']}": ["110"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.revised(contract_id), D("300000"))
        status, _, payload, _ = self.post(
            f"/variations/{vo['id']}/approve", {"approval_date": ["2027-03-01"], "approval_ref": ["REF-121"]}
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.revised(contract_id), D("302200.00"))

    def test_withdrawn_vo_stays_visible_superseded_with_reason(self):
        contract_id = self.create_contract_with_boq()
        vo = self.record_vo(contract_id, "VO-122", "شبح مسحوب", "yes", "E,بند هيتسحب,m,10,100\nB,,,-50,")
        # E 10x100=1,000; B 150x500-200x500=-25,000; value -24,000.
        self.assertEqual(D(vo["value"]), D("-24000"))
        self.assertEqual(self.revised(contract_id), D("276000"))

        # No reason, no withdrawal.
        status, _, payload, _ = self.post(f"/variations/{vo['id']}/withdraw", {"withdraw_reason": ["  "]})
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.revised(contract_id), D("276000"))

        status, _, payload, _ = self.post(
            f"/variations/{vo['id']}/withdraw", {"withdraw_reason": ["اتلغى بخطاب المالك 9"]}
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.revised(contract_id), D("300000"))
        items = {i["code"]: i for i in self.store.list_items(contract_id)}
        self.assertNotIn("E", items)
        self.assertEqual(D(items["B"]["boq_qty"]), D("200"))

        kept = self.store.list_variations(contract_id)
        self.assertEqual(len(kept), 1)
        self.assertTrue(kept[0]["withdrawn"])
        self.assertEqual(D(kept[0]["value"]), D("-24000"))
        self.assertEqual(len(kept[0]["lines"]), 2)
        page = self.get(f"/contracts/{contract_id}")
        for visible in (
            "VO-122",
            "شبح مسحوب",
            "بند هيتسحب",
            "-24,000.00",
            "اتلغى بخطاب المالك 9",
            "withdrawn",
            "superseded",
        ):
            self.assertIn(visible, page)
        # A withdrawn VO cannot be amended or approved back into money.
        line = kept[0]["lines"][0]
        status, *_ = self.post(
            f"/variations/{vo['id']}/amend",
            {
                "title": ["x"],
                "approval_date": ["2027-02-10"],
                "approval_ref": ["REF-120"],
                f"line_qty_{line['id']}": ["1"],
                f"line_rate_{line['id']}": ["1"],
            },
        )
        self.assertEqual(status, 400)
        status, *_ = self.post(
            f"/variations/{vo['id']}/approve", {"approval_date": ["2027-03-01"], "approval_ref": ["REF-X"]}
        )
        self.assertEqual(status, 400)
        self.assertEqual(self.revised(contract_id), D("300000"))


if __name__ == "__main__":
    unittest.main()

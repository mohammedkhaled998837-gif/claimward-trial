"""An approved VO needs the same sanity confirm as a claim.

qty_delta=1,000,000,000 on a 20x2,000 item of an 80,000 contract
applied silently (VO value 2,000,000,000,000), inflating the revised
contract value so the claim gross 10x guard never fired afterwards.
Same sanity class as claim gross / prolongation / sub-claim: a VO
whose value (or the revised contract sum it produces) exceeds 10x
the original contract amount needs explicit confirm_sanity on every
surface that puts it in the money — record approved, approve a
draft, amend an approved VO, import an approved VO file.  A draft
VO stays out of the money and needs no confirm until approval.

Also measurement-sheet sanity: count=1e400 and count=2.5 pieces
stored beside dimensions 2x3 quantity 6, and a sheet with every
evidence field empty stored as evidence.  Count must be a whole
number of pieces within a named cap; a sheet must say where or what
was measured (location or dimensions).
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

HUGE_LINE = "B,خرسانة Concrete,m3,1000000000,"


class Vo460Fix477Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})
        self.ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def vo_form(self, number, approved, lines, **extra):
        form = {
            "number": [number],
            "title": ["t"],
            "approved": [approved],
            "approval_date": ["2027-02-01"] if approved == "yes" else [""],
            "approval_ref": ["REF477"] if approved == "yes" else [""],
            "lines": [lines],
        }
        form.update({k: [v] for k, v in extra.items()})
        return form

    def item_b_qty(self):
        return next(i["boq_qty"] for i in self.store.list_items(self.cid) if i["code"] == "B")

    def test_approved_huge_vo_refused_named_confirm_saves(self):
        # Contract 300,000; B rate 500 x delta 1e9 = 5e11, over 10x.
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/variations", self.vo_form("VO477H", "yes", HUGE_LINE))
        self.assertEqual(status, 400, payload.decode())
        text = payload.decode()
        self.assertIn("confirm_sanity", text)
        self.assertIn("300,000", text)
        self.assertEqual(self.store.list_variations(self.cid), [])
        self.assertEqual(self.item_b_qty(), "200")
        # Explicit confirm records it exactly as written.
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/variations", self.vo_form("VO477H", "yes", HUGE_LINE, confirm_sanity="1")
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.item_b_qty(), "1000000200")
        vo = self.store.list_variations(self.cid)[0]
        self.assertEqual(Decimal(vo["value"]), Decimal("500000000000"))

    def test_draft_huge_vo_approval_needs_confirm(self):
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/variations", self.vo_form("VO477D", "no", HUGE_LINE))
        self.assertEqual(status, 303, payload.decode())
        vo = self.store.list_variations(self.cid)[0]
        self.assertEqual(self.item_b_qty(), "200")
        status, _, payload, _ = self.post(
            f"/variations/{vo['id']}/approve", {"approval_date": ["2027-02-02"], "approval_ref": ["R477"]}
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("confirm_sanity", payload.decode())
        self.assertEqual(self.item_b_qty(), "200")
        self.assertFalse(self.store.get_variation(vo["id"])["approved"])
        status, _, payload, _ = self.post(
            f"/variations/{vo['id']}/approve",
            {"approval_date": ["2027-02-02"], "approval_ref": ["R477"], "confirm_sanity": ["1"]},
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.item_b_qty(), "1000000200")

    def test_amend_approved_vo_to_huge_needs_confirm(self):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/variations", self.vo_form("VO477A", "yes", "B,خرسانة Concrete,m3,10,")
        )
        self.assertEqual(status, 303, payload.decode())
        vo = self.store.list_variations(self.cid)[0]
        line = vo["lines"][0]
        form = {
            "title": ["t"],
            "approval_date": ["2027-02-01"],
            "approval_ref": ["REF477"],
            f"line_qty_{line['id']}": ["1000000000"],
            f"line_rate_{line['id']}": [""],
        }
        status, _, payload, _ = self.post(f"/variations/{vo['id']}/amend", form)
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("confirm_sanity", payload.decode())
        self.assertEqual(self.item_b_qty(), "210")
        form["confirm_sanity"] = ["1"]
        status, _, payload, _ = self.post(f"/variations/{vo['id']}/amend", form)
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.item_b_qty(), "1000000200")

    def test_import_approved_huge_vo_refused_zero_imported(self):
        csv_bytes = (
            "vo_number,status,approval_date,approval_ref,code,"
            "description,unit,quantity,rate\n"
            "VO477I,approved,2027-02-01,REF477,B,خرسانة,m3,"
            "1000000000,500\n"
        ).encode()
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-variation",
            {"encoding": ["utf-8"]},
            files={"variation_file": ("vo477.csv", csv_bytes)},
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("confirm_sanity", payload.decode())
        self.assertIn("0 imported", payload.decode())
        self.assertEqual(self.store.list_variations(self.cid), [])
        self.assertEqual(self.item_b_qty(), "200")
        # Same file with explicit confirm imports (not marked imported
        # by the refused attempt).
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-variation",
            {"encoding": ["utf-8"], "confirm_sanity": ["1"]},
            files={"variation_file": ("vo477.csv", csv_bytes)},
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.item_b_qty(), "1000000200")

    def test_normal_vo_needs_no_confirm(self):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/variations", self.vo_form("VO477N", "yes", "B,خرسانة Concrete,m3,20,")
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.item_b_qty(), "220")

    def make_claim(self):
        form = {
            "period_from": ["2027-03-01"],
            "period_to": ["2027-03-31"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            "prepared_by": ["Sara Adel"],
            "consultant_name": ["Nile Consulting"],
            f"current_{self.ids['A']}": ["5"],
            f"current_{self.ids['B']}": ["0"],
            f"current_{self.ids['C']}": ["0"],
        }
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1].split("?")[0])

    def add_sheet(self, claim_id, **over):
        form = {
            "item_id": [str(self.ids["A"])],
            "quantity": ["6"],
            "location": ["محور 477"],
            "dimensions": ["2x3"],
            "count": ["1"],
            "measured_on": ["2027-03-10"],
            "measured_by": ["حاصر 477"],
            "notes": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/claims/{claim_id}/measurement-sheets", form)

    def test_sheet_count_must_be_whole_pieces_within_cap(self):
        claim_id = self.make_claim()
        for bad in ("1e400", "2.5", "1000000001"):
            status, _, payload, _ = self.add_sheet(claim_id, count=bad)
            self.assertEqual(status, 400, (bad, payload.decode()))
            self.assertIn("count", payload.decode())
        self.assertEqual(self.store.list_measurement_sheets(claim_id), [])
        status, _, payload, _ = self.add_sheet(claim_id, dimensions="2x3", count="3", quantity="18")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_measurement_sheets(claim_id)), 1)

    def test_sheet_with_no_evidence_fields_refused_named(self):
        claim_id = self.make_claim()
        status, _, payload, _ = self.add_sheet(
            claim_id, location="", dimensions="", count="", measured_on="", measured_by=""
        )
        self.assertEqual(status, 400, payload.decode())
        text = payload.decode()
        self.assertIn("location", text)
        self.assertIn("dimensions", text)
        self.assertEqual(self.store.list_measurement_sheets(claim_id), [])
        # Location alone is evidence of where it was measured.
        status, _, payload, _ = self.add_sheet(claim_id, dimensions="", count="", measured_on="", measured_by="")
        self.assertEqual(status, 303, payload.decode())


if __name__ == "__main__":
    unittest.main()

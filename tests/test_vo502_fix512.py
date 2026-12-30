"""An approved VO on an existing item must not silently reprice
the whole item.  A502 (50x2000) with qty_delta +1 at rate 1 applied
303, items.rate became 1, revised value 200000 -> 100051, and the
next claim priced current qty 10 at 10.00 instead of 20000 — with no
named repricing decision.  The VO file import already asks the
decision (additional quantity at the BOQ rate, or an approved rate
change for the whole item); the screen create/approve surfaces must
ask the same named decision before the rate enters the money.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class Vo502Fix512Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq512.csv", BOQ_CSV)}
        )
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def vo_form(self, number, approved, lines, **extra):
        form = {
            "number": [number],
            "title": ["t512"],
            "approved": [approved],
            "approval_date": ["2027-02-01"] if approved == "yes" else [""],
            "approval_ref": ["REF512"] if approved == "yes" else [""],
            "lines": [lines],
        }
        form.update({k: [v] for k, v in extra.items()})
        return form

    def item_a(self):
        return next(i for i in self.store.list_items(self.cid) if i["code"] == "A")

    def test_approved_rate_overwrite_refused_until_named_decision(self):
        # A is 100 x 1000.  +1 at rate 1 would reprice all 101.
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/variations", self.vo_form("VO512R", "yes", "A,حفر Excavation,m3,1,1")
        )
        self.assertEqual(status, 400, payload.decode())
        text = payload.decode()
        self.assertIn("vo_resolution", text)
        self.assertIn("1,000", text)
        self.assertEqual(self.store.list_variations(self.cid), [])
        self.assertEqual((self.item_a()["boq_qty"], self.item_a()["rate"]), ("100", "1000"))
        # Decision: additional quantity at the BOQ rate.
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/variations",
            self.vo_form("VO512R", "yes", "A,حفر Excavation,m3,1,1", vo_resolution="additional_qty_boq_rate"),
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual((self.item_a()["boq_qty"], self.item_a()["rate"]), ("101", "1000"))
        vo = self.store.list_variations(self.cid)[0]
        self.assertEqual(vo["value"], "1000")

    def test_rate_change_decision_applies_whole_item_rate(self):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/variations",
            self.vo_form("VO512C", "yes", "A,حفر Excavation,m3,1,900", vo_resolution="rate_change"),
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual((self.item_a()["boq_qty"], self.item_a()["rate"]), ("101", "900"))

    def test_draft_records_but_approval_needs_the_decision(self):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/variations", self.vo_form("VO512D", "no", "A,حفر Excavation,m3,1,1")
        )
        self.assertEqual(status, 303, payload.decode())
        vo = self.store.list_variations(self.cid)[0]
        self.assertEqual(self.item_a()["rate"], "1000")
        status, _, payload, _ = self.post(
            f"/variations/{vo['id']}/approve", {"approval_date": ["2027-02-02"], "approval_ref": ["REF512D"]}
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("vo_resolution", payload.decode())
        self.assertEqual((self.item_a()["boq_qty"], self.item_a()["rate"]), ("100", "1000"))
        self.assertFalse(self.store.get_variation(vo["id"])["approved"])
        status, _, payload, _ = self.post(
            f"/variations/{vo['id']}/approve",
            {
                "approval_date": ["2027-02-02"],
                "approval_ref": ["REF512D"],
                "vo_resolution": ["additional_qty_boq_rate"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual((self.item_a()["boq_qty"], self.item_a()["rate"]), ("101", "1000"))

    def test_same_rate_needs_no_decision(self):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/variations", self.vo_form("VO512S", "yes", "A,حفر Excavation,m3,5,1000")
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual((self.item_a()["boq_qty"], self.item_a()["rate"]), ("105", "1000"))


if __name__ == "__main__":
    unittest.main()

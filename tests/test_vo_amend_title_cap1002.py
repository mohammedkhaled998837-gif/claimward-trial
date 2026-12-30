"""README month step 4: a VO title over 50,000 characters is refused
naming the actual length.  Recording a VO enforces that; amending one
must not bypass it, or a paste accident lands in the money record
through the correction path instead.

Hand calc: contract 300,000 (A 100x1000, B 200x500, C 50x2000 from
the shared fixture).  Approved VO-1002 adds V1002 10x1000 = 10,000,
revised 310,000.  Amending only the title to 50,001 characters must
refuse naming 50001 and change nothing; a title of exactly 50,000
characters is the limit itself and stays possible.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class VoAmendTitleCapTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def contract_with_vo(self):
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
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/variations",
            {
                "number": ["VO-1002"],
                "title": ["عزل إضافي"],
                "approved": ["yes"],
                "approval_date": ["2027-01-15"],
                "approval_ref": ["REF-1002"],
                "lines": ["V1002, عزل, m2, 10, 1000"],
                "vo_resolution": ["rate_change"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        vo = next(v for v in self.store.list_variations(contract_id) if v["number"] == "VO-1002")
        return contract_id, vo

    def amend_title(self, vo, title):
        line = vo["lines"][0]
        return self.post(
            f"/variations/{vo['id']}/amend",
            {
                "title": [title],
                "approval_date": ["2027-01-15"],
                "approval_ref": ["REF-1002"],
                f"line_qty_{line['id']}": ["10"],
                f"line_rate_{line['id']}": ["1000"],
            },
        )

    def test_amend_title_over_cap_refused_named_nothing_changes(self):
        contract_id, vo = self.contract_with_vo()
        status, _, payload, _ = self.amend_title(vo, "x" * 50001)
        self.assertEqual(status, 400, payload.decode()[:400])
        self.assertIn("50001", payload.decode())
        after = next(v for v in self.store.list_variations(contract_id) if v["id"] == vo["id"])
        self.assertEqual(after["title"], "عزل إضافي")
        self.assertEqual(str(after["lines"][0]["qty_delta"]), "10")

    def test_amend_title_at_cap_accepted(self):
        contract_id, vo = self.contract_with_vo()
        status, _, payload, _ = self.amend_title(vo, "y" * 50000)
        self.assertEqual(status, 303, payload.decode()[:400])
        after = next(v for v in self.store.list_variations(contract_id) if v["id"] == vo["id"])
        self.assertEqual(len(after["title"]), 50000)

    def test_store_update_variation_title_over_cap_refused(self):
        contract_id, vo = self.contract_with_vo()
        with self.assertRaises(ValueError) as ctx:
            self.store.update_variation(vo["id"], "z" * 50001, "2027-01-15", "REF-1002")
        self.assertIn("50001", str(ctx.exception))
        after = next(v for v in self.store.list_variations(contract_id) if v["id"] == vo["id"])
        self.assertEqual(after["title"], "عزل إضافي")


if __name__ == "__main__":
    unittest.main()

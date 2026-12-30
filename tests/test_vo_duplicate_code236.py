"""Duplicate item code lines in one VO.

Hand calc: BOQ A 100x1000. Lines A -60 and A -60 each pass alone
(100-60=40) but together leave -20. The VO must be refused by name,
nothing recorded, A stays 100. A single combined line A -60 is fine.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class VoDuplicateCode236Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        form = dict(CONTRACT_FORM)
        form["csrf_token"] = [self.app.csrf_token]
        status, _, _, headers = self.app.handle("POST", "/contracts", form)
        self.assertEqual(status, 303)
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, *_ = self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def vo(self, number, lines):
        return self.post(
            f"/contracts/{self.cid}/variations",
            {
                "number": [number],
                "title": ["t"],
                "approved": ["yes"],
                "approval_date": ["2027-02-10"],
                "approval_ref": ["R236"],
                "lines": [lines],
            },
        )

    def qty_a(self):
        return Decimal(next(i for i in self.store.list_items(self.cid) if i["code"] == "A")["boq_qty"])

    def test_duplicate_code_refused_nothing_recorded(self):
        status, _, payload, _ = self.vo("VO-236", "A,,,-60,\nA,,,-60,")
        body = payload.decode()
        self.assertEqual(status, 400, body)
        self.assertIn("A", body)
        self.assertIn("2", body)
        self.assertEqual(self.store.list_variations(self.cid), [])
        self.assertEqual(self.qty_a(), Decimal("100"))

    def test_duplicate_new_code_refused(self):
        status, _, payload, _ = self.vo("VO-236N", "Z236,جديد,m,5,100\nZ236,جديد,m,7,200")
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.list_variations(self.cid), [])

    def test_single_combined_line_still_works(self):
        status, _, payload, _ = self.vo("VO-236C", "A,,,-60,")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.qty_a(), Decimal("40"))


if __name__ == "__main__":
    unittest.main()

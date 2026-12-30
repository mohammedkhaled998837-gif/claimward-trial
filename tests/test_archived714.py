"""Archived contract: sub-claim supersede and subcontract/item delete
must be refused by name with nothing saved, like every other mutation.
Unarchiving makes the same actions work again.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_archive380 import SUB_FORM
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class Archived714Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})
        self.assertEqual(status, 303, payload.decode())
        fields = {k: v[0] for k, v in SUB_FORM.items()}
        self.sub_id = self.store.create_subcontract(self.cid, fields)
        self.item_id = self.store.add_sub_item(
            self.sub_id,
            {
                "code": "S714",
                "description_ar": "بند",
                "description_en": "item",
                "unit": "m3",
                "contract_qty": Decimal("100"),
                "rate": Decimal("1000"),
                "main_item_code": "A",
            },
        )
        self.unused_id = self.store.add_sub_item(
            self.sub_id,
            {
                "code": "Z714",
                "description_ar": "غير مستخدم",
                "description_en": "unused",
                "unit": "m3",
                "contract_qty": Decimal("10"),
                "rate": Decimal("100"),
                "main_item_code": "A",
            },
        )
        self.claim_id = self.store.create_sub_claim(self.sub_id, "2027-01-01", "2027-01-31")
        self.store.set_sub_quantities(self.claim_id, {self.item_id: (Decimal("40"), "sheet714")})
        self.store.set_sub_claim_status(self.claim_id, "certified")
        empty = dict(fields, code="SUB714E", name_en="Empty 714")
        self.empty_sub_id = self.store.create_subcontract(self.cid, empty)
        self.archive()

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def archive(self, flag="1", reason="أرشفة 714"):
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/archive", {"archived": [flag], "reason": [reason]})
        self.assertEqual(status, 303, payload.decode())

    def assert_refused_archived(self, response):
        status, _, payload, _ = response
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("archived", text)
        self.assertIn("Nothing was saved", text)

    def test_archived_refuses_supersede_and_deletes(self):
        self.assert_refused_archived(self.post(f"/subclaims/{self.claim_id}/supersede", {"reason": ["تصحيح 714"]}))
        self.assertEqual(self.store.get_sub_claim(self.claim_id)["status"], "certified")
        self.assertEqual(len(self.store.list_sub_claims(self.sub_id)), 1)

        self.assert_refused_archived(self.post(f"/subcontractors/{self.sub_id}/items/{self.unused_id}/delete"))
        self.assertIn(self.unused_id, [i["id"] for i in self.store.list_sub_items(self.sub_id)])

        self.assert_refused_archived(self.post(f"/subcontractors/{self.empty_sub_id}/delete"))
        self.assertIsNotNone(self.store.get_subcontract(self.empty_sub_id))

    def test_unarchived_same_actions_work(self):
        self.archive("0", "رجوع 714")
        status, _, payload, headers = self.post(f"/subclaims/{self.claim_id}/supersede", {"reason": ["تصحيح 714"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.get_sub_claim(self.claim_id)["status"], "superseded")
        status, _, payload, _ = self.post(f"/subcontractors/{self.sub_id}/items/{self.unused_id}/delete")
        self.assertEqual(status, 303, payload.decode())
        self.assertNotIn(self.unused_id, [i["id"] for i in self.store.list_sub_items(self.sub_id)])
        status, _, payload, _ = self.post(f"/subcontractors/{self.empty_sub_id}/delete")
        self.assertEqual(status, 303, payload.decode())
        self.assertIsNone(self.store.get_subcontract(self.empty_sub_id))


if __name__ == "__main__":
    unittest.main()

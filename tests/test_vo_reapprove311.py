"""VO approval history + silent delete.

VO311 approved 2027-02-15 ref REF311. Approving again with a new
date/ref must be refused naming the recorded approval, nothing
overwritten; the correction path is amend (audited old -> new).
Deleting a ghost item or another contract's item must be refused by
name, never 303 saved=1 with nothing deleted.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class VoReapprove311Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, *_ = self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/variations",
            {
                "number": ["VO311"],
                "title": ["t"],
                "approved": ["yes"],
                "approval_date": ["2027-02-15"],
                "approval_ref": ["REF311"],
                "lines": ["A,,,10,"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.vo = self.store.list_variations(self.cid)[0]

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def test_reapprove_new_date_ref_refused_history_kept(self):
        status, _, payload, _ = self.post(
            f"/variations/{self.vo['id']}/approve", {"approval_date": ["2027-05-01"], "approval_ref": ["REF311-SECOND"]}
        )
        body = payload.decode()
        self.assertEqual(status, 400, body)
        self.assertIn("2027-02-15", body)
        self.assertIn("REF311", body)
        vo = self.store.get_variation(self.vo["id"])
        self.assertEqual(vo["approval_date"], "2027-02-15")
        self.assertEqual(vo["approval_ref"], "REF311")

    def test_reapprove_same_date_ref_refused_named(self):
        status, _, payload, _ = self.post(
            f"/variations/{self.vo['id']}/approve", {"approval_date": ["2027-02-15"], "approval_ref": ["REF311"]}
        )
        self.assertEqual(status, 400, payload.decode())
        vo = self.store.get_variation(self.vo["id"])
        self.assertEqual(vo["approval_ref"], "REF311")

    def test_unapproved_vo_still_approves(self):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/variations",
            {"number": ["VO311B"], "title": ["t"], "approved": ["no"], "lines": ["B,,,5,"]},
        )
        self.assertEqual(status, 303, payload.decode())
        vo = self.store.list_variations(self.cid)[1]
        status, _, payload, _ = self.post(
            f"/variations/{vo['id']}/approve", {"approval_date": ["2027-03-01"], "approval_ref": ["REF311B"]}
        )
        self.assertEqual(status, 303, payload.decode())
        vo = self.store.get_variation(vo["id"])
        self.assertEqual(vo["approved"], 1)
        self.assertEqual(vo["approval_ref"], "REF311B")

    def test_ghost_and_cross_contract_item_delete_refused(self):
        item = self.store.list_items(self.cid)[0]
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/items/99999/delete")
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("99999", payload.decode())
        # A second contract needs its own visible name.
        other_form = dict(CONTRACT_FORM)
        other_form["name"] = ["عقد تاني 311"]
        status, _, _, headers = self.post("/contracts", other_form)
        self.assertEqual(status, 303)
        other = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(f"/contracts/{other}/items/{item['id']}/delete")
        self.assertEqual(status, 400, payload.decode())
        self.assertIn(str(item["id"]), payload.decode())
        self.assertTrue(any(i["id"] == item["id"] for i in self.store.list_items(self.cid)))


if __name__ == "__main__":
    unittest.main()

"""Item 10: manual-only fields are required only when manual.

The retention-release and advance-recovery amount fields say
'manual only': on a contract whose release/recovery method is not
manual they carry no required attribute and a claim submits
without them; on a manual contract they stay required in the
browser and on the server, in the new-claim form and the draft
edit-quantities form alike.
"""

import re
import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class ManualOnlyFieldsTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def make_contract(self, name, release_mode, recovery_method):
        form = dict(CONTRACT_FORM)
        form["name"] = [name]
        form["retention_release_mode"] = [release_mode]
        form["advance_recovery_method"] = [recovery_method]
        if recovery_method == "manual":
            form["advance_recovery_value"] = [""]
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
        self.assertEqual(status, 303, payload.decode())
        return cid

    def field_tag(self, page, name):
        match = re.search(rf"<input name='{name}'[^>]*>", page)
        self.assertIsNotNone(match, name)
        return match.group(0)

    def claim_form(self, cid, manual_amounts):
        item_id = self.store.list_items(cid)[0]["id"]
        form = {
            "period_from": ["2027-02-01"],
            "period_to": ["2027-02-28"],
            "delay_days": ["0"],
            "is_final": ["no"],
            f"current_{item_id}": ["10"],
        }
        form.update(manual_amounts)
        return form

    def test_non_manual_contract_submits_without_manual_fields(self):
        cid = self.make_contract("عقد غير يدوي", "full_at_final", "percent_of_gross")
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{cid}/claims/new", {}, None)
        self.assertEqual(status, 200)
        page = payload.decode()
        for name in ("retention_release", "advance_recovery"):
            self.assertNotIn("required", self.field_tag(page, name), name)
        status, _, payload, headers = self.post(f"/contracts/{cid}/claims", self.claim_form(cid, {}))
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.app.handle("GET", f"/claims/{claim_id}", {}, None)
        self.assertEqual(status, 200)
        page = payload.decode()
        for name in ("retention_release", "advance_recovery"):
            self.assertNotIn("required", self.field_tag(page, name), name)
        quantities = self.claim_form(cid, {})
        quantities.pop("period_from")
        quantities.pop("period_to")
        status, _, payload, _ = self.post(f"/claims/{claim_id}/quantities", quantities)
        self.assertEqual(status, 303, payload.decode())

    def test_manual_contract_still_requires_manual_fields(self):
        cid = self.make_contract("عقد يدوي", "manual", "manual")
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{cid}/claims/new", {}, None)
        self.assertEqual(status, 200)
        page = payload.decode()
        for name in ("retention_release", "advance_recovery"):
            self.assertIn("required", self.field_tag(page, name), name)
        status, _, payload, _ = self.post(f"/contracts/{cid}/claims", self.claim_form(cid, {}))
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("retention release is required", payload.decode())
        self.assertIn("advance recovery is required", payload.decode())
        status, _, payload, headers = self.post(
            f"/contracts/{cid}/claims",
            self.claim_form(cid, {"retention_release": ["0"], "advance_recovery": ["0"]}),
        )
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.app.handle("GET", f"/claims/{claim_id}", {}, None)
        self.assertEqual(status, 200)
        page = payload.decode()
        for name in ("retention_release", "advance_recovery"):
            self.assertIn("required", self.field_tag(page, name), name)
        quantities = self.claim_form(cid, {"retention_release": [""], "advance_recovery": [""]})
        quantities.pop("period_from")
        quantities.pop("period_to")
        status, _, payload, _ = self.post(f"/claims/{claim_id}/quantities", quantities)
        self.assertEqual(status, 400, payload.decode())


if __name__ == "__main__":
    unittest.main()

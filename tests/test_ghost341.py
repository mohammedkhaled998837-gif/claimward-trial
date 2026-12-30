"""Ghost quantity fields and contract-name identity.

A claim form carrying ``current_99999=7`` for an item that is not on
the contract was silently ignored: the claim was created and the
quantity vanished unnamed.  Contract names had no identity guard at
all: the exact name, a space-padded copy and a zero-width variant all
created indistinguishable contracts.  Minor: ``delay_days=999999``
(~2,737 years) was stored without a word.

Every one must be refused by name with nothing saved; the real form
keeps working, and renaming a contract onto another contract's name
is refused the same way while keeping its own name saves fine.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

GHOST = 99999
ZWSP = "​"


class Ghost341Test(unittest.TestCase):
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

    def claim_form(self, **extra):
        form = {
            "period_from": ["2027-02-01"],
            "period_to": ["2027-02-28"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{self.ids['A']}": ["5"],
            f"current_{self.ids['B']}": ["0"],
            f"current_{self.ids['C']}": ["0"],
        }
        form.update(extra)
        return form

    def test_ghost_current_item_refused_named_nothing_saved(self):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/claims", self.claim_form(**{f"current_{GHOST}": ["7"]})
        )
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn(str(GHOST), text)
        self.assertIn("does not exist", text)
        self.assertIn("Nothing was saved", text)
        self.assertEqual(self.store.list_claims(self.cid), [])

    def test_ghost_cum_and_other_contract_item_refused(self):
        # An item id that exists, but on another contract, is a ghost here.
        other = dict(CONTRACT_FORM)
        other["name"] = ["عقد تاني 341"]
        status, _, _, headers = self.post("/contracts", other)
        self.assertEqual(status, 303)
        other_id = int(headers["Location"].rsplit("/", 1)[1])
        self.store.add_items(other_id, [{"code": "X341", "description": "x", "unit": "m", "qty": 10, "rate": 100}])
        foreign = self.store.list_items(other_id)[0]["id"]
        for field in (f"cum_{GHOST}", f"current_{foreign}"):
            status, _, payload, _ = self.post(f"/contracts/{self.cid}/claims", self.claim_form(**{field: ["3"]}))
            text = payload.decode()
            self.assertEqual(status, 400, (field, text))
            self.assertIn(field, text)
            self.assertEqual(self.store.list_claims(self.cid), [])

    def test_blank_ghost_field_and_real_claim_still_work(self):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/claims", self.claim_form(**{f"current_{GHOST}": [""]})
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_claims(self.cid)), 1)

    def test_ghost_item_in_quantities_edit_refused(self):
        status, _, _, headers = self.post(f"/contracts/{self.cid}/claims", self.claim_form())
        self.assertEqual(status, 303)
        claim_id = int(headers["Location"].rsplit("/", 1)[1].split("?")[0])
        form = self.claim_form(**{f"current_{GHOST}": ["7"]})
        status, _, payload, _ = self.post(f"/claims/{claim_id}/quantities", form)
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn(str(GHOST), text)
        quantities = self.store.claim_quantities(claim_id)
        self.assertEqual(str(quantities[self.ids["A"]]), "5")

    def test_duplicate_contract_name_variants_refused(self):
        name = CONTRACT_FORM["name"][0]
        variants = [name, f"  {name}  ", name.replace("النور", f"النور{ZWSP}"), name.upper()]
        for variant in variants:
            form = dict(CONTRACT_FORM)
            form["name"] = [variant]
            status, _, payload, _ = self.post("/contracts", form)
            text = payload.decode()
            self.assertEqual(status, 400, (variant, text))
            self.assertIn("already exists", text)
            self.assertIn("Nothing was saved", text)
            self.assertEqual(len(self.store.list_contracts()), 1)
        # A genuinely different name still creates.
        form = dict(CONTRACT_FORM)
        form["name"] = ["عقد مختلف 341"]
        status, _, payload, _ = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_contracts()), 2)

    def test_rename_onto_other_contract_refused_own_name_ok(self):
        form = dict(CONTRACT_FORM)
        form["name"] = ["عقد الجار 341"]
        status, _, _, headers = self.post("/contracts", form)
        self.assertEqual(status, 303)
        neighbour = int(headers["Location"].rsplit("/", 1)[1])
        # Keeping its own name while saving settings works.
        status, _, payload, _ = self.post(f"/contracts/{neighbour}/settings", form)
        self.assertEqual(status, 200, payload.decode())
        # Renaming onto the first contract's name is refused by name.
        clash = dict(form)
        clash["name"] = [CONTRACT_FORM["name"][0]]
        status, _, payload, _ = self.post(f"/contracts/{neighbour}/settings", clash)
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("already exists", text)
        self.assertEqual(self.store.get_contract(neighbour)["name"], "عقد الجار 341")

    def test_huge_delay_days_refused_named_boundary_ok(self):
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/claims", self.claim_form(delay_days=["999999"]))
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("999,999", text)
        self.assertIn("36500", text)
        self.assertEqual(self.store.list_claims(self.cid), [])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/claims", self.claim_form(delay_days=["36500"], delay_days_reason=["حد 341"])
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_claims(self.cid)), 1)


if __name__ == "__main__":
    unittest.main()

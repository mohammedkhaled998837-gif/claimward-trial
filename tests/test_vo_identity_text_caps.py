"""README month step 4: a variation order is recorded by its number
and approval reference, and its lines carry item code, description
and unit.  The title is already capped at 50,000 characters; the
number, approval reference, line code and unit are names (300) and
the line description is written text (50,000), so a paste accident
in any of them must be refused naming the field and actual length,
all at once, with nothing recorded -- recording or amending alike.

Hand calc: contract 300,000 (shared fixture A/B/C).  A VO at the
caps (number 300, approval ref 300, line code 300, unit 300,
description 50,000) adding 10 x 1000 = 10,000 records fine; one
character past any cap refuses and the VO list stays empty/unchanged.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class VoIdentityTextCapsTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def contract(self):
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
        return contract_id

    def line(self, **over):
        base = {
            "code": "V1118",
            "description": "عزل إضافي",
            "unit": "m2",
            "qty_delta": Decimal("10"),
            "rate": Decimal("1000"),
        }
        base.update(over)
        return base

    def test_create_over_caps_all_named_nothing_recorded(self):
        contract_id = self.contract()
        with self.assertRaises(ValueError) as ctx:
            self.store.create_variation(
                contract_id,
                "N" * 301,
                "عنوان",
                True,
                "2027-01-15",
                "R" * 302,
                [self.line(code="C" * 303, unit="u" * 304, description="d" * 50001)],
            )
        message = str(ctx.exception)
        for length in ("301", "302", "303", "304", "50001"):
            self.assertIn(length, message)
        self.assertEqual(self.store.list_variations(contract_id), [])

    def test_create_at_caps_records(self):
        contract_id = self.contract()
        vo_id = self.store.create_variation(
            contract_id,
            "N" * 300,
            "عنوان",
            True,
            "2027-01-15",
            "R" * 300,
            [self.line(code="C" * 300, unit="u" * 300, description="d" * 50000)],
        )
        self.assertIsNotNone(vo_id)
        vo = self.store.list_variations(contract_id)[0]
        self.assertEqual(len(vo["number"]), 300)
        self.assertEqual(len(vo["approval_ref"]), 300)
        self.assertEqual(len(vo["lines"][0]["code"]), 300)
        self.assertEqual(len(vo["lines"][0]["description"]), 50000)

    def test_amend_and_update_approval_ref_over_cap_refused(self):
        contract_id = self.contract()
        vo_id = self.store.create_variation(
            contract_id, "VO-1118", "عزل", True, "2027-01-15", "REF-1118", [self.line()]
        )
        with self.assertRaises(ValueError) as ctx:
            self.store.update_variation(vo_id, "عزل", "2027-01-15", "R" * 301)
        self.assertIn("301", str(ctx.exception))
        vo = self.store.list_variations(contract_id)[0]
        line = vo["lines"][0]
        with self.assertRaises(ValueError) as ctx:
            self.store.amend_variation(
                vo_id,
                "عزل",
                "2027-01-15",
                "R" * 302,
                {line["id"]: (Decimal("10"), Decimal("1000"))},
            )
        self.assertIn("302", str(ctx.exception))
        after = self.store.list_variations(contract_id)[0]
        self.assertEqual(after["approval_ref"], "REF-1118")
        self.assertEqual(str(after["lines"][0]["qty_delta"]), "10")
        draft_id = self.store.create_variation(
            contract_id, "VO-1118-D", "مسودة", False, "", "", [self.line(code="V1118D")]
        )
        with self.assertRaises(ValueError) as ctx:
            self.store.approve_variation(draft_id, "2027-01-15", "R" * 303)
        self.assertIn("303", str(ctx.exception))
        draft = next(v for v in self.store.list_variations(contract_id) if v["id"] == draft_id)
        self.assertFalse(draft["approved"])


if __name__ == "__main__":
    unittest.main()

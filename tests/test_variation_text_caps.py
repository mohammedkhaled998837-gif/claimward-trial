"""Variation-order text caps: the VO number, approval reference and
line code/description/unit carry the same limits as every other name
and written text; a paste accident is refused by name with its row
and nothing is imported, on the file and on the screen alike.
"""

from __future__ import annotations

import unittest
from decimal import Decimal

from claimward.importing import parse_variation
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

HEADER = "vo_number,status,approval_date,approval_ref,item_code,description,unit,quantity,rate\n"


def vo_file(number: str, ref: str, code: str, description: str, unit: str) -> bytes:
    row = f"{number},approved,2027-02-01,{ref},{code},{description},{unit},10,100\n"
    return (HEADER + row).encode()


class VariationTextCapsTest(unittest.TestCase):
    def test_over_limit_fields_named_at_once(self) -> None:
        vo, errors, _info = parse_variation("vo.csv", vo_file("V" * 301, "R" * 301, "C" * 301, "و" * 50001, "u" * 301))
        messages = [e["message"] for e in errors if e["row"] == 2]
        for label, length in (
            ("vo_number", "301"),
            ("approval_ref", "301"),
            ("item_code", "301"),
            ("description", "50001"),
            ("unit", "301"),
        ):
            self.assertTrue(any(label in m and length in m for m in messages), (label, messages))
        self.assertEqual(vo["lines"] if vo else [], [])

    def test_at_limit_imports(self) -> None:
        vo, errors, _info = parse_variation("vo.csv", vo_file("V" * 300, "R" * 300, "C" * 300, "و" * 50000, "u" * 300))
        self.assertEqual(errors, [])
        self.assertIsNotNone(vo)
        assert vo is not None
        self.assertEqual(len(vo["lines"]), 1)
        self.assertEqual(len(vo["lines"][0]["description"]), 50000)


class ApprovalRefCapPathsTest(unittest.TestCase):
    """Approving, updating or amending a VO writes the approval
    reference too; none of those paths may bypass the 300 cap."""

    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)
        form = dict(CONTRACT_FORM)
        form["csrf_token"] = [self.app.csrf_token]
        status, _, _, headers = self.app.handle("POST", "/contracts", form, None)
        self.assertEqual(status, 303)
        self.contract_id = int(headers["Location"].rsplit("/", 1)[1])
        vo_id = self.store.create_variation(
            self.contract_id,
            "VO-CAP",
            "title",
            False,
            "",
            "",
            [{"code": "V1", "description": "d", "unit": "m2", "qty_delta": Decimal(10), "rate": Decimal(100)}],
        )
        assert vo_id is not None
        self.vo_id = vo_id

    def tearDown(self) -> None:
        self.store.close()

    def test_approve_update_amend_over_limit_ref_refused(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            self.store.approve_variation(self.vo_id, "2027-02-01", "R" * 301)
        self.assertIn("301", str(ctx.exception))
        vo = self.store.get_variation(self.vo_id)
        assert vo is not None
        self.assertFalse(vo["approved"])
        self.assertEqual(vo["approval_ref"], "")

        with self.assertRaises(ValueError) as ctx:
            self.store.update_variation(self.vo_id, "title", "2027-02-01", "R" * 302)
        self.assertIn("302", str(ctx.exception))

        line = self.store.list_variations(self.contract_id)[0]["lines"][0]
        with self.assertRaises(ValueError) as ctx:
            self.store.amend_variation(
                self.vo_id, "title", "2027-02-01", "R" * 303, {line["id"]: (Decimal(10), Decimal(100))}
            )
        self.assertIn("303", str(ctx.exception))
        vo = self.store.get_variation(self.vo_id)
        assert vo is not None
        self.assertEqual(vo["approval_ref"], "")

    def test_approve_at_limit_ref_accepted(self) -> None:
        self.store.approve_variation(self.vo_id, "2027-02-01", "R" * 300)
        vo = self.store.get_variation(self.vo_id)
        assert vo is not None
        self.assertTrue(vo["approved"])
        self.assertEqual(len(vo["approval_ref"]), 300)


if __name__ == "__main__":
    unittest.main()

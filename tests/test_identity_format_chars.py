"""Identity must ignore every invisible format character
and every space spelling, not only U+200B/U+200C/U+200D/U+FEFF.

README: a VO number / item code / defect notice differing only in
case, spaces or zero-width characters is the same document.  A word
joiner (U+2060), soft hyphen (U+00AD) or right-to-left mark (U+200F)
is invisible on screen exactly like a zero-width space, and a
non-breaking space or a double space is a space spelling; recording
the same defect notice again under any of them must be refused by
name instead of creating a second notice that blocks the second
retention half twice, and a BOQ file whose two item codes differ
only that way must name the duplicate row instead of splitting one
item into two.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class IdentityFormatCharsTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        form = dict(CONTRACT_FORM)
        form["csrf_token"] = [self.app.csrf_token]
        status, _, _, headers = self.app.handle("POST", "/contracts", form, None)
        self.assertEqual(status, 303)
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self):
        self.store.close()

    def post(self, path, form, files=None):
        form = dict(form)
        form["csrf_token"] = [self.app.csrf_token]
        return self.app.handle("POST", path, form, files)

    def record_defect(self, number):
        return self.post(
            f"/contracts/{self.cid}/defects",
            {
                "number": [number],
                "description": ["crack in wall"],
                "notice_date": ["2027-06-01"],
                "repair_deadline": ["2027-07-01"],
            },
        )

    def test_defect_notice_invisible_variant_is_same_notice(self):
        variants = (
            ("DN-1", "DN\u2060-1"),  # word joiner
            ("DN-2", "DN\u00ad-2"),  # soft hyphen
            ("DN-3", "DN\u200f-3"),  # right-to-left mark
            ("DN 4", "DN\u00a04"),  # non-breaking space for a space
            ("DN 5", "DN  5"),  # double space for a single space
        )
        for first, second in variants:
            with self.subTest(first=first, second=second.encode("unicode_escape")):
                self.assertEqual(self.record_defect(first)[0], 303)
                before = len(self.store.list_defect_notices(self.cid))
                status, _, payload, _ = self.record_defect(second)
                self.assertEqual(status, 400, payload.decode("utf-8"))
                self.assertEqual(len(self.store.list_defect_notices(self.cid)), before)

    def test_boq_codes_differing_only_invisibly_name_duplicate_row(self):
        data = ("code,description,unit,qty,rate\nA1,Excavation,m3,10,100\nA\u20601,Excavation again,m3,5,100\n").encode(
            "utf-8"
        )
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", data)},
        )
        text = payload.decode("utf-8")
        self.assertEqual(status, 200)
        self.assertIn("3", text)
        self.assertTrue(
            "same" in text.lower() and ("differing" in text or "duplicate" in text.lower()),
            text,
        )
        self.assertEqual(self.store.list_items(self.cid), [])


if __name__ == "__main__":
    unittest.main()

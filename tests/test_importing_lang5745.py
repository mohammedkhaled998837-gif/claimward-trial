"""Importing messages are English; Arabic data still reads.

The Arabic below stays on purpose: it proves a Windows-1256 file
with Arabic headers and Arabic values (data from the user's file)
still imports, while every program message is English only.
"""

import re
import unittest
from decimal import Decimal

from claimward import importing

ARABIC = re.compile(r"[\u0600-\u06ff]")


class ImportingLanguage5745Test(unittest.TestCase):
    def test_cp1256_arabic_headers_and_values_import(self):
        # Arabic headers/values are user data, kept to prove reading.
        text = "رقم البند,البيان,الوحدة,الكمية,الفئة\n201,عزل مائي,م2,250,180\n"
        rows, errors, _info = importing.parse_boq("boq.csv", text.encode("cp1256"), encoding="windows-1256")
        self.assertEqual(errors, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["qty"], Decimal("250"))
        self.assertEqual(rows[0]["rate"], Decimal("180"))

    def test_refusal_messages_are_english_only(self):
        rows, errors, _info = importing.parse_boq("boq.csv", b"code,description,unit,qty,rate\n101,x,m3,,10\n")
        self.assertEqual(rows, [])
        self.assertTrue(errors)
        for error in errors:
            self.assertIsNone(ARABIC.search(error["message"]), error)
        self.assertTrue(any("missing" in error["message"] for error in errors), errors)


if __name__ == "__main__":
    unittest.main()

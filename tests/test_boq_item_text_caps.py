"""BOQ item text caps: a paste accident in the code, description or
unit column is refused by name with its row, like every other name
and written text in the program; nothing is imported from the row.
"""

from __future__ import annotations

import unittest

from claimward.importing import parse_boq

HEADER = "item_code,description_ar,unit,boq_quantity,rate\n"


def boq(code: str, description: str, unit: str) -> bytes:
    return (HEADER + f"{code},{description},{unit},10,100\n").encode()


class BoqItemTextCapsTest(unittest.TestCase):
    def test_over_limit_code_description_unit_named_at_once(self) -> None:
        rows, errors, _info = parse_boq("boq.csv", boq("C" * 301, "و" * 50001, "u" * 301))
        self.assertEqual(rows, [])
        messages = [e["message"] for e in errors if e["row"] == 2]
        self.assertTrue(any("item_code" in m and "301" in m for m in messages), messages)
        self.assertTrue(any("description" in m and "50001" in m for m in messages), messages)
        self.assertTrue(any("unit" in m and "301" in m for m in messages), messages)

    def test_at_limit_imports(self) -> None:
        rows, errors, _info = parse_boq("boq.csv", boq("C" * 300, "و" * 50000, "u" * 300))
        self.assertEqual(errors, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(rows[0]["description"]), 50000)


if __name__ == "__main__":
    unittest.main()

"""A numeric zero past the header is a value, not padding.

Excel writes a real 0 in an untitled column as the number 0, not
the text "0".  Like any other value sitting in a column with no
header it must be refused by line, with nothing imported, never
dropped silently because 0 is falsy.
"""

import io
import unittest

from claimward.importing_table import value_beyond_header
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

HEADER = [
    "reference",
    "name",
    "boq_code",
    "unit",
    "delivered_qty",
    "installed_qty",
    "unit_value",
    "contract_pct",
    "recorded_on",
]


class ZeroBeyondHeaderTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self) -> None:
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def contract_with_boq(self) -> int:
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303, payload.decode())
        return cid

    def test_zero_beyond_header_is_a_value(self) -> None:
        self.assertEqual(value_beyond_header(["a", 0], 1), "0")
        self.assertEqual(value_beyond_header(["a", 0.0], 1), "0.0")
        self.assertIsNone(value_beyond_header(["a", None], 1))
        self.assertIsNone(value_beyond_header(["a", ""], 1))
        self.assertIsNone(value_beyond_header(["a", "  "], 1))

    def test_xlsx_zero_under_untitled_column_refused_by_line(self) -> None:
        import openpyxl

        cid = self.contract_with_boq()
        workbook = openpyxl.Workbook()
        sheet = workbook.active
        sheet.append([*HEADER, None])
        sheet.append(["MAT-3744", "Bricks", "C", "m2", 40, 0, 1000, 75, "2027-01-04", 0])
        buffer = io.BytesIO()
        workbook.save(buffer)
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/materials/import",
            {"encoding": ["utf-8"]},
            files={"materials_file": ("mat.xlsx", buffer.getvalue())},
        )
        body = payload.decode()
        self.assertEqual(status, 400, body)
        self.assertIn("line 2: value &#x27;0&#x27;", body)
        self.assertIn("no header", body)
        self.assertIn("0 imported", body)
        self.assertEqual(self.store.list_materials(cid), [])


if __name__ == "__main__":
    unittest.main()

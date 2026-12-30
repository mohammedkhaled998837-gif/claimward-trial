"""BOQ header columns are never silently dropped.

Two columns claiming the same field (``code`` twice, or ``qty`` beside
``quantity``) make it ambiguous which value counts, so the file is
refused naming both columns.  A column the importer does not know
(``discount537``) may hold figures the engineer needs, so it is a
named decision to confirm in the preview — never dropped without a
word while its values vanish.
"""

import unittest
from decimal import Decimal

from claimward import importing
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

D = Decimal


def parse(text):
    return importing.parse_boq("boq537.csv", text.encode())


def hard(errors):
    return [e for e in errors if e.get("kind") != "decision"]


class HeaderColumnsTest(unittest.TestCase):
    def test_duplicate_code_column_refused_naming_both(self):
        rows, errors, _info = parse("code,code,description,unit,qty,rate\nFIRST537,SECOND537,Concrete,m3,40,1500\n")
        self.assertEqual(rows, [])
        self.assertEqual(len(hard(errors)), 1, errors)
        message = hard(errors)[0]["message"]
        self.assertIn("duplicate", message)
        self.assertIn("'code'", message)
        self.assertIn("columns 1 and 2", message)
        self.assertIn("0 imported", message)

    def test_alias_columns_for_one_field_refused(self):
        rows, errors, _info = parse("code,description,unit,qty,quantity,rate\nA537,Concrete,m3,40,999,1500\n")
        self.assertEqual(rows, [])
        self.assertEqual(len(hard(errors)), 1, errors)
        message = hard(errors)[0]["message"]
        self.assertIn("'qty'", message)
        self.assertIn("'quantity'", message)
        self.assertIn("qty", message)

    def test_unknown_column_is_named_decision_not_silent_drop(self):
        rows, errors, info = parse(
            "code,description,unit,qty,rate,discount537\nA537,Concrete,m3,40,1500,99999\nB537,Steel,t,20,2000,88888\n"
        )
        self.assertEqual([r["code"] for r in rows], ["A537", "B537"])
        self.assertEqual(hard(errors), [], errors)
        self.assertEqual(len(errors), 1, errors)
        self.assertEqual(errors[0]["kind"], "decision")
        self.assertEqual(errors[0]["decision"], "unknown_column")
        self.assertIn("discount537", errors[0]["message"])
        self.assertIn("column 6", errors[0]["message"])
        self.assertEqual(info["unknown_columns"], ["discount537"])

    def test_unnamed_middle_column_is_named_decision(self):
        rows, errors, info = parse("code,,description,unit,qty,rate\nA537,hidden537,Concrete,m3,40,1500\n")
        self.assertEqual([r["code"] for r in rows], ["A537"])
        self.assertEqual(hard(errors), [], errors)
        self.assertEqual(len(errors), 1, errors)
        self.assertEqual(errors[0]["decision"], "unknown_column")
        self.assertIn("column 2", errors[0]["message"])
        self.assertIn("no header", errors[0]["message"])
        self.assertEqual(info["unknown_columns"], ["(column 2, no header)"])

    def test_all_header_problems_reported_at_once(self):
        rows, errors, _info = parse(
            "code,code,description,unit,qty,quantity,rate,discount537\nA537,B537,Concrete,m3,40,999,1500,99999\n"
        )
        self.assertEqual(rows, [])
        self.assertEqual(len(hard(errors)), 2, errors)
        decisions = [e for e in errors if e.get("kind") == "decision"]
        self.assertEqual(len(decisions), 1, errors)
        self.assertIn("discount537", decisions[0]["message"])

    def test_unknown_column_under_title_rows_names_header_line(self):
        rows, errors, info = parse(
            "Tender 537 title,,,,,,\ncode,description,unit,qty,rate,خصم537\nA537,Concrete,m3,40,1500,99999\n"
        )
        self.assertEqual([r["code"] for r in rows], ["A537"])
        unknown = [e for e in errors if e.get("decision") == "unknown_column"]
        self.assertEqual(len(unknown), 1, errors)
        self.assertEqual(unknown[0]["row"], 2)
        self.assertIn("خصم537", unknown[0]["message"])
        self.assertEqual(info["unknown_columns"], ["خصم537"])

    def test_clean_and_split_description_columns_stay_clean(self):
        rows, errors, info = parse(
            "item_code,description_ar,description_en,unit,boq_quantity,rate\nA537,خرسانة,Concrete,m3,40,1500\n"
        )
        self.assertEqual(errors, [])
        self.assertEqual(info["unknown_columns"], [])
        self.assertEqual(rows[0]["qty"], D("40"))
        self.assertEqual(rows[0]["description"], "خرسانة — Concrete")


class HeaderPreviewScreenTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def preview(self, text):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq537.csv", text.encode())},
        )
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_unknown_column_preview_names_it_and_needs_ack(self):
        text = self.preview("code,description,unit,qty,rate,discount537\nA537,Concrete,m3,40,1500,99999\n")
        self.assertIn("discount537", text)
        self.assertIn("name='acknowledge'", text)
        preview_id = text.split("name='preview_id' value='")[1].split("'")[0]
        # Confirming without the acknowledgement imports nothing.
        self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(self.store.list_items(self.cid), [])
        status, _, _, _ = self.post(
            f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview_id], "acknowledge": ["1"]}
        )
        self.assertEqual(status, 303)
        self.assertEqual([i["code"] for i in self.store.list_items(self.cid)], ["A537"])

    def test_duplicate_column_preview_offers_no_confirm(self):
        text = self.preview("code,code,description,unit,qty,rate\nFIRST537,SECOND537,Concrete,m3,40,1500\n")
        self.assertIn("duplicate header", text)
        self.assertIn("0 imported", text)
        self.assertNotIn("import-boq/confirm", text)
        self.assertEqual(self.store.list_items(self.cid), [])


if __name__ == "__main__":
    unittest.main()

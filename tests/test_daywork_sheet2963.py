"""Daywork sheet valuation: category subtotals plus user percentage.

Hand figures: labour 16 x 250 = 4,000; plant 8 x 600 = 4,800;
material 10 x 300 = 3,000; subtotal 11,800.  Percentage 12.5
entered by the user: uplift 1,475, sheet total 13,275.  Signed
within two days, so payable 13,275.  A second sheet at an explicit
0 percent: labour 8 x 250 = 2,000, total 2,000, unsigned so not
payable.  Blank percentage, unknown category and negative
percentage are refused by name and store nothing.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class DayworkSheet2963Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/dayworks",
            {
                "reference": ["DW-2963"],
                "instruction_date": ["2027-01-05"],
                "description": ["additional dewatering"],
                "currency": ["EGP"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.instruction_id = self.store.list_daywork_instructions(self.cid)[0]["id"]

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def sheet(self, **over):
        form = {
            "reference": ["DS-1"],
            "work_date": ["2027-01-10"],
            "percentage": ["12.5"],
            "lines": [
                "labour | gang | hour | 16 | 250\nplant | pump | hour | 8 | 600\nmaterial | gravel | m3 | 10 | 300"
            ],
        }
        form.update(over)
        return self.post(f"/daywork-instructions/{self.instruction_id}/forms", form)

    def test_valuation_subtotals_uplift_and_export(self):
        status, _, payload, _ = self.sheet()
        self.assertEqual(status, 303, payload.decode())
        form = self.store.list_daywork_forms(self.cid)[0]
        self.assertEqual(Decimal(form["amount"]), Decimal("13275"))
        self.assertEqual(Decimal(form["percentage"]), Decimal("12.5"))
        self.assertEqual(
            [line["category"] for line in form["lines"]],
            ["labour", "plant", "material"],
        )
        status, _, payload, _ = self.post(
            f"/daywork-forms/{form['id']}/sign",
            {"signed_date": ["2027-01-12"], "signer": ["PM office"]},
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.sheet(
            reference=["DS-2"],
            percentage=["0"],
            lines=["labour | gang | hour | 8 | 250"],
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.daywork_totals(self.cid)["EGP"]
        self.assertEqual(totals["payable"], Decimal("13275"))
        self.assertEqual(totals["not_payable"], Decimal("2000"))
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/dayworks", {}, None)
        self.assertEqual(status, 200)
        page = payload.decode()
        for figure in ("4,000.00", "4,800.00", "3,000.00", "11,800.00", "1,475.00", "13,275.00", "12.5"):
            self.assertIn(figure, page)
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/dayworks.csv", {}, None)
        self.assertEqual(status, 200, payload.decode())
        export = payload.decode()
        for figure in (
            "DW-2963,DS-1,2027-01-10,EGP,labour,gang,hour,16,250,4000",
            "11800",
            "12.5",
            "1475",
            "13275",
            "DS-2",
        ):
            self.assertIn(figure, export)

    def test_refusals_store_nothing(self):
        for over, named in (
            ({"percentage": [""]}, "percentage"),
            ({"percentage": ["-5"]}, "percentage"),
            ({"lines": ["crew | gang | hour | 16 | 250"]}, "category"),
            ({"lines": ["labour | gang | hour |  | 250"]}, "line 1"),
        ):
            status, _, payload, _ = self.sheet(**over)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(named, payload.decode())
        self.assertEqual(self.store.list_daywork_forms(self.cid), [])


if __name__ == "__main__":
    unittest.main()

"""Items 3-4 (2026-12-30): the measurement-book note beside a draft
compares the book quantity with the cumulative quantity in the claim
(previous certified + entered current, or the entered cumulative), not
with previous certified alone, and the note remains on the claim page
after submission; only quantities print with three decimals, while
days / percents / months print with no extra zeros (15 days, 5%,
2.5%), and the over-BOQ value is money at two decimals.

Hand checks: book line 8.892 x 2 x 1 x 4 = 71.136.  Claim 1 certifies
A 60.  Claim 2 enters current 10, so the claim cumulative is
60 + 10 = 70.000, which differs from the book 71.136 -- the note must
name 70.000, not the previous certified 60.000 alone.  Claim 3 enters
cumulative 71.136 directly, equal to the book, so no differs note even
though previous certified (70) is not the book figure.  Over-BOQ value:
10 x 123.4567 = 1,234.567, money at two decimals is 1,234.57.
"""

import unittest
from decimal import Decimal

from claimward.money import fmt_qty
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class Items34Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})
        self.assertEqual(status, 303, payload.decode())
        self.ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        if path.endswith("/submit"):
            form.setdefault("submitted_date", ["2027-02-01"])
        if path.endswith("/certify"):
            form.setdefault("certificate_date", ["2027-02-05"])
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    def add_book_line(self):
        # 8.892 x 2 x 1 x 4 = 71.136
        form = {
            "reference": ["MB-71"],
            "item_code": ["A"],
            "kind": ["add"],
            "location": ["axis"],
            "sketch_ref": ["SK"],
            "measured_on": ["2027-01-05"],
            "measured_by": ["eng"],
            "length": ["8.892"],
            "width": ["2"],
            "depth": ["1"],
            "count": ["4"],
        }
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/measure-book", form)
        self.assertEqual(status, 303, payload.decode())

    def create_claim(self, period, delay="0", current=None, cum=None):
        form = {
            "period_from": [period[0]],
            "period_to": [period[1]],
            "delay_days": [delay],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
        }
        for code, qty in (current or {}).items():
            form[f"current_{self.ids[code]}"] = [str(qty)]
        for code, qty in (cum or {}).items():
            form[f"cum_{self.ids[code]}"] = [str(qty)]
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1])

    def submit_and_certify(self, claim_id):
        status, _, payload, _ = self.post(f"/claims/{claim_id}/submit")
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify")
        self.assertEqual(status, 303, payload.decode())

    # 3 -----------------------------------------------------------------
    def test_book_note_compares_claim_cumulative_and_remains_after_submit(self):
        self.add_book_line()
        # Delay 15 from claim 1 on: claim 2 keeps the same cumulative
        # 15 days, so no new damages make its net negative.
        claim1 = self.create_claim(
            ("2027-01-01", "2027-01-31"),
            delay="15",
            current={"A": "60", "B": "0", "C": "0"},
        )
        self.submit_and_certify(claim1)

        # Draft claim 2: previous certified 60 + entered current 10
        # = claim cumulative 70.000, differing from book 71.136.
        claim2 = self.create_claim(
            ("2027-02-01", "2027-02-28"),
            delay="15",
            current={"A": "10", "B": "0", "C": "0"},
        )
        status, _, payload, _ = self.get(f"/claims/{claim2}")
        text = payload.decode()
        self.assertEqual(status, 200, text)
        self.assertIn("71.136", text)
        self.assertIn("differs from the claim cumulative", text)
        self.assertIn("70.000", text)
        self.assertNotIn("differs from previous certified", text)
        self.assertNotIn("differs from the previous certified", text)

        # Item 4 on the same page: 15 delay days and 5% retention,
        # 12 defects months and 28 payment days, no padded zeros;
        # quantities keep three decimals.
        self.assertIn("15 days", text)
        self.assertNotIn("15.000", text)
        self.assertIn("(5%)", text)
        self.assertNotIn("5.000%", text)
        self.assertNotIn("12.000", text)
        self.assertNotIn("28.000", text)
        self.assertIn("70.000", text)

        # After submission the book note remains on the claim page.
        status, _, payload, _ = self.post(f"/claims/{claim2}/submit")
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.get(f"/claims/{claim2}")
        text = payload.decode()
        self.assertEqual(status, 200, text)
        self.assertIn("71.136", text)
        self.assertIn("differs from the claim cumulative", text)
        self.assertIn("70.000", text)
        status, _, payload, _ = self.post(f"/claims/{claim2}/certify")
        self.assertEqual(status, 303, payload.decode())

        # Entered cumulative equal to the book: no differs note, even
        # though previous certified (70) alone is not 71.136.
        claim3 = self.create_claim(
            ("2027-03-01", "2027-03-31"),
            delay="15",
            cum={"A": "71.136", "B": "0", "C": "0"},
        )
        status, _, payload, _ = self.get(f"/claims/{claim3}")
        text = payload.decode()
        self.assertEqual(status, 200, text)
        self.assertIn("71.136", text)
        self.assertNotIn("differs from the claim cumulative", text)
        self.assertNotIn("differs from previous certified", text)

    # 4 -----------------------------------------------------------------
    def test_days_percent_months_no_extra_zeros_quantities_three_decimals(self):
        from claimward.money import fmt_plain

        self.assertEqual(fmt_plain(Decimal("15")), "15")
        self.assertEqual(fmt_plain(Decimal("15.000")), "15")
        self.assertEqual(fmt_plain(Decimal("5")), "5")
        self.assertEqual(fmt_plain(Decimal("5.000")), "5")
        self.assertEqual(fmt_plain(Decimal("2.5")), "2.5")
        self.assertEqual(fmt_plain(Decimal("2.500")), "2.5")
        self.assertEqual(fmt_plain(Decimal("12")), "12")
        self.assertEqual(fmt_plain(Decimal("0.000")), "0")
        self.assertEqual(fmt_plain(Decimal("0.500")), "0.5")
        self.assertEqual(fmt_plain(None), "—")
        # Quantities alone keep the three-decimal shape.
        self.assertEqual(fmt_qty(Decimal("15")), "15.000")
        self.assertEqual(fmt_qty(Decimal("71.136")), "71.136")

    def test_over_boq_value_is_money_two_decimals(self):
        # 10 over x rate 123.4567 = 1,234.567 -> money 1,234.57.
        line = {
            "code": "A",
            "description": "Excavation",
            "unit": "m3",
            "boq_qty": Decimal("100"),
            "rate": Decimal("123.4567"),
            "prev_cum_qty": Decimal("0"),
            "prev_amount": Decimal("0"),
            "current_qty": Decimal("110"),
            "current_amount": Decimal("13580.237"),
            "cum_qty": Decimal("110"),
            "cum_amount": Decimal("13580.237"),
            "over_boq_qty": Decimal("10"),
            "over_boq_pct": Decimal("10"),
            "rate_parts": [],
        }
        result = {
            "lines": [line],
            "summary": {
                "gross_prev": Decimal("0"),
                "gross_current": Decimal("13580.24"),
                "gross_cum": Decimal("13580.24"),
                "materials_on_site_cum": Decimal("0"),
                "materials_prev": Decimal("0"),
                "price_adjustment": Decimal("0"),
            },
        }
        text = self.app._lines_table(result)
        self.assertIn("10.000", text)  # over quantity, three decimals
        self.assertIn("1,234.57", text)  # over value, money two decimals
        self.assertNotIn("1,234.567", text)


if __name__ == "__main__":
    unittest.main()

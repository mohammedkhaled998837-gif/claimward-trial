"""Variation instruction aging: unapproved value at risk at an as-of.

Hand figures (BOQ A 100x1000; as-of 2027-01-31): VO-1 unapproved
instructed 2027-01-01 A+10 value 10,000 age 30; VO-2 unapproved
2026-12-02 new D 5x2000 value 10,000 age 60; VO-3 approved
instructed 2026-11-01 approved 2026-12-01 A+5 value 5,000 lag 30;
VO-4 unapproved undated A+2 value 2,000; VO-5 withdrawn excluded;
VO-6 unapproved 2027-01-15 new E 3x(no rate) unpriced age 16.
Totals: unapproved 4, value at risk 22,000, unpriced 1, undated 1,
approved 1, withdrawn 1.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class VoAgingTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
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
        self.vo("VO-1", "no", "2027-01-01", "A,حفر Excavation,m3,10,")
        self.vo("VO-2", "no", "2026-12-02", "D,عزل Waterproofing,m2,5,2000")
        self.vo("VO-3", "yes", "2026-11-01", "A,حفر Excavation,m3,5,", "2026-12-01", "LETTER-3")
        self.vo("VO-4", "no", "", "A,حفر Excavation,m3,2,")
        self.vo("VO-5", "no", "2027-01-10", "A,حفر Excavation,m3,1,")
        vo5 = next(v for v in self.store.list_variations(self.cid) if v["number"] == "VO-5")
        status, _, payload, _ = self.post(f"/variations/{vo5['id']}/withdraw", {"withdraw_reason": ["dropped"]})
        self.assertEqual(status, 303, payload.decode())
        self.store.create_variation(
            self.cid,
            "VO-6",
            "Unpriced extra",
            False,
            "",
            "",
            [{"code": "E", "description": "Paving", "unit": "m2", "qty_delta": D(3), "rate": None}],
            instruction_date="2027-01-15",
        )

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def vo(self, number, approved, instructed, lines, approval_date="", approval_ref=""):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/variations",
            {
                "number": [number],
                "title": [number],
                "approved": [approved],
                "instruction_date": [instructed],
                "approval_date": [approval_date],
                "approval_ref": [approval_ref],
                "lines": [lines],
            },
        )
        self.assertEqual(status, 303, payload.decode())

    def test_aging_totals_and_rows(self):
        aging = self.store.vo_aging(self.cid, "2027-01-31")
        self.assertEqual(aging["unapproved"], 4)
        self.assertEqual(aging["value_at_risk"], D("22000"))
        self.assertEqual(aging["unpriced"], 1)
        self.assertEqual(aging["undated"], 1)
        self.assertEqual(aging["approved"], 1)
        self.assertEqual(aging["approved_value"], D("5000"))
        self.assertEqual(aging["withdrawn"], 1)
        rows = {r["number"]: r for r in aging["rows"]}
        self.assertEqual((rows["VO-1"]["age_days"], rows["VO-1"]["value"]), (30, D("10000")))
        self.assertEqual((rows["VO-2"]["age_days"], rows["VO-2"]["value"]), (60, D("10000")))
        self.assertEqual(rows["VO-3"]["approval_lag_days"], 30)
        self.assertIsNone(rows["VO-4"]["age_days"])
        self.assertEqual(rows["VO-4"]["state"], "undated")
        self.assertNotIn("VO-5", rows)
        self.assertEqual((rows["VO-6"]["age_days"], rows["VO-6"]["state"]), (16, "unpriced"))
        self.assertIsNone(rows["VO-6"]["value"])
        self.assertEqual(aging["oldest_unapproved"], "VO-2")

    def test_screen_and_csv_need_as_of(self):
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/vo-aging", {}, None)
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("as_of", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/vo-aging.csv", {}, None)
        self.assertEqual(status, 400, payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/vo-aging?as_of=2027-01-31", {}, None)
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("22,000", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/vo-aging.csv?as_of=2027-01-31", {}, None)
        self.assertEqual(status, 200, payload.decode())
        lines = payload.decode().strip().splitlines()
        self.assertEqual(len(lines), 6)  # header + 5 standing VOs
        self.assertIn("VO-6", lines[-1])
        self.assertIn("unpriced", lines[-1])

    def test_approved_age_before_instruction_is_not_negative(self):
        # VO-3 was instructed 2026-11-01; aging it at 2026-10-01 must
        # not show a negative age (the unapproved rows already guard).
        aging = self.store.vo_aging(self.cid, "2026-10-01")
        row = next(r for r in aging["rows"] if r["number"] == "VO-3")
        self.assertIsNone(row["age_days"])
        self.assertEqual(row["approval_lag_days"], 30)

    def test_instruction_after_approval_refused(self):
        before = len(self.store.list_variations(self.cid))
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/variations",
            {
                "number": ["VO-7"],
                "title": ["VO-7"],
                "approved": ["yes"],
                "instruction_date": ["2027-02-01"],
                "approval_date": ["2027-01-15"],
                "approval_ref": ["LETTER-7"],
                "lines": ["A,حفر Excavation,m3,1,"],
            },
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("instruction date", payload.decode())
        self.assertEqual(len(self.store.list_variations(self.cid)), before)


if __name__ == "__main__":
    unittest.main()

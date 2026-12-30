"""Employment records of workers register (SPD GCC 9.4.16).

Hand figures: ER-1 2027-01 Amal local skilled 160h EGP 8000
submitted 2027-02-03; ER-2 2027-01 Bilal local unskilled 160h
EGP 4000 submitted 2027-02-03; ER-3 2027-01 Carl not_local
semi_skilled 100h EGP 6000 not submitted; ER-4 2027-02 Amal
local skilled 150h EGP 7500 not submitted; ER-5 2027-02 Dana
not_local skilled 80h USD 4000 submitted 2027-03-02.
Totals standing 5, submitted 3, not yet 2, local 3, not local
2, hours 650. Jan EGP workers 3 hours 420 wages 18000 local
wages 12000 share 66.67%. Feb EGP wages 7500 share 100.00%.
Feb USD wages 4000 local 0 share 0.00%.
Cancel ER-3 -> standing 4, Jan EGP wages 12000 share 100.00%,
not yet 1; restore -> back. Correct ER-3 wages 6000 -> 5000
and submitted 2027-02-10 -> Jan EGP wages 17000, local share
70.59% (12000/17000), submitted 4, not yet 1, history keeps
6000.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class EmploymentRecords2136Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    def create(self, **over):
        form = {
            "reference": ["ER-1"],
            "month": ["2027-01"],
            "worker_name": ["Amal"],
            "age": ["34"],
            "gender_as_recorded": ["female"],
            "hours_worked": ["160"],
            "skill_category": ["skilled"],
            "wages_paid": ["8000"],
            "currency": ["EGP"],
            "local_status": ["local"],
            "submitted_date": ["2027-02-03"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/employment-records", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/employment-records/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def seed(self):
        rows = [
            {},
            {
                "reference": ["ER-2"],
                "worker_name": ["Bilal"],
                "age": ["28"],
                "gender_as_recorded": ["male"],
                "skill_category": ["unskilled"],
                "wages_paid": ["4000"],
            },
            {
                "reference": ["ER-3"],
                "worker_name": ["Carl"],
                "age": ["41"],
                "gender_as_recorded": ["male"],
                "hours_worked": ["100"],
                "skill_category": ["semi_skilled"],
                "wages_paid": ["6000"],
                "local_status": ["not_local"],
                "submitted_date": [""],
            },
            {
                "reference": ["ER-4"],
                "month": ["2027-02"],
                "hours_worked": ["150"],
                "wages_paid": ["7500"],
                "submitted_date": [""],
            },
            {
                "reference": ["ER-5"],
                "month": ["2027-02"],
                "worker_name": ["Dana"],
                "age": ["30"],
                "hours_worked": ["80"],
                "wages_paid": ["4000"],
                "currency": ["USD"],
                "local_status": ["not_local"],
                "submitted_date": ["2027-03-02"],
            },
        ]
        for row in rows:
            status, _, payload, _ = self.create(**row)
            self.assertEqual(status, 303, payload.decode())

    def test_hand_figures(self):
        self.seed()
        totals = self.store.employment_record_totals(self.cid)
        self.assertEqual(totals["standing"], 5)
        self.assertEqual(totals["submitted"], 3)
        self.assertEqual(totals["not_yet_submitted"], 2)
        self.assertEqual(totals["local"], 3)
        self.assertEqual(totals["not_local"], 2)
        self.assertEqual(totals["hours"], Decimal("650"))
        by = {(g["month"], g["currency"]): g for g in totals["by_month_currency"]}
        jan = by[("2027-01", "EGP")]
        self.assertEqual(jan["workers"], 3)
        self.assertEqual(jan["hours"], Decimal("420"))
        self.assertEqual(jan["wages"], Decimal("18000"))
        self.assertEqual(jan["local_wages"], Decimal("12000"))
        self.assertEqual(jan["local_share_percent"], Decimal("66.67"))
        feb_egp = by[("2027-02", "EGP")]
        self.assertEqual(feb_egp["wages"], Decimal("7500"))
        self.assertEqual(feb_egp["local_share_percent"], Decimal("100.00"))
        feb_usd = by[("2027-02", "USD")]
        self.assertEqual(feb_usd["wages"], Decimal("4000"))
        self.assertEqual(feb_usd["local_wages"], Decimal("0"))
        self.assertEqual(feb_usd["local_share_percent"], Decimal("0.00"))
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/employment-records")
        self.assertEqual(status, 200)
        body = payload.decode()
        self.assertIn("GCC 9.4.16", body)
        self.assertIn("66.67", body)
        self.assertIn("not yet submitted", body)

    def test_cancel_restore_and_correct(self):
        self.seed()
        rows = self.store.list_employment_records(self.cid)
        er3 = next(r for r in rows if r["reference"] == "ER-3")
        status, _, payload, _ = self.act(er3["id"], "cancel", reason="worker left before month")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.employment_record_totals(self.cid)
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(totals["not_yet_submitted"], 1)
        jan = next(g for g in totals["by_month_currency"] if g["month"] == "2027-01")
        self.assertEqual(jan["wages"], Decimal("12000"))
        self.assertEqual(jan["local_share_percent"], Decimal("100.00"))
        status, _, payload, _ = self.act(er3["id"], "restore", reason="record stands")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.employment_record_totals(self.cid)["standing"], 5)
        status, _, payload, _ = self.act(
            er3["id"],
            "correct",
            hours_worked="100",
            wages_paid="5000",
            local_status="not_local",
            submitted_date="2027-02-10",
            reason="payroll corrected and record submitted",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.employment_record_totals(self.cid)
        self.assertEqual(totals["submitted"], 4)
        self.assertEqual(totals["not_yet_submitted"], 1)
        jan = next(g for g in totals["by_month_currency"] if g["month"] == "2027-01")
        self.assertEqual(jan["wages"], Decimal("17000"))
        self.assertEqual(jan["local_share_percent"], Decimal("70.59"))
        history = self.store.get_employment_record(er3["id"])["history"]
        self.assertIn("6000", history)

    def test_refusals_store_nothing(self):
        self.seed()
        bad = [
            {"reference": ["ER-1\u2060"]},
            {"reference": ["ER-6"], "worker_name": [" amal "]},
            {"reference": ["ER-6"], "worker_name": [""]},
            {"reference": ["ER-6"], "worker_name": ["Eve"], "age": [""]},
            {"reference": ["ER-6"], "worker_name": ["Eve"], "age": ["0"]},
            {"reference": ["ER-6"], "worker_name": ["Eve"], "age": ["30.5"]},
            {"reference": ["ER-6"], "worker_name": ["Eve"], "gender_as_recorded": [""]},
            {"reference": ["ER-6"], "worker_name": ["Eve"], "month": ["2027-13"]},
            {"reference": ["ER-6"], "worker_name": ["Eve"], "month": ["Jan 2027"]},
            {"reference": ["ER-6"], "worker_name": ["Eve"], "skill_category": [""]},
            {"reference": ["ER-6"], "worker_name": ["Eve"], "skill_category": ["other"]},
            {"reference": ["ER-6"], "worker_name": ["Eve"], "local_status": [""]},
            {"reference": ["ER-6"], "worker_name": ["Eve"], "hours_worked": ["-1"]},
            {"reference": ["ER-6"], "worker_name": ["Eve"], "hours_worked": [""]},
            {"reference": ["ER-6"], "worker_name": ["Eve"], "wages_paid": ["-5"]},
            {"reference": ["ER-6"], "worker_name": ["Eve"], "currency": [""]},
            {"reference": ["ER-6"], "worker_name": ["Eve"], "submitted_date": ["2027-02-30"]},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.employment_record_totals(self.cid)["standing"], 5)


if __name__ == "__main__":
    unittest.main()

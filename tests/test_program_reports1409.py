"""Program & progress reports register (SPD GCC 30.1-30.3).

Hand figures: PRG-1409 initial program submitted 2027-01-15, planned
0%, actual 0%, next due 2027-02-14, PCC withholding 20,000 EGP.
PR-1409-02 progress report submitted 2027-02-14, data 2027-02-10,
planned 12.5%, actual 10% => variance -2.5 points behind plan, next
due 2027-03-16. At as-of 2027-03-20 the current report is overdue
by 4 days and GCC 30.3 withholding exposure is 20,000 EGP once
(latest standing only).
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class ProgramReports1409Test(unittest.TestCase):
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

    def record(self, **over):
        form = {
            "reference": ["PRG-1409"],
            "kind": ["initial_program"],
            "submitted_date": ["2027-01-15"],
            "data_date": ["2027-01-15"],
            "planned_percent": ["0"],
            "actual_percent": ["0"],
            "forecast_completion_date": ["2027-12-31"],
            "next_due_date": ["2027-02-14"],
            "withholding_amount": ["20000"],
            "currency": ["EGP"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/program-reports", form)

    def page(self, query=""):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/program-reports{query}")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def record_progress(self):
        return self.record(
            reference=["PR-1409-02"],
            kind=["progress_report"],
            submitted_date=["2027-02-14"],
            data_date=["2027-02-10"],
            planned_percent=["12.5"],
            actual_percent=["10"],
            forecast_completion_date=["2028-01-15"],
            next_due_date=["2027-03-16"],
        )

    def test_current_variance_overdue_and_exposure_once(self):
        status, _, payload, _ = self.record()
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.record_progress()
        self.assertEqual(status, 303, payload.decode())
        body = self.page("?as_of=2027-03-20")
        self.assertIn("PR-1409-02", body)
        self.assertIn("-2.5", body)
        self.assertIn("behind plan", body)
        self.assertIn("overdue by 4 days", body)
        self.assertIn("20,000.00", body)
        self.assertNotIn("40,000.00", body)
        # Without as_of nothing is judged overdue.
        self.assertNotIn("overdue by", self.page())

    def test_approval_withdraw_cancel_restore(self):
        self.record()
        self.record_progress()
        row = self.store.list_program_reports(self.cid)[-1]
        status, _, payload, _ = self.post(f"/program-reports/{row['id']}/approve", {"approved_date": ["2027-02-20"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertIn("PM approved 2027-02-20", self.page())
        # Approval before submission refused named, nothing changes.
        status, _, payload, _ = self.post(
            f"/program-reports/{row['id']}/approve",
            {"approved_date": ["2027-02-01"], "reason": ["fix1409"]},
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("before submitted_date", payload.decode())
        status, _, payload, _ = self.post(
            f"/program-reports/{row['id']}/withdraw-approval", {"reason": ["sent in error1409"]}
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertNotIn("PM approved 2027-02-20 —", self.page())
        # Cancel current: previous standing becomes current again.
        status, _, payload, _ = self.post(f"/program-reports/{row['id']}/cancel", {"reason": ["wrong period1409"]})
        self.assertEqual(status, 303, payload.decode())
        body = self.page("?as_of=2027-03-20")
        self.assertIn("cancelled", body)
        status, _, payload, _ = self.post(f"/program-reports/{row['id']}/restore", {"reason": ["period confirmed1409"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertIn("overdue by 4 days", self.page("?as_of=2027-03-20"))

    def test_refusals_store_nothing(self):
        self.record()
        cases = [
            ({"reference": [" prg\u2060-1409 "]}, "same"),
            ({"reference": ["X-1"], "kind": [""]}, "kind is required"),
            ({"reference": ["X-2"], "planned_percent": [""]}, "planned_percent is required"),
            ({"reference": ["X-3"], "actual_percent": ["100.1"]}, "outside 0"),
            ({"reference": ["X-4"], "actual_percent": ["-1"]}, "outside 0"),
            ({"reference": ["X-5"], "withholding_amount": [""]}, "withholding_amount is required"),
            ({"reference": ["X-6"], "withholding_amount": ["-5"]}, "negative"),
            ({"reference": ["X-7"], "data_date": ["2027-01-16"]}, "after submitted_date"),
            ({"reference": ["X-8"], "next_due_date": ["2027-01-15"]}, "not after submitted_date"),
            ({"reference": ["X-9"], "forecast_completion_date": ["2027-01-01"]}, "before data_date"),
        ]
        for over, needle in cases:
            status, _, payload, _ = self.record(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
            self.assertIn(needle, payload.decode(), over)
        self.assertEqual(len(self.store.list_program_reports(self.cid)), 1)

    def test_archived_contract_refuses(self):
        self.record()
        row = self.store.list_program_reports(self.cid)[0]
        self.store.set_archived(self.cid, True, "archived1409")
        status, _, payload, _ = self.record(reference=["PR-1409-03"])
        self.assertEqual(status, 400, payload.decode())
        status, _, payload, _ = self.post(f"/program-reports/{row['id']}/cancel", {"reason": ["x1409"]})
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(len(self.store.list_program_reports(self.cid)), 1)


if __name__ == "__main__":
    unittest.main()

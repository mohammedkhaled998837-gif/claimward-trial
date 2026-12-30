"""Monthly claim calendar: user-entered milestone day counts.

Hand calculation:
- Month 2027-01, period end 2027-01-31, submission 7 days ->
  due 2027-02-07; certification 14 days -> due 2027-02-21;
  payment 28 days -> due 2027-03-21.
- Actual submitted 2027-02-09 -> done, 2 days late.
- As of 2027-02-25, no certification actual: certification overdue
  by 4 days; payment upcoming.
- Correct certification days 14 -> 21: certification due
  2027-02-28, payment due 2027-03-28; as of 2027-02-25 nothing
  overdue.
"""

import unittest
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class ClaimCalendarTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)
        headers = self.ok("/contracts", dict(CONTRACT_FORM))
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self) -> None:
        self.store.close()

    def post(self, path: str, form: dict[str, Any] | None = None) -> Any:
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def ok(self, path: str, form: dict[str, Any] | None = None) -> Any:
        status, _, payload, headers = self.post(path, form)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def form(self, **over: str) -> dict[str, Any]:
        base = {
            "month": "2027-01",
            "period_end": "2027-01-31",
            "submission_days": "7",
            "certification_days": "14",
            "payment_days": "28",
            "actual_submitted": "2027-02-09",
            "actual_certified": "",
            "actual_paid": "",
        }
        base.update(over)
        return {k: [v] for k, v in base.items()}

    def row(self, month: str = "2027-01") -> dict[str, Any]:
        return next(r for r in self.store.list_claim_calendar(self.cid) if r["month"] == month)

    def test_calendar_hand_calc(self) -> None:
        self.ok(f"/contracts/{self.cid}/claim-calendar", self.form())
        row = self.row()
        self.assertEqual(row["submission_due"], "2027-02-07")
        self.assertEqual(row["certification_due"], "2027-02-21")
        self.assertEqual(row["payment_due"], "2027-03-21")
        self.assertEqual(row["submission_late_days"], 2)
        self.assertIsNone(row["certification_late_days"])
        totals = self.store.claim_calendar_totals(self.cid, "2027-02-25")
        self.assertEqual(totals["standing"], 1)
        self.assertEqual(totals["overdue"], [("2027-01", "certification", 4)])
        self.assertEqual(totals["next_due"], ("2027-01", "certification", "2027-02-21"))
        status, _, payload, _ = self.app.handle(
            "GET", f"/contracts/{self.cid}/claim-calendar?as_of=2027-02-25", {}, None
        )
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("2027-03-21", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/claim-calendar.csv", {}, None)
        self.assertEqual(status, 200, payload.decode())
        lines = payload.decode("utf-8-sig").strip().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn("2027-02-07", lines[1])
        self.assertIn("2027-03-21", lines[1])

    def test_correct_cancel_restore_and_refusals(self) -> None:
        self.ok(f"/contracts/{self.cid}/claim-calendar", self.form())
        row = self.row()
        self.ok(
            f"/claim-calendar/{row['id']}/correct",
            {**self.form(certification_days="21"), "reason": ["contract amendment"]},
        )
        row = self.row()
        self.assertEqual(row["certification_due"], "2027-02-28")
        self.assertEqual(row["payment_due"], "2027-03-28")
        self.assertEqual(self.store.claim_calendar_totals(self.cid, "2027-02-25")["overdue"], [])
        # Duplicate standing month and blank day count refused by name.
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/claim-calendar", self.form())
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("already recorded", payload.decode())
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/claim-calendar",
            self.form(month="2027-02", period_end="2027-02-28", payment_days=""),
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("payment_days", payload.decode())
        # Actual certified before actual submitted refused, nothing stored.
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/claim-calendar",
            self.form(month="2027-02", period_end="2027-02-28", actual_certified="2027-02-01"),
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(len(self.store.list_claim_calendar(self.cid)), 1)
        self.ok(f"/claim-calendar/{row['id']}/cancel", {"reason": ["wrong month"]})
        self.assertEqual(self.store.claim_calendar_totals(self.cid, "2027-02-25")["standing"], 0)
        self.ok(f"/claim-calendar/{row['id']}/restore", {"reason": ["month was right"]})
        self.assertEqual(self.store.claim_calendar_totals(self.cid, "2027-02-25")["standing"], 1)

    def test_due_beyond_last_date_refused_nothing_stored(self) -> None:
        # Period end 9999-12-31 plus one submission day has no due
        # date to show: refused by name, and the list keeps working.
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/claim-calendar",
            self.form(
                month="9999-12",
                period_end="9999-12-31",
                submission_days="1",
                certification_days="0",
                payment_days="0",
                actual_submitted="",
            ),
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("9999-12-31", payload.decode())
        self.assertEqual(self.store.list_claim_calendar(self.cid), [])

"""Termination register (SPD GCC 61).

Hand figures: TERM-1902 employer listed (d) notice
2027-04-01. TERM-1902B contractor listed (b) 2027-04-02.
TERM-1902C employer convenience 2027-04-03. TERM-1902D
contractor other_breach 2027-04-04 awaiting PM.
TERM-1902E employer listed (h) notice 2027-04-01, earliest
termination 2027-04-15 (14 days written notice). Totals
standing 5, employer 3, contractor 2, convenience 1,
listed 3, awaiting_pm 1, terminated 0. PM decides D
fundamental 2027-04-10; terminate A 2027-04-20; duties
stopped/safe/left: terminated 1, duties_complete 1,
awaiting_pm 0, pm_fundamental 1.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Terminations1902Test(unittest.TestCase):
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
            "reference": ["TERM-1902"],
            "party": ["employer"],
            "ground": ["listed_fundamental"],
            "breach_code": ["d"],
            "notice_date": ["2027-04-01"],
            "description": ["Certified payment unpaid 84 days"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/terminations", form)

    def act(self, entry_id, action, **form):
        return self.post(f"/terminations/{entry_id}/{action}", {k: [v] for k, v in form.items()})

    def build(self):
        for over in (
            {},
            {
                "reference": ["TERM-1902B"],
                "party": ["contractor"],
                "breach_code": ["b"],
                "notice_date": ["2027-04-02"],
                "description": ["PM delay instruction not withdrawn 28 days"],
            },
            {
                "reference": ["TERM-1902C"],
                "ground": ["employer_convenience"],
                "breach_code": [""],
                "notice_date": ["2027-04-03"],
                "description": ["Employer convenience"],
            },
            {
                "reference": ["TERM-1902D"],
                "party": ["contractor"],
                "ground": ["other_breach"],
                "breach_code": [""],
                "notice_date": ["2027-04-04"],
                "description": ["Other breach notice to PM"],
            },
            {
                "reference": ["TERM-1902E"],
                "breach_code": ["h"],
                "description": ["Fraud and corruption judgment"],
            },
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())

    def test_day_and_totals(self):
        self.build()
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/terminations")
        self.assertEqual(status, 200, payload.decode())
        page = payload.decode()
        for text in ("TERM-1902", "GCC 61", "awaiting"):
            self.assertIn(text, page)
        totals = self.store.termination_totals(self.cid)
        self.assertEqual(
            totals,
            {
                "standing": 5,
                "employer": 3,
                "contractor": 2,
                "convenience": 1,
                "listed": 3,
                "awaiting_pm": 1,
                "pm_fundamental": 0,
                "pm_not_fundamental": 0,
                "terminated": 0,
                "duties_complete": 0,
            },
        )
        rows = {r["reference"]: r for r in self.store.list_terminations(self.cid)}
        # PM decides D fundamental; termination then allowed.
        status, _, payload, _ = self.act(
            rows["TERM-1902D"]["id"],
            "pm-decide",
            decision="fundamental",
            decision_date="2027-04-10",
            decision_reference="PM-DEC-1",
        )
        self.assertEqual(status, 303, payload.decode())
        # Terminate A and record GCC 61.4 duties.
        aid = rows["TERM-1902"]["id"]
        status, _, payload, _ = self.act(aid, "terminate", termination_date="2027-04-20")
        self.assertEqual(status, 303, payload.decode())
        for duty, when in (
            ("stopped_work", "2027-04-20"),
            ("site_safe", "2027-04-21"),
            ("left_site", "2027-04-25"),
        ):
            status, _, payload, _ = self.act(aid, "duty", duty=duty, duty_date=when)
            self.assertEqual(status, 303, payload.decode())
        totals = self.store.termination_totals(self.cid)
        self.assertEqual(totals["terminated"], 1)
        self.assertEqual(totals["duties_complete"], 1)
        self.assertEqual(totals["awaiting_pm"], 0)
        self.assertEqual(totals["pm_fundamental"], 1)

    def test_refusals_store_nothing(self):
        self.build()
        rows = {r["reference"]: r for r in self.store.list_terminations(self.cid)}
        bad_creates = (
            {"reference": ["TERM-1902\u2060"]},  # duplicate invisible variant
            {"reference": ["TERM-1902X"], "party": [""]},
            {"reference": ["TERM-1902X"], "ground": [""]},
            {
                "reference": ["TERM-1902X"],
                "party": ["contractor"],
                "ground": ["employer_convenience"],
                "breach_code": [""],
            },
            {"reference": ["TERM-1902X"], "breach_code": [""]},
            {"reference": ["TERM-1902X"], "ground": ["other_breach"], "breach_code": ["a"]},
            {"reference": ["TERM-1902X"], "description": [""]},
            {"reference": ["TERM-1902X"], "notice_date": [""]},
        )
        for over in bad_creates:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.termination_totals(self.cid)["standing"], 5)
        # (h) termination before notice+14 refused named.
        status, _, payload, _ = self.act(rows["TERM-1902E"]["id"], "terminate", termination_date="2027-04-14")
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("14", payload.decode())
        # Other breach termination before PM decision refused.
        status, _, payload, _ = self.act(rows["TERM-1902D"]["id"], "terminate", termination_date="2027-04-20")
        self.assertEqual(status, 400, payload.decode())
        # Duty before termination refused; PM decide on listed refused.
        status, _, payload, _ = self.act(rows["TERM-1902"]["id"], "duty", duty="stopped_work", duty_date="2027-04-20")
        self.assertEqual(status, 400, payload.decode())
        status, _, payload, _ = self.act(
            rows["TERM-1902"]["id"],
            "pm-decide",
            decision="fundamental",
            decision_date="2027-04-10",
            decision_reference="X",
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.termination_totals(self.cid)["terminated"], 0)

    def test_withdraw_correct_cancel_restore(self):
        self.build()
        rows = {r["reference"]: r for r in self.store.list_terminations(self.cid)}
        did = rows["TERM-1902D"]["id"]
        self.act(
            did,
            "pm-decide",
            decision="not_fundamental",
            decision_date="2027-04-10",
            decision_reference="PM-DEC-2",
        )
        status, _, payload, _ = self.act(did, "terminate", termination_date="2027-04-20")
        self.assertEqual(status, 400, payload.decode())
        status, _, payload, _ = self.act(did, "withdraw-pm-decision", reason="decision recalled")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.termination_totals(self.cid)["awaiting_pm"], 1)
        aid = rows["TERM-1902"]["id"]
        self.act(aid, "terminate", termination_date="2027-04-20")
        status, _, payload, _ = self.act(aid, "terminate", termination_date="2027-04-21")
        self.assertEqual(status, 400, payload.decode())
        self.act(aid, "duty", duty="stopped_work", duty_date="2027-04-20")
        status, _, payload, _ = self.act(aid, "withdraw-duty", duty="stopped_work", reason="wrong date")
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.act(aid, "withdraw-termination", reason="notice withdrawn")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.termination_totals(self.cid)["terminated"], 0)
        status, _, payload, _ = self.act(aid, "correct", description="Corrected description", reason="typo")
        self.assertEqual(status, 303, payload.decode())
        self.act(aid, "cancel", reason="recorded in error")
        self.assertEqual(self.store.termination_totals(self.cid)["standing"], 4)
        self.act(aid, "restore", reason="was correct")
        self.assertEqual(self.store.termination_totals(self.cid)["standing"], 5)

    def test_duty_dates_are_recorded_and_withdrawable(self):
        # Regression: recording a GCC 61.4 duty must store its date in
        # that duty's own column, so totals and withdrawal see it.
        self.build()
        rows = {r["reference"]: r for r in self.store.list_terminations(self.cid)}
        aid = rows["TERM-1902"]["id"]
        status, _, payload, _ = self.act(aid, "terminate", termination_date="2027-04-20")
        self.assertEqual(status, 303, payload.decode())
        for duty, when in (
            ("stopped_work", "2027-04-20"),
            ("site_safe", "2027-04-21"),
            ("left_site", "2027-04-25"),
        ):
            status, _, payload, _ = self.act(aid, "duty", duty=duty, duty_date=when)
            self.assertEqual(status, 303, payload.decode())
        row = self.store.get_termination(aid)
        self.assertEqual(row["stopped_work_date"], "2027-04-20")
        self.assertEqual(row["site_safe_date"], "2027-04-21")
        self.assertEqual(row["left_site_date"], "2027-04-25")
        self.assertEqual(self.store.termination_totals(self.cid)["duties_complete"], 1)
        status, _, payload, _ = self.act(aid, "withdraw-duty", duty="stopped_work", reason="wrong date")
        self.assertEqual(status, 303, payload.decode())
        self.assertIsNone(self.store.get_termination(aid)["stopped_work_date"])
        self.assertEqual(self.store.termination_totals(self.cid)["duties_complete"], 0)


if __name__ == "__main__":
    unittest.main()

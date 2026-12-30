"""Claims register guards.

Hand calc: line qty 2 x rate 100 = claimed 200.00; assessed qty 2 x
assessed rate 90 = assessed 180.00. Certified above 180.00 is refused
unless a named override is written; rejected means 0 granted days and
0 certified. Bad dates are refused by name and store nothing; a bad
date already stored renders a named error, never bricks the register.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

EVENT = {
    "number": "CL-116",
    "title_ar": "تأخر",
    "title_en": "Delay",
    "cause": "late drawings",
    "event_start": "2027-04-01",
    "event_end": "2027-04-10",
    "notice_date": "2027-04-05",
    "notice_reference": "NOT-116",
    "notice_window_days": "10",
    "eot_days_claimed": "9",
}
LINE = {
    "description_ar": "طاقم",
    "description_en": "Staff",
    "quantity": "2",
    "rate": "100",
    "assessed_quantity": "2",
    "assessed_rate": "90",
    "assessed_basis": "site diary",
    "evidence_reference": "EV-116",
}
DECIDE = {
    "decision": "partly",
    "eot_days_granted": "6",
    "decision_date": "2027-05-02",
    "decision_reference": "DEC-116-1",
    "certified_amount": "180",
    "certified_in_claim": "3",
}


class GuardsTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def post(self, path, form):
        form = {k: (v if isinstance(v, list) else [v]) for k, v in form.items()}
        form["csrf_token"] = [self.app.csrf_token]
        return self.app.handle("POST", path, form, None)

    def get_register(self):
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/claim-events", {}, None)
        return status, payload.decode()

    def make_event(self, **over):
        form = dict(EVENT, **over)
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/claim-events", form)
        self.assertEqual(status, 303, payload.decode())
        return self.store.list_claim_events(self.cid)[-1]["id"]

    def make_line(self, eid, **over):
        status, _, payload, _ = self.post(f"/claim-events/{eid}/lines", dict(LINE, **over))
        self.assertEqual(status, 303, payload.decode())

    # -- dates ---------------------------------------------------------
    def test_not_a_date_refused_nothing_stored_register_loads(self):
        for field in ("event_start", "event_end", "notice_date"):
            with self.subTest(field=field):
                status, _, payload, _ = self.post(
                    f"/contracts/{self.cid}/claim-events", dict(EVENT, **{field: "not-a-date"})
                )
                self.assertEqual(status, 400, payload.decode())
                self.assertIn(field, payload.decode())
                self.assertIn("not-a-date", payload.decode())
                self.assertEqual(self.store.list_claim_events(self.cid), [])
        status, _ = self.get_register()
        self.assertEqual(status, 200)

    def test_end_before_start_and_notice_before_event_refused(self):
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/claim-events", dict(EVENT, event_end="2027-03-31"))
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("event_end", payload.decode())
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/claim-events", dict(EVENT, notice_date="2027-03-31"))
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("notice_date", payload.decode())
        self.assertEqual(self.store.list_claim_events(self.cid), [])

    def test_notice_before_event_with_named_rule_accepted_and_shown(self):
        eid = self.make_event(notice_date="2027-03-31", notice_before_event_rule="GCC 51 early warning CL-116")
        ev = self.store.get_claim_event(eid)
        self.assertIn("GCC 51 early warning CL-116", ev["history"])
        status, text = self.get_register()
        self.assertEqual(status, 200)
        self.assertIn("GCC 51 early warning CL-116", text)

    def test_bad_stored_date_renders_named_error_not_crash(self):
        self.make_event()
        self.store.conn.execute(
            "INSERT INTO claim_events (contract_id, number, event_start,"
            " event_end, notice_date, notice_reference,"
            " notice_window_days, decision_date) VALUES"
            " (?, 'CL-BAD', 'not-a-date', '2027-04-10', '2027-04-05',"
            " 'NOT-BAD', 10, 'also-bad')",
            (self.cid,),
        )
        self.store.conn.commit()
        status, text = self.get_register()
        self.assertEqual(status, 200)
        self.assertIn("CL-116", text)  # good event still shown
        self.assertIn("CL-BAD", text)
        self.assertIn("not-a-date", text)
        self.assertIn("invalid", text.lower())

    # -- lines ---------------------------------------------------------
    def test_blank_basis_evidence_and_negative_qty_refused_by_name(self):
        eid = self.make_event()
        for over, name in (
            ({"assessed_basis": "  "}, "assessed_basis"),
            ({"evidence_reference": ""}, "evidence_reference"),
            ({"quantity": "-2"}, "quantity"),
            ({"assessed_quantity": "-2"}, "assessed_quantity"),
        ):
            with self.subTest(name=name):
                status, _, payload, _ = self.post(f"/claim-events/{eid}/lines", dict(LINE, **over))
                self.assertEqual(status, 400, payload.decode())
                self.assertIn(name, payload.decode())
                self.assertEqual(self.store.list_claim_events(self.cid)[0]["lines"], [])

    # -- decision ------------------------------------------------------
    def test_decision_date_invalid_refused_and_valid_date_shown(self):
        eid = self.make_event()
        self.make_line(eid)
        status, _, payload, _ = self.post(f"/claim-events/{eid}/decide", dict(DECIDE, decision_date="not-a-date"))
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("decision_date", payload.decode())
        ev = self.store.get_claim_event(eid)
        self.assertEqual(ev["status"], "submitted")
        self.assertEqual(ev["decision_date"], "")
        status, _, payload, _ = self.post(f"/claim-events/{eid}/decide", DECIDE)
        self.assertEqual(status, 303, payload.decode())
        status, text = self.get_register()
        self.assertEqual(status, 200)
        self.assertIn("2027-05-02", text)

    def test_rejected_means_zero_granted_and_zero_certified(self):
        eid = self.make_event()
        self.make_line(eid)
        for over in (
            {"eot_days_granted": "5", "certified_amount": "0"},
            {"eot_days_granted": "0", "certified_amount": "10"},
        ):
            with self.subTest(over=over):
                status, _, payload, _ = self.post(
                    f"/claim-events/{eid}/decide", dict(DECIDE, decision="rejected", **over)
                )
                self.assertEqual(status, 400, payload.decode())
                self.assertIn("rejected", payload.decode())
                self.assertEqual(self.store.get_claim_event(eid)["status"], "submitted")
        status, _, payload, _ = self.post(
            f"/claim-events/{eid}/decide", dict(DECIDE, decision="rejected", eot_days_granted="0", certified_amount="0")
        )
        self.assertEqual(status, 303, payload.decode())

    def test_certified_above_assessed_refused_unless_named_override(self):
        eid = self.make_event()
        self.make_line(eid)  # assessed 180.00 by hand
        status, _, payload, _ = self.post(f"/claim-events/{eid}/decide", dict(DECIDE, certified_amount="99999"))
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("99999", payload.decode())
        self.assertIn("180", payload.decode())
        self.assertEqual(self.store.get_claim_event(eid)["status"], "submitted")
        status, _, payload, _ = self.post(
            f"/claim-events/{eid}/decide",
            dict(DECIDE, certified_amount="200", certified_override_reason="Engineer letter ENG-116"),
        )
        self.assertEqual(status, 303, payload.decode())
        ev = self.store.get_claim_event(eid)
        self.assertIn("Engineer letter ENG-116", ev["history"])
        status, text = self.get_register()
        self.assertIn("Engineer letter ENG-116", text)

    def test_redecision_history_keeps_old_certified_amount(self):
        eid = self.make_event()
        self.make_line(eid)
        status, _, payload, _ = self.post(f"/claim-events/{eid}/decide", DECIDE)  # certified 180
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/claim-events/{eid}/reopen", {"reason": "new site diary page 44"})
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(
            f"/claim-events/{eid}/decide",
            dict(DECIDE, decision_reference="DEC-116-2", decision_date="2027-05-20", certified_amount="150"),
        )
        self.assertEqual(status, 303, payload.decode())
        ev = self.store.get_claim_event(eid)
        self.assertIn("DEC-116-1", ev["history"])
        self.assertIn("180", ev["history"])  # old certified not lost
        self.assertIn("150", ev["history"])
        status, text = self.get_register()
        self.assertIn("DEC-116-1", text)
        self.assertIn("180", text)
        self.assertIn("2027-05-20", text)


if __name__ == "__main__":
    unittest.main()

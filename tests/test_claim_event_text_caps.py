"""Claim-event register written text past 50,000 chars refused by name.

Every other written reason/title in the month (VO title and withdrawal
reason, sheet notes, deduction, price-adjustment, return, delay-days,
correction, payment and archive reasons, final-checklist evidence)
refuses past 50,000 characters naming the actual length, because a
paste accident must not land in the money record.  The claim-event
register (README: Claims and prolongation) stored its written fields
at any length: event title/cause/notice reference, prolongation-line
descriptions, assessed basis and evidence reference, decision
reference and override reasons, withdraw/reopen reason, and the final
checklist reason beside its already-capped evidence reference.

Hand calc: no money moves in these refusals — the event list, its
lines and its status are asserted unchanged after each refusal, and a
field of exactly 50,000 characters is accepted as written.
"""

from tests.test_web_day import WebDayTest

OVER = "x" * 50001
AT_CAP = "y" * 50000


class ClaimEventTextCapsTest(WebDayTest):
    def event_form(self, **over):
        form = {
            "number": ["EV-CAP"],
            "title_ar": ["عنوان"],
            "title_en": ["title"],
            "cause": ["cause"],
            "event_start": ["2027-02-01"],
            "event_end": ["2027-02-14"],
            "notice_date": ["2027-02-08"],
            "notice_reference": ["REF-CAP"],
            "notice_window_days": ["10"],
            "eot_days_claimed": ["15"],
        }
        form.update({k: [v] for k, v in over.items()})
        return form

    def create_event(self, cid, **over):
        status, _, payload, _ = self.post(f"/contracts/{cid}/claim-events", self.event_form(**over))
        self.assertEqual(status, 303, payload.decode())
        return self.store.list_claim_events(cid)[0]["id"]

    def test_create_event_text_over_cap_refused_named_at_once(self):
        cid = self.create_contract()
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/claim-events",
            self.event_form(title_en=OVER, cause="z" * 50002, notice_reference="r" * 50003),
        )
        body = payload.decode()
        self.assertEqual(status, 400, body)
        for length in ("50001", "50002", "50003", "50000"):
            self.assertIn(length, body)
        self.assertEqual(self.store.list_claim_events(cid), [])

    def test_create_event_text_at_cap_accepted(self):
        cid = self.create_contract()
        eid = self.create_event(cid, title_en=AT_CAP)
        ev = self.store.list_claim_events(cid)[0]
        self.assertEqual(ev["id"], eid)
        self.assertEqual(ev["title_en"], AT_CAP)

    def test_prolongation_line_text_over_cap_refused_named(self):
        cid = self.create_contract()
        eid = self.create_event(cid)
        line = {
            "description_ar": ["طاقم"],
            "description_en": ["Staff"],
            "quantity": ["1"],
            "rate": ["1000"],
            "assessed_quantity": ["1"],
            "assessed_rate": ["1000"],
            "assessed_basis": [OVER],
            "evidence_reference": ["e" * 50002],
        }
        status, _, payload, _ = self.post(f"/claim-events/{eid}/lines", line)
        body = payload.decode()
        self.assertEqual(status, 400, body)
        self.assertIn("50001", body)
        self.assertIn("50002", body)
        self.assertEqual(self.store.list_claim_events(cid)[0]["lines"], [])
        status, _, payload, _ = self.post(
            f"/claim-events/{eid}/lines",
            dict(line, assessed_basis=[AT_CAP], evidence_reference=["EV-1"]),
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_claim_events(cid)[0]["lines"]), 1)

    def test_decide_and_status_reason_over_cap_refused_named(self):
        cid = self.create_contract()
        eid = self.create_event(cid)
        decide = {
            "decision": ["granted"],
            "decision_date": ["2027-03-01"],
            "decision_reference": [OVER],
            "eot_days_granted": ["10"],
        }
        status, _, payload, _ = self.post(f"/claim-events/{eid}/decide", decide)
        body = payload.decode()
        self.assertEqual(status, 400, body)
        self.assertIn("50001", body)
        self.assertEqual(self.store.list_claim_events(cid)[0]["status"], "submitted")
        status, _, payload, _ = self.post(f"/claim-events/{eid}/decide", dict(decide, decision_reference=["DEC-1"]))
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/claim-events/{eid}/reopen", {"reason": [OVER]})
        body = payload.decode()
        self.assertEqual(status, 400, body)
        self.assertIn("50001", body)
        self.assertEqual(self.store.list_claim_events(cid)[0]["status"], "decided")

    def test_final_checklist_reason_over_cap_refused_named(self):
        cid = self.create_contract()
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/final-checklist/quantities",
            {"status": ["not_applicable"], "evidence_ref": [""], "recorded_date": ["2027-05-01"], "reason": [OVER]},
        )
        body = payload.decode()
        self.assertEqual(status, 400, body)
        self.assertIn("50001", body)
        item = {r["item_key"]: r for r in self.store.list_final_checklist(cid)}["quantities"]
        self.assertEqual(item["status"], "open")
        self.assertEqual(item["reason"], "")

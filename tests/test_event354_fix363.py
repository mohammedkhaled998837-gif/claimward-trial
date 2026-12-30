"""Claim-event date, identity and sanity fixes.

Hand calc: contract 300,000 (CONTRACT_FORM). Claim A qty 1 x 1000 =
gross 1,000; money deduction 999,999 makes certified net deeply
negative, so certify must stop naming the negative net unless
confirm_negative_net is ticked. Event EV363 / ev363 / EV+ZWSP+363 is
one event. Days over 3650 refused named. Granted 999999 against
claimed 15 refused; granted 20 against claimed 15 needs a named
eot_override_reason. Prolongation 999,999,999 x 999,999,999 is over
10x contract value (3,000,000) and refused unless confirm_sanity.
Truncated own backup refused by name, current DB survives.
"""

import os
import sqlite3
import tempfile

from tests.test_web_day import WebDayTest


class Event354Fix363Test(WebDayTest):
    def event(self, cid, number, ref="REF363", window="10", claimed="15"):
        return self.post(
            f"/contracts/{cid}/claim-events",
            {
                "number": [number],
                "title_ar": ["ت"],
                "title_en": ["t"],
                "cause": ["c"],
                "event_start": ["2027-02-01"],
                "event_end": ["2027-02-14"],
                "notice_date": ["2027-02-08"],
                "notice_reference": [ref],
                "notice_window_days": [window],
                "eot_days_claimed": [claimed],
            },
        )

    def test_event_identity_variants_refused(self):
        cid = self.create_contract()
        status, *_ = self.event(cid, "EV363")
        self.assertEqual(status, 303)
        for i, variant in enumerate(("ev363", "EV\u200b363", " Ev363 ")):
            status, _, payload, _ = self.event(cid, variant, ref=f"OTHER{i}")
            self.assertEqual(status, 400, (variant, payload.decode()))
            self.assertIn("EV363", payload.decode())
        # notice reference variant on a fresh number also refused
        status, _, payload, _ = self.event(cid, "EV363B", ref="ref363")
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("REF363", payload.decode())
        self.assertEqual(len(self.store.list_claim_events(cid)), 1)

    def test_huge_days_refused_named(self):
        cid = self.create_contract()
        for kw in ({"window": "999999"}, {"claimed": "999999"}, {"window": "3651"}, {"claimed": "3651"}):
            status, _, payload, _ = self.event(cid, "EV363H", **kw)
            self.assertEqual(status, 400, (kw, payload.decode()))
            self.assertIn("3650", payload.decode())
        self.assertEqual(self.store.list_claim_events(cid), [])
        status, *_ = self.event(cid, "EV363H", window="3650", claimed="3650")
        self.assertEqual(status, 303)

    def test_granted_over_claimed_needs_named_reason(self):
        cid = self.create_contract()
        self.event(cid, "EV363G")
        eid = self.store.list_claim_events(cid)[0]["id"]
        decide = {"decision": ["granted"], "decision_date": ["2027-03-01"], "decision_reference": ["DEC363"]}
        status, _, payload, _ = self.post(f"/claim-events/{eid}/decide", dict(decide, eot_days_granted=["999999"]))
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("3650", payload.decode())
        status, _, payload, _ = self.post(f"/claim-events/{eid}/decide", dict(decide, eot_days_granted=["20"]))
        body = payload.decode()
        self.assertEqual(status, 400, body)
        self.assertIn("20", body)
        self.assertIn("15", body)
        self.assertEqual(self.store.list_claim_events(cid)[0]["status"], "submitted")
        status, _, payload, _ = self.post(
            f"/claim-events/{eid}/decide",
            dict(decide, eot_days_granted=["20"], eot_override_reason=["مهندس منح أكثر — engineer grant"]),
        )
        self.assertEqual(status, 303, payload.decode())
        ev = self.store.list_claim_events(cid)[0]
        self.assertEqual(ev["eot_days_granted"], 20)
        self.assertIn("eot_override_reason", ev["history"])

    def test_prolongation_over_10x_contract_refused(self):
        cid = self.create_contract()
        self.event(cid, "EV363P")
        eid = self.store.list_claim_events(cid)[0]["id"]
        line = {
            "description_ar": ["طاقم"],
            "description_en": ["Staff"],
            "quantity": ["999999999"],
            "rate": ["999999999"],
            "assessed_quantity": ["1"],
            "assessed_rate": ["1"],
            "assessed_basis": ["basis"],
            "evidence_reference": ["EV"],
        }
        status, _, payload, _ = self.post(f"/claim-events/{eid}/lines", line)
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("10", payload.decode())
        self.assertEqual(self.store.list_claim_events(cid)[0]["lines"], [])
        status, _, payload, _ = self.post(
            f"/claim-events/{eid}/lines",
            dict(line, quantity=["1"], rate=["1000"], assessed_quantity=["1"], assessed_rate=["1000"]),
        )
        self.assertEqual(status, 303, payload.decode())

    def test_negative_certified_net_needs_confirm(self):
        cid = self.create_contract()
        self.import_boq(cid)
        claim = self.create_claim(cid, {"A": 1, "B": 0, "C": 0})
        status, *_ = self.post(f"/claims/{claim}/submit")
        self.assertEqual(status, 303)
        a = self.item_ids(cid)["A"]
        status, _, payload, _ = self.post(
            f"/claims/{claim}/deductions",
            {"item_id": [str(a)], "qty_deducted": ["0"], "amount_deducted": ["999999"], "reason": ["خصم ضخم"]},
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/claims/{claim}/certify")
        body = payload.decode()
        self.assertEqual(status, 400, body)
        self.assertIn("confirm_negative_net", body)
        self.assertEqual(self.store.get_claim(claim)["status"], "submitted")
        status, _, payload, _ = self.post(f"/claims/{claim}/certify", {"confirm_negative_net": ["1"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.get_claim(claim)["status"], "certified")

    def test_restore_truncated_backup_refused_named(self):
        cid = self.create_contract()
        fd, path = tempfile.mkstemp(dir=os.environ.get("TMPDIR"), suffix=".sqlite3")
        os.close(fd)
        try:
            dest = sqlite3.connect(path)
            self.store.conn.backup(dest)
            dest.close()
            with open(path, "rb") as handle:
                data = handle.read()
        finally:
            os.unlink(path)
        self.assertGreater(len(data), 2000)
        status, _, payload, _ = self.post(
            "/restore", {"confirm_rollback": ["1"]}, files={"backup_file": ("trunc.sqlite3", data[:2000])}
        )
        body = payload.decode()
        self.assertEqual(status, 400, body)
        self.assertIn("nothing restored", body)
        self.assertEqual(len(self.store.list_contracts()), 1)
        self.assertEqual(self.store.get_contract(cid)["id"], cid)

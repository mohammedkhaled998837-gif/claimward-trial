"""PM decisions, delegation & communications (SPD GCC 4.1, 5.1, 6.1).

Hand figures: DEL-1678 delegation written sent 2027-02-01
delivered 2027-02-03, effective 2027-02-03. DEC-1678 delegate
decision delivered 2027-02-10 inside it. Delegate decision sent
2027-02-02 refused. REV-1678 revocation sent 2027-03-01
undelivered: delegation still active, awaiting 9 days at as-of
2027-03-10. NOT-1678 oral notice never effective. Totals then
standing 4, effective 2, awaiting_delivery 1,
not_written_not_effective 1, delegations_active 1,
delegations_revoked 0, decisions_by_delegate 1. Revocation
delivered 2027-03-12: effective 3, awaiting 0, active 0,
revoked 1; delegate decision 2027-03-13 refused.
"""

import unittest
from datetime import date

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class PmCommunications1678Test(unittest.TestCase):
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
            "reference": ["DEL-1678"],
            "kind": ["delegation"],
            "party_name": ["site engineer"],
            "subject": ["certify daywork forms"],
            "written": ["written"],
            "sent_date": ["2027-02-01"],
            "decided_by": [""],
            "delegation_reference": [""],
            "revokes_reference": [""],
            "pcc_position": ["pcc_allows_or_silent"],
            "delegate_is_adjudicator": ["not_adjudicator"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/pm-communications", form)

    def rows(self):
        return {r["reference"]: r for r in self.store.list_pm_communications(self.cid)}

    def deliver(self, ref, when):
        return self.post(
            f"/pm-communications/{self.rows()[ref]['id']}/deliver",
            {"delivered_date": [when]},
        )

    def test_delegation_decision_revocation_and_written_only(self):
        self.assertEqual(self.record()[0], 303)
        # duplicate identity variant refused, nothing stored
        status, _, payload, _ = self.record(reference=[" del\u2060-1678 "])
        self.assertEqual(status, 400)
        self.assertIn("DEL-1678", payload.decode())
        self.assertEqual(len(self.rows()), 1)
        # blank kind / written / PCC / adjudicator refused, no defaults
        for over in (
            {"reference": ["X1"], "kind": [""]},
            {"reference": ["X2"], "written": [""]},
            {"reference": ["X3"], "pcc_position": [""]},
            {"reference": ["X4"], "delegate_is_adjudicator": [""]},
            # delegation to the Adjudicator: GCC 5.1 exception
            {"reference": ["X5"], "delegate_is_adjudicator": ["is_adjudicator"]},
            # PCC prohibits delegation
            {"reference": ["X6"], "pcc_position": ["pcc_prohibits"]},
        ):
            self.assertEqual(self.record(**over)[0], 400, over)
        self.assertEqual(len(self.rows()), 1)

        # delegate decision before delegation delivered: refused
        decision = {
            "reference": ["DEC-1678"],
            "kind": ["pm_decision"],
            "party_name": ["site engineer"],
            "subject": ["daywork form F-1 certified"],
            "decided_by": ["delegate"],
            "delegation_reference": ["DEL-1678"],
            "pcc_position": [""],
            "delegate_is_adjudicator": [""],
        }
        self.assertEqual(self.record(**decision, sent_date=["2027-02-02"])[0], 400)
        self.assertEqual(len(self.rows()), 1)
        # delivery before sent refused; then delivered 2027-02-03
        self.assertEqual(self.deliver("DEL-1678", "2027-01-31")[0], 400)
        self.assertEqual(self.deliver("DEL-1678", "2027-02-03")[0], 303)
        # second delivery refused
        self.assertEqual(self.deliver("DEL-1678", "2027-02-04")[0], 400)

        self.assertEqual(self.record(**decision, sent_date=["2027-02-10"])[0], 303)
        self.assertEqual(self.deliver("DEC-1678", "2027-02-10")[0], 303)
        # withdrawing delegation delivery blocked: decision stands on it
        status, _, payload, _ = self.post(
            f"/pm-communications/{self.rows()['DEL-1678']['id']}/withdraw-delivery",
            {"reason": ["sent to wrong office"]},
        )
        self.assertEqual(status, 400)
        self.assertIn("DEC-1678", payload.decode())

        # oral notice recorded, never effective; delivery refused
        self.assertEqual(
            self.record(
                reference=["NOT-1678"],
                kind=["notice"],
                party_name=["Project Manager"],
                subject=["oral instruction to proceed"],
                written=["not_written"],
                sent_date=["2027-02-15"],
                pcc_position=[""],
                delegate_is_adjudicator=[""],
            )[0],
            303,
        )
        self.assertEqual(self.deliver("NOT-1678", "2027-02-15")[0], 400)

        # revocation of unknown / non-delegation refused
        revocation = {
            "reference": ["REV-1678"],
            "kind": ["revocation"],
            "party_name": ["Project Manager"],
            "subject": ["revoke daywork certification delegation"],
            "sent_date": ["2027-03-01"],
            "pcc_position": [""],
            "delegate_is_adjudicator": [""],
        }
        self.assertEqual(self.record(**revocation, revokes_reference=["NOPE"])[0], 400)
        self.assertEqual(self.record(**revocation, revokes_reference=["DEC-1678"])[0], 400)
        self.assertEqual(self.record(**revocation, revokes_reference=["del-1678"])[0], 303)

        counts = self.store.pm_communication_counts(self.cid, date(2027, 3, 10))
        self.assertEqual(
            counts,
            {
                "standing": 4,
                "effective": 2,
                "awaiting_delivery": 1,
                "awaiting_days_max": 9,
                "not_written_not_effective": 1,
                "delegations_active": 1,
                "delegations_revoked": 0,
                "decisions_by_delegate": 1,
            },
        )
        # without as-of, awaiting days unjudged
        self.assertEqual(self.store.pm_communication_counts(self.cid, None)["awaiting_days_max"], 0)

        status, _, payload, _ = self.get(f"/contracts/{self.cid}/pm-communications?as_of=2027-03-10")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("GCC 5.1", text)
        self.assertIn("effective 2027-02-03", text)
        self.assertIn("awaiting delivery — 9 day(s)", text)
        self.assertIn("not written — not effective", text)

        # revocation delivered: delegation revoked from that date
        self.assertEqual(self.deliver("REV-1678", "2027-03-12")[0], 303)
        counts = self.store.pm_communication_counts(self.cid, date(2027, 3, 15))
        self.assertEqual(counts["effective"], 3)
        self.assertEqual(counts["awaiting_delivery"], 0)
        self.assertEqual(counts["delegations_active"], 0)
        self.assertEqual(counts["delegations_revoked"], 1)
        # delegate decision after revocation refused, nothing stored
        self.assertEqual(
            self.record(
                **{**decision, "reference": ["DEC-1678C"]},
                sent_date=["2027-03-13"],
            )[0],
            400,
        )
        self.assertNotIn("DEC-1678C", self.rows())

        # withdraw revocation delivery restores the delegation
        self.assertEqual(
            self.post(
                f"/pm-communications/{self.rows()['REV-1678']['id']}/withdraw-delivery",
                {"reason": ["revocation notice recalled before reliance"]},
            )[0],
            303,
        )
        counts = self.store.pm_communication_counts(self.cid, date(2027, 3, 15))
        self.assertEqual(counts["delegations_active"], 1)
        self.assertEqual(counts["delegations_revoked"], 0)

        # correct + cancel/restore with reason, history kept
        self.assertEqual(
            self.post(
                f"/pm-communications/{self.rows()['NOT-1678']['id']}/correct",
                {
                    "party_name": ["Project Manager"],
                    "subject": ["oral instruction to proceed (corrected wording)"],
                    "reason": ["subject mistyped"],
                },
            )[0],
            303,
        )
        self.assertIn("corrected wording", self.rows()["NOT-1678"]["subject"])
        self.assertIn("subject mistyped", self.rows()["NOT-1678"]["history"])
        self.assertEqual(
            self.post(
                f"/pm-communications/{self.rows()['NOT-1678']['id']}/cancel",
                {"reason": ["recorded twice in the register"]},
            )[0],
            303,
        )
        self.assertEqual(self.store.pm_communication_counts(self.cid, None)["standing"], 3)
        self.assertEqual(
            self.post(
                f"/pm-communications/{self.rows()['NOT-1678']['id']}/restore",
                {"reason": ["it was the only record"]},
            )[0],
            303,
        )
        self.assertEqual(self.store.pm_communication_counts(self.cid, None)["standing"], 4)


if __name__ == "__main__":
    unittest.main()

"""Appointment of the Adjudicator register (SPD GCC 23.1-23.2).

Hand figures: ADJ-1566 initial, Letter of Acceptance 2027-01-05,
jointly appointed 2027-01-05. ADJ-1566B initial 2027-01-05,
request received by the Appointing Authority 2027-01-20, 14-day
deadline 2027-02-03, appointed by the authority 2027-02-06:
3 days late. ADJ-1566C replacement (resigned) 2027-03-01, request
received 2027-04-02, deadline 2027-04-16, no appointment: at
as-of 2027-04-20 the authority is 4 days past its 14 days.
ADJ-1566D replacement (died) 2027-05-01, nothing recorded:
awaiting appointment. Totals standing 4, jointly 1, by authority
1, awaiting appointment 2, awaiting authority 1, authority
overdue 1 at that as-of, appointed late 1.
"""

import unittest
from datetime import date

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Adjudicator1566Test(unittest.TestCase):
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
            "reference": ["ADJ-1566"],
            "occasion": ["initial"],
            "occasion_date": ["2027-01-05"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/adjudicator", form)

    def test_register_joint_authority_and_overdue(self):
        status, _, payload, _ = self.record()
        self.assertEqual(status, 303, payload.decode())
        # duplicate identity variant refused, nothing stored
        status, _, payload, _ = self.record(reference=[" adj\u2060-1566 "])
        self.assertEqual(status, 400)
        self.assertIn("ADJ-1566", payload.decode())
        self.assertEqual(len(self.store.list_adjudicator_appointments(self.cid)), 1)
        # blank occasion refused: explicit choice, no default
        status, _, _, _ = self.record(reference=["ADJ-X"], occasion=[""])
        self.assertEqual(status, 400)
        self.assertEqual(len(self.store.list_adjudicator_appointments(self.cid)), 1)

        self.assertEqual(self.record(reference=["ADJ-1566B"])[0], 303)
        self.assertEqual(
            self.record(
                reference=["ADJ-1566C"],
                occasion=["replacement_resigned"],
                occasion_date=["2027-03-01"],
            )[0],
            303,
        )
        self.assertEqual(
            self.record(
                reference=["ADJ-1566D"],
                occasion=["replacement_died"],
                occasion_date=["2027-05-01"],
            )[0],
            303,
        )
        rows = {r["reference"]: r for r in self.store.list_adjudicator_appointments(self.cid)}

        # jointly appointed at the Letter of Acceptance (GCC 23.1)
        status, _, payload, _ = self.post(
            f"/adjudicator/{rows['ADJ-1566']['id']}/appoint",
            {
                "adjudicator_name": ["Sara Nasser"],
                "appointed_by": ["jointly"],
                "appointed_date": ["2027-01-05"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        # appointment before the occasion date refused
        status, _, _, _ = self.post(
            f"/adjudicator/{rows['ADJ-1566D']['id']}/appoint",
            {
                "adjudicator_name": ["Early Name"],
                "appointed_by": ["jointly"],
                "appointed_date": ["2027-04-30"],
            },
        )
        self.assertEqual(status, 400)
        # authority appointment without a recorded request refused
        status, _, _, _ = self.post(
            f"/adjudicator/{rows['ADJ-1566B']['id']}/appoint",
            {
                "adjudicator_name": ["Omar Fathy"],
                "appointed_by": ["appointing_authority"],
                "appointed_date": ["2027-02-06"],
            },
        )
        self.assertEqual(status, 400)

        # request received 2027-01-20: 14-day deadline 2027-02-03
        status, _, payload, _ = self.post(
            f"/adjudicator/{rows['ADJ-1566B']['id']}/request",
            {
                "appointing_authority": ["Cairo Regional Centre"],
                "request_received_date": ["2027-01-20"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        # appointed 2027-02-06: 3 days after the deadline, named late
        status, _, payload, _ = self.post(
            f"/adjudicator/{rows['ADJ-1566B']['id']}/appoint",
            {
                "adjudicator_name": ["Omar Fathy"],
                "appointed_by": ["appointing_authority"],
                "appointed_date": ["2027-02-06"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        # a second appointment is refused until withdrawn with a reason
        status, _, payload, _ = self.post(
            f"/adjudicator/{rows['ADJ-1566B']['id']}/appoint",
            {
                "adjudicator_name": ["Other Name"],
                "appointed_by": ["jointly"],
                "appointed_date": ["2027-02-07"],
            },
        )
        self.assertEqual(status, 400)
        self.assertIn("Omar Fathy", payload.decode())

        # replacement: request received 2027-04-02, deadline 2027-04-16
        status, _, payload, _ = self.post(
            f"/adjudicator/{rows['ADJ-1566C']['id']}/request",
            {
                "appointing_authority": ["Cairo Regional Centre"],
                "request_received_date": ["2027-04-02"],
            },
        )
        self.assertEqual(status, 303, payload.decode())

        counts = self.store.adjudicator_counts(self.cid, date(2027, 4, 20))
        self.assertEqual(
            counts,
            {
                "standing": 4,
                "appointed_jointly": 1,
                "appointed_by_authority": 1,
                "awaiting_appointment": 2,
                "awaiting_authority": 1,
                "authority_overdue": 1,
                "appointed_late": 1,
            },
        )
        # without an as-of date the authority is not judged overdue
        counts = self.store.adjudicator_counts(self.cid, None)
        self.assertEqual(counts["authority_overdue"], 0)
        self.assertEqual(counts["appointed_late"], 1)

        status, _, payload, _ = self.get(f"/contracts/{self.cid}/adjudicator?as_of=2027-04-20")
        self.assertEqual(status, 200)
        body = payload.decode()
        self.assertIn("Sara Nasser", body)
        self.assertIn("3 day(s) late", body)
        self.assertIn("4 day(s) past", body)
        self.assertIn("awaiting appointment", body)

    def test_withdraw_correct_cancel_restore(self):
        self.assertEqual(self.record()[0], 303)
        aid = self.store.list_adjudicator_appointments(self.cid)[0]["id"]
        self.assertEqual(
            self.post(
                f"/adjudicator/{aid}/request",
                {
                    "appointing_authority": ["Cairo Regional Centre"],
                    "request_received_date": ["2027-01-20"],
                },
            )[0],
            303,
        )
        self.assertEqual(
            self.post(
                f"/adjudicator/{aid}/appoint",
                {
                    "adjudicator_name": ["Omar Fathy"],
                    "appointed_by": ["appointing_authority"],
                    "appointed_date": ["2027-02-01"],
                },
            )[0],
            303,
        )
        # withdraw needs a written reason; name/date stay in history
        status, _, _, _ = self.post(f"/adjudicator/{aid}/withdraw-appointment", {"reason": [""]})
        self.assertEqual(status, 400)
        status, _, payload, _ = self.post(
            f"/adjudicator/{aid}/withdraw-appointment",
            {"reason": ["appointment letter named the wrong person"]},
        )
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_adjudicator_appointment(aid)
        self.assertIsNone(row["adjudicator_name"])
        self.assertIn("Omar Fathy", row["history"])
        # withdraw the request too, then appoint jointly
        status, _, payload, _ = self.post(
            f"/adjudicator/{aid}/withdraw-request",
            {"reason": ["parties agreed after all"]},
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertIsNone(self.store.get_adjudicator_appointment(aid)["request_received_date"])
        self.assertEqual(
            self.post(
                f"/adjudicator/{aid}/appoint",
                {
                    "adjudicator_name": ["Sara Nasser"],
                    "appointed_by": ["jointly"],
                    "appointed_date": ["2027-02-10"],
                },
            )[0],
            303,
        )
        # correct the name with a reason
        status, _, payload, _ = self.post(
            f"/adjudicator/{aid}/correct",
            {"adjudicator_name": ["Sara A. Nasser"], "reason": ["full name on the letter"]},
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.get_adjudicator_appointment(aid)["adjudicator_name"], "Sara A. Nasser")
        # cancel drops it from the counts; restore brings it back
        self.assertEqual(self.post(f"/adjudicator/{aid}/cancel", {"reason": ["recorded twice"]})[0], 303)
        self.assertEqual(self.store.adjudicator_counts(self.cid, None)["standing"], 0)
        self.assertEqual(self.post(f"/adjudicator/{aid}/restore", {"reason": ["not a duplicate"]})[0], 303)
        self.assertEqual(self.store.adjudicator_counts(self.cid, None)["standing"], 1)

    def test_archived_contract_refuses(self):
        self.assertEqual(self.record()[0], 303)
        aid = self.store.list_adjudicator_appointments(self.cid)[0]["id"]
        self.store.set_archived(self.cid, True, "closed for the season")
        status, _, payload, _ = self.record(reference=["ADJ-1566Z"])
        self.assertEqual(status, 400)
        self.assertIn("archived", payload.decode().lower())
        status, _, payload, _ = self.post(
            f"/adjudicator/{aid}/appoint",
            {
                "adjudicator_name": ["Sara Nasser"],
                "appointed_by": ["jointly"],
                "appointed_date": ["2027-01-05"],
            },
        )
        self.assertEqual(status, 400)
        self.assertIsNone(self.store.get_adjudicator_appointment(aid)["adjudicator_name"])


if __name__ == "__main__":
    unittest.main()

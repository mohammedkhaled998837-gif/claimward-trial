"""Possession of the site register (SPD GCC 20.1).

Hand figures: SP-1516 "North yard" PCC 2027-01-10 given 2027-01-10
on time. SP-1516B "South block" PCC 2027-01-15 given 2027-01-22:
7 days late, a Compensation Event. SP-1516C "Access road" PCC
2027-02-01 not given: at as-of 2027-02-11, 10 days past its PCC
date, also a Compensation Event. Totals standing 3, given 2,
not given 1, given late 1, Compensation Events 2 at that as-of.
"""

import unittest
from datetime import date

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class SitePossession1516Test(unittest.TestCase):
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
            "reference": ["SP-1516"],
            "part": ["North yard"],
            "pcc_date": ["2027-01-10"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/site-possession", form)

    def test_register_given_late_and_compensation_events(self):
        status, _, payload, _ = self.record()
        self.assertEqual(status, 303, payload.decode())
        # duplicate identity variant refused, nothing stored
        status, _, payload, _ = self.record(reference=[" sp\u2060-1516 "])
        self.assertEqual(status, 400)
        self.assertIn("SP-1516", payload.decode())
        self.assertEqual(len(self.store.list_site_possessions(self.cid)), 1)
        # blank PCC date refused: read from the contract, never defaulted
        status, _, _, _ = self.record(reference=["SP-X"], pcc_date=[""])
        self.assertEqual(status, 400)
        self.assertEqual(len(self.store.list_site_possessions(self.cid)), 1)
        # blank part refused
        status, _, _, _ = self.record(reference=["SP-Y"], part=[""])
        self.assertEqual(status, 400)
        self.assertEqual(len(self.store.list_site_possessions(self.cid)), 1)

        self.assertEqual(
            self.record(reference=["SP-1516B"], part=["South block"], pcc_date=["2027-01-15"])[0],
            303,
        )
        self.assertEqual(
            self.record(reference=["SP-1516C"], part=["Access road"], pcc_date=["2027-02-01"])[0],
            303,
        )
        rows = {r["reference"]: r for r in self.store.list_site_possessions(self.cid)}
        # given on the PCC date: on time
        status, _, payload, _ = self.post(
            f"/site-possession/{rows['SP-1516']['id']}/given", {"given_date": ["2027-01-10"]}
        )
        self.assertEqual(status, 303, payload.decode())
        # given 7 days after the PCC date: late, Compensation Event
        status, _, payload, _ = self.post(
            f"/site-possession/{rows['SP-1516B']['id']}/given", {"given_date": ["2027-01-22"]}
        )
        self.assertEqual(status, 303, payload.decode())
        # a second given date is refused until withdrawn with a reason
        status, _, payload, _ = self.post(
            f"/site-possession/{rows['SP-1516B']['id']}/given", {"given_date": ["2027-01-23"]}
        )
        self.assertEqual(status, 400)
        self.assertIn("2027-01-22", payload.decode())

        counts = self.store.site_possession_counts(self.cid, date(2027, 2, 11))
        self.assertEqual(
            counts,
            {
                "standing": 3,
                "given": 2,
                "not_given": 1,
                "given_late": 1,
                "overdue_not_given": 1,
                "compensation_events": 2,
            },
        )
        # without an as-of date the not-given part is not judged overdue
        counts = self.store.site_possession_counts(self.cid, None)
        self.assertEqual(counts["overdue_not_given"], 0)
        self.assertEqual(counts["compensation_events"], 1)

        status, _, payload, _ = self.get(f"/contracts/{self.cid}/site-possession?as_of=2027-02-11")
        self.assertEqual(status, 200)
        body = payload.decode()
        self.assertIn("7 day(s) late", body)
        self.assertIn("Compensation Event", body)
        self.assertIn("10 day(s) past its PCC date", body)
        self.assertIn("on time", body)

    def test_withdraw_correct_cancel_restore(self):
        self.assertEqual(self.record()[0], 303)
        pid = self.store.list_site_possessions(self.cid)[0]["id"]
        self.assertEqual(self.post(f"/site-possession/{pid}/given", {"given_date": ["2027-01-12"]})[0], 303)
        # withdraw needs a written reason; the date stays in history
        status, _, _, _ = self.post(f"/site-possession/{pid}/withdraw-given", {"reason": [""]})
        self.assertEqual(status, 400)
        status, _, payload, _ = self.post(
            f"/site-possession/{pid}/withdraw-given", {"reason": ["handover note was for the wrong part"]}
        )
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_site_possession(pid)
        self.assertIsNone(row["given_date"])
        self.assertIn("2027-01-12", row["history"])
        # correct the part name with a reason
        status, _, payload, _ = self.post(
            f"/site-possession/{pid}/correct",
            {"part": ["North yard and laydown"], "reason": ["PCC wording"]},
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.get_site_possession(pid)["part"], "North yard and laydown")
        # cancel drops it from the counts; restore brings it back
        self.assertEqual(self.post(f"/site-possession/{pid}/cancel", {"reason": ["part removed by VO"]})[0], 303)
        self.assertEqual(self.store.site_possession_counts(self.cid, None)["standing"], 0)
        self.assertEqual(self.post(f"/site-possession/{pid}/restore", {"reason": ["VO withdrawn"]})[0], 303)
        self.assertEqual(self.store.site_possession_counts(self.cid, None)["standing"], 1)

    def test_archived_contract_refuses(self):
        self.assertEqual(self.record()[0], 303)
        pid = self.store.list_site_possessions(self.cid)[0]["id"]
        self.store.set_archived(self.cid, True, "closed for the season")
        status, _, payload, _ = self.record(reference=["SP-1516Z"], part=["Depot"])
        self.assertEqual(status, 400)
        self.assertIn("archived", payload.decode().lower())
        status, _, payload, _ = self.post(f"/site-possession/{pid}/given", {"given_date": ["2027-01-10"]})
        self.assertEqual(status, 400)
        self.assertIsNone(self.store.get_site_possession(pid)["given_date"])

"""Notification of Intention to Award register (Section X).

Hand figures: AN-1 successful/no_response, AN-2..AN-5
unsuccessful; debriefing 2, complaint 1, no_response 2,
standing 5. Cancel AN-5: 4/1/3/2/1/1, restore back.
Correct AN-3 debriefing->complaint: 5/1/4/1/2/2,
history keeps debriefing_requested.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class AwardNotifications2824Test(unittest.TestCase):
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
            "reference": ["AN-1"],
            "transmitted_on": ["2027-01-15"],
            "recipient_bidder": ["Alpha Builders"],
            "successful_bidder": ["Alpha Builders"],
            "transmission_method": ["email"],
            "recipient_standing": ["successful"],
            "unsuccessful_reason": [""],
            "response_kind": ["no_response"],
            "response_on": [""],
            "response_detail": [""],
            "no_response_basis": ["no debriefing or complaint received"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/award-notifications", form)

    def unsuccessful(self, reference, recipient, **over):
        base = {
            "reference": reference,
            "recipient_bidder": recipient,
            "recipient_standing": "unsuccessful",
            "unsuccessful_reason": "combined score below the successful Bidder",
        }
        base.update(over)
        return self.create(**base)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.unsuccessful(
                "AN-2",
                "Beta Works",
                response_kind="debriefing_requested",
                response_on="2027-01-18",
                response_detail="written debriefing request received",
                no_response_basis="",
            )[0],
            303,
        )
        self.assertEqual(
            self.unsuccessful(
                "AN-3",
                "Gamma Contracting",
                transmission_method="fax",
                response_kind="debriefing_requested",
                response_on="2027-01-19",
                response_detail="debriefing requested by fax",
                no_response_basis="",
            )[0],
            303,
        )
        self.assertEqual(
            self.unsuccessful(
                "AN-4",
                "Delta Construction",
                response_kind="complaint_submitted",
                response_on="2027-01-22",
                response_detail="procurement-related complaint challenging the award decision",
                no_response_basis="",
            )[0],
            303,
        )
        self.assertEqual(self.unsuccessful("AN-5", "Epsilon Group")[0], 303)

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/award-notifications")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.award_notifications_totals(self.cid)
        return (
            t["standing"],
            t["successful"],
            t["unsuccessful"],
            t["debriefing_requested"],
            t["complaint_submitted"],
            t["no_response"],
        )

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 1, 4, 2, 1, 2))
        body = self.page()
        self.assertIn("Notification of Intention to Award", body)
        self.assertIn("Standstill Period", body)
        rows = {r["reference"]: r for r in self.store.list_award_notifications(self.cid)}
        status, *_ = self.post(f"/award-notifications/{rows['AN-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 1, 3, 2, 1, 1))
        status, *_ = self.post(f"/award-notifications/{rows['AN-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/award-notifications/{rows['AN-3']['id']}/correct",
            {
                "recipient_bidder": ["Gamma Contracting"],
                "successful_bidder": ["Alpha Builders"],
                "transmission_method": ["fax"],
                "recipient_standing": ["unsuccessful"],
                "unsuccessful_reason": ["combined score below the successful Bidder"],
                "response_kind": ["complaint_submitted"],
                "response_on": ["2027-01-25"],
                "response_detail": ["complaint received before standstill ended"],
                "no_response_basis": [""],
                "reason": ["complaint followed the debriefing request"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 1, 4, 1, 2, 2))
        row = self.store.get_award_notifications(rows["AN-3"]["id"])
        self.assertIn("debriefing_requested", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "AN-9", "transmitted_on": ""},
            {"reference": "AN-9", "recipient_bidder": ""},
            {"reference": "AN-9", "successful_bidder": ""},
            {"reference": "AN-9", "transmission_method": ""},
            {"reference": "AN-9", "transmission_method": "assumed"},
            {"reference": "AN-9", "recipient_standing": ""},
            {"reference": "AN-9", "recipient_standing": "assumed"},
            {"reference": "AN-9", "unsuccessful_reason": "reason typed on successful"},
            {
                "reference": "AN-9",
                "recipient_standing": "unsuccessful",
                "unsuccessful_reason": "",
            },
            {"reference": "AN-9", "response_kind": ""},
            {"reference": "AN-9", "response_kind": "assumed"},
            {"reference": "AN-9", "response_on": "2027-01-20"},
            {"reference": "AN-9", "response_detail": "detail typed on no response"},
            {"reference": "AN-9", "no_response_basis": ""},
            {
                "reference": "AN-9",
                "response_kind": "debriefing_requested",
                "response_on": "",
                "response_detail": "request received",
                "no_response_basis": "",
            },
            {
                "reference": "AN-9",
                "response_kind": "complaint_submitted",
                "response_on": "2027-01-22",
                "response_detail": "",
                "no_response_basis": "",
            },
            {
                "reference": "AN-9",
                "response_kind": "complaint_submitted",
                "response_on": "2027-01-22",
                "response_detail": "complaint received",
                "no_response_basis": "basis typed on complaint",
            },
            {"reference": " an-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.award_notifications_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/award-notifications",
            {"reference": ["AN-1"]},
            None,
        )
        self.assertEqual(status, 403)

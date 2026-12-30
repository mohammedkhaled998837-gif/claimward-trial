"""Bid validity register (ITB 18).

Hand figures: BV-1..BV-5, standing 5, valid 4,
nonresponsive 1, not_requested 2, granted 2, refused 1.
Cancel BV-5: 4/3/1/2/1/1, restore back. Correct BV-3
refused->granted: granted 3, refused 0, history keeps
refused.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class BidValidity2841Test(unittest.TestCase):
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
            "reference": ["BV-1"],
            "recorded_on": ["2027-02-10"],
            "bidder": ["Bidder One"],
            "valid_until": ["2027-05-01"],
            "standing_kind": ["valid"],
            "valid_basis": ["valid until the date specified in the BDS"],
            "rejection_basis": [""],
            "extension_kind": ["not_requested"],
            "extension_detail": ["no extension requested"],
            "extended_until": [""],
            "security_standing": [""],
            "security_extended_until": [""],
            "no_security_basis": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/bid-validity", form)

    def granted(self, reference, **over):
        base = {
            "reference": reference,
            "extension_kind": "granted",
            "extension_detail": "written request granted without modifying the Bid",
            "extended_until": "2027-06-01",
            "security_standing": "security_extended",
            "security_extended_until": "2027-06-29",
            "no_security_basis": "",
        }
        base.update(over)
        return self.create(**base)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.granted("BV-2")[0], 303)
        self.assertEqual(
            self.create(
                reference="BV-3",
                extension_kind="refused",
                extension_detail="Bidder refused the written extension request",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="BV-4",
                standing_kind="nonresponsive",
                valid_basis="",
                rejection_basis="not valid until the BDS date; rejected as nonresponsive",
            )[0],
            303,
        )
        self.assertEqual(
            self.granted(
                "BV-5",
                security_standing="no_security_requested",
                security_extended_until="",
                no_security_basis="no Bid Security requested under ITB 19",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/bid-validity")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.bid_validity_totals(self.cid)
        return (
            t["standing"],
            t["valid"],
            t["nonresponsive"],
            t["not_requested"],
            t["granted"],
            t["refused"],
        )

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 4, 1, 2, 2, 1))
        body = self.page()
        self.assertIn("ITB 18", body)
        self.assertIn("without forfeiting", body)
        rows = {r["reference"]: r for r in self.store.list_bid_validity(self.cid)}
        status, *_ = self.post(f"/bid-validity/{rows['BV-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 3, 1, 2, 1, 1))
        status, *_ = self.post(f"/bid-validity/{rows['BV-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/bid-validity/{rows['BV-3']['id']}/correct",
            {
                "bidder": ["Bidder Three"],
                "valid_until": ["2027-05-01"],
                "standing_kind": ["valid"],
                "valid_basis": ["valid until the date specified in the BDS"],
                "rejection_basis": [""],
                "extension_kind": ["granted"],
                "extension_detail": ["written response granting extension received"],
                "extended_until": ["2027-06-01"],
                "security_standing": ["no_security_requested"],
                "security_extended_until": [""],
                "no_security_basis": ["no Bid Security requested under ITB 19"],
                "reason": ["written response filed late"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 4, 1, 2, 3, 0))
        row = self.store.get_bid_validity(rows["BV-3"]["id"])
        self.assertIn("refused", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "BV-9", "recorded_on": ""},
            {"reference": "BV-9", "bidder": ""},
            {"reference": "BV-9", "valid_until": ""},
            {"reference": "BV-9", "standing_kind": ""},
            {"reference": "BV-9", "standing_kind": "assumed"},
            {"reference": "BV-9", "valid_basis": ""},
            {"reference": "BV-9", "rejection_basis": "rejection typed on valid"},
            {
                "reference": "BV-9",
                "standing_kind": "nonresponsive",
                "rejection_basis": "not valid until BDS date",
            },
            {
                "reference": "BV-9",
                "standing_kind": "nonresponsive",
                "valid_basis": "",
                "rejection_basis": "",
            },
            {"reference": "BV-9", "extension_kind": ""},
            {"reference": "BV-9", "extension_kind": "assumed"},
            {"reference": "BV-9", "extension_detail": ""},
            {"reference": "BV-9", "extended_until": "2027-06-01"},
            {"reference": "BV-9", "security_standing": "security_extended"},
            {"reference": "BV-9", "extension_kind": "refused", "security_extended_until": "2027-06-29"},
            {"reference": " bv-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        granted_bad = [
            {"extended_until": ""},
            {"security_standing": ""},
            {"security_standing": "assumed"},
            {"security_extended_until": ""},
            {"no_security_basis": "basis typed on extended security"},
            {
                "security_standing": "no_security_requested",
                "no_security_basis": "",
            },
        ]
        for over in granted_bad:
            status, _, payload, _ = self.granted("BV-9", **over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.bid_validity_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/bid-validity",
            {"reference": ["BV-1"]},
            None,
        )
        self.assertEqual(status, 403)

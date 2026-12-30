"""Acceleration proposals register (SPD GCC 32.1-32.2).

Hand figures: AP-1 EGP 200000 accepted; AP-2 EGP 50000
not_yet; AP-3 EGP 30000 not_accepted; AP-4 USD 10000
accepted; AP-5 USD 4000 not_yet. Standing 5, accepted 2, not
accepted 1, not yet 2; EGP proposed 280000 incorporated
200000; USD proposed 14000 incorporated 10000. Cancel AP-4:
standing 4, accepted 1, USD proposed 4000 incorporated 0;
restore. Correct AP-2 to accepted: accepted 3, not yet 1,
EGP incorporated 250000, history keeps not_yet.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class AccelerationProposals2349Test(unittest.TestCase):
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
            "reference": ["AP-1"],
            "scope": ["second shift and extra crane to finish 30 days early"],
            "proposal_date": ["2027-02-01"],
            "priced_amount": ["200000"],
            "currency": ["EGP"],
            "target_date": ["2027-03-01"],
            "decision_state": ["accepted"],
            "decision_date": ["2027-02-10"],
            "decision_reference": ["EMP-ACC-4"],
            "variation_reference": ["VO-ACC-1"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/acceleration-proposals", form)

    def not_yet(self, **over):
        base = {
            "decision_state": "not_yet",
            "decision_date": "",
            "decision_reference": "",
            "variation_reference": "",
        }
        base.update(over)
        return self.create(**base)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.not_yet(reference="AP-2", priced_amount="50000")[0], 303)
        self.assertEqual(
            self.create(
                reference="AP-3",
                priced_amount="30000",
                decision_state="not_accepted",
                variation_reference="",
            )[0],
            303,
        )
        self.assertEqual(self.create(reference="AP-4", priced_amount="10000", currency="USD")[0], 303)
        self.assertEqual(self.not_yet(reference="AP-5", priced_amount="4000", currency="USD")[0], 303)

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/acceleration-proposals")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        totals = self.store.acceleration_proposals_totals(self.cid)
        self.assertEqual(
            (totals["standing"], totals["accepted"], totals["not_accepted"], totals["not_yet"]),
            (5, 2, 1, 2),
        )
        self.assertEqual(totals["proposed_by_currency"], {"EGP": Decimal("280000"), "USD": Decimal("14000")})
        self.assertEqual(totals["incorporated_by_currency"], {"EGP": Decimal("200000"), "USD": Decimal("10000")})
        body = self.page()
        self.assertIn("incorporated in the Contract Price", body)
        self.assertIn("GCC 32.2", body)
        rows = {r["reference"]: r for r in self.store.list_acceleration_proposals(self.cid)}
        status, *_ = self.post(f"/acceleration-proposals/{rows['AP-4']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        totals = self.store.acceleration_proposals_totals(self.cid)
        self.assertEqual((totals["standing"], totals["accepted"]), (4, 1))
        self.assertEqual(totals["proposed_by_currency"]["USD"], Decimal("4000"))
        self.assertNotIn("USD", totals["incorporated_by_currency"])
        status, *_ = self.post(f"/acceleration-proposals/{rows['AP-4']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/acceleration-proposals/{rows['AP-2']['id']}/correct",
            {
                "decision_state": ["accepted"],
                "decision_date": ["2027-03-05"],
                "decision_reference": ["EMP-ACC-9"],
                "variation_reference": ["VO-ACC-2"],
                "reason": ["employer accepted"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.acceleration_proposals_totals(self.cid)
        self.assertEqual((totals["accepted"], totals["not_yet"]), (3, 1))
        self.assertEqual(totals["incorporated_by_currency"]["EGP"], Decimal("250000"))
        row = self.store.get_acceleration_proposals(rows["AP-2"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "AP-9", "scope": ""},
            {"reference": "AP-9", "proposal_date": ""},
            {"reference": "AP-9", "priced_amount": ""},
            {"reference": "AP-9", "priced_amount": "0"},
            {"reference": "AP-9", "priced_amount": "-5"},
            {"reference": "AP-9", "priced_amount": "abc"},
            {"reference": "AP-9", "currency": ""},
            {"reference": "AP-9", "target_date": ""},
            {"reference": "AP-9", "target_date": "2027-01-01"},
            {"reference": "AP-9", "decision_state": ""},
            {"reference": "AP-9", "decision_date": ""},
            {"reference": "AP-9", "decision_date": "2027-01-01"},
            {"reference": "AP-9", "decision_reference": ""},
            {"reference": "AP-9", "variation_reference": ""},
            {"reference": " ap-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        status, _, payload, _ = self.not_yet(reference="AP-9", decision_date="2027-02-10")
        self.assertEqual(status, 400, payload.decode())
        status, _, payload, _ = self.create(reference="AP-9", decision_state="not_accepted", variation_reference="VO-X")
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.acceleration_proposals_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST", f"/contracts/{self.cid}/acceleration-proposals", {"reference": ["AP-1"]}, None
        )
        self.assertEqual(status, 403)
        self.assertEqual(self.store.acceleration_proposals_totals(self.cid)["standing"], 0)


if __name__ == "__main__":
    unittest.main()

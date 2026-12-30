"""Bond register: expiry and claim-deadline alerts across registers.

Hand calculation: as_of 2027-01-10, horizon 30 days.
Performance BG-P 66,000 EGP expiry 2027-01-25 (15 days left), claim
deadline 2027-02-24 (45) -> expiry due within horizon.
Advance AG-A 30,000 expiry 2026-12-31 (-10), claim 2027-01-05 (-5)
-> expired and claim deadline passed.
Retention RS-R guarantee 10,000, expiry entered 2027-03-01 (50),
claim 2027-01-20 (10) -> claim deadline due within horizon.
Standing total 106,000; expired 30,000; due within horizon 76,000.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Bonds2922Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        self.post(
            f"/contracts/{self.cid}/securities",
            {
                "reference": ["BG-P"],
                "kind": ["performance"],
                "form_kind": ["bank_guarantee"],
                "issuer": ["Bank P"],
                "amount": ["66000"],
                "currency": ["جنيه مصري EGP"],
                "issue_date": ["2026-12-20"],
                "expiry_date": ["2027-01-25"],
                "provided_date": ["2026-12-21"],
                "loa_deadline_date": ["2026-12-20"],
            },
        )
        self.post(
            f"/contracts/{self.cid}/advance-guarantees",
            {
                "reference": ["AG-A"],
                "bank": ["Bank A"],
                "amount": ["30000"],
                "issue_date": ["2026-12-01"],
                "expiry_date": ["2026-12-31"],
            },
        )
        self.post(
            f"/contracts/{self.cid}/retention-substitutions",
            {
                "reference": ["RS-R"],
                "retention_amount": ["10000"],
                "currency": ["جنيه مصري EGP"],
                "record_date": ["2026-12-15"],
                "substitution_state": ["substituted"],
                "guarantee_reference": ["BG-R"],
                "bank": ["Bank R"],
                "guarantee_amount": ["10000"],
                "guarantee_date": ["2026-12-16"],
            },
        )

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    def set_deadline(self, kind, bond_id, claim_deadline, expiry_date=""):
        return self.post(
            f"/contracts/{self.cid}/bonds/deadline",
            {
                "kind": [kind],
                "bond_id": [str(bond_id)],
                "claim_deadline": [claim_deadline],
                "expiry_date": [expiry_date],
                "reason": ["from the bond wording"],
            },
        )

    def test_alerts_hand_calculated(self):
        perf = self.store.list_securities(self.cid)[0]
        adv = self.store.list_advance_guarantees(self.cid)[0]
        ret = self.store.list_retention_substitutions(self.cid)[0]
        for kind, row, deadline, expiry in (
            ("performance", perf, "2027-02-24", ""),
            ("advance", adv, "2027-01-05", ""),
            ("retention", ret, "2027-01-20", "2027-03-01"),
        ):
            status, _, payload, _ = self.set_deadline(kind, row["id"], deadline, expiry)
            self.assertEqual(status, 303, payload.decode())

        status, _, payload, _ = self.get(f"/contracts/{self.cid}/bonds?as_of=2027-01-10&within_days=30")
        self.assertEqual(status, 200, payload.decode())
        body = payload.decode()
        for text in ("BG-P", "AG-A", "BG-R", "106,000", "30,000", "76,000"):
            self.assertIn(text, body)
        self.assertIn("15", body)  # BG-P days to expiry
        self.assertIn("expired", body.lower())
        self.assertIn("claim deadline passed", body.lower())

        status, _, payload, _ = self.get(f"/contracts/{self.cid}/bonds.csv?as_of=2027-01-10&within_days=30")
        self.assertEqual(status, 200, payload.decode())
        csv_text = payload.decode()
        self.assertIn("BG-P,performance", csv_text)
        self.assertIn("66000", csv_text)
        self.assertIn("2027-02-24", csv_text)

    def test_no_default_horizon_and_deadline_needs_reason(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/bonds.csv")
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("as_of", payload.decode())
        perf = self.store.list_securities(self.cid)[0]
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/bonds/deadline",
            {"kind": ["performance"], "bond_id": [str(perf["id"])], "claim_deadline": ["2027-02-24"]},
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("reason", payload.decode().lower())

    def test_huge_bond_id_refused_by_name(self):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/bonds/deadline",
            {
                "kind": ["performance"],
                "bond_id": ["9" * 25],
                "claim_deadline": ["2027-02-24"],
                "reason": ["from wording"],
            },
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("bond_id", payload.decode())


if __name__ == "__main__":
    unittest.main()

"""Bid security / bid-securing declaration register (ITB 19).

Hand figures: BS-1 declaration held, BS-2 security
guarantee returned, BS-3 security letter of credit
forfeited (withdrawn), BS-4 security check held, BS-5
security other-BDS returned: standing 5, declaration 1,
security 4, held 2, returned 2, forfeited 1. Cancel
BS-5: 4/1/3/2/1/1, restore back. Correct BS-4 held to
returned: held 1, returned 3, forfeited 1, history
keeps held.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

SECURITY = {
    "instrument": "bid_security",
    "form_basis": "",
    "security_form": "unconditional_guarantee",
    "amount": "250000.00",
    "currency": "EGP",
    "issuer": "Example Bank",
    "valid_until": "2027-05-28",
}


class BidSecurities2832Test(unittest.TestCase):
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
            "reference": ["BS-1"],
            "bidder": ["Bidder One JV"],
            "furnished_on": ["2027-02-10"],
            "instrument": ["bid_securing_declaration"],
            "form_basis": ["Section IV Bid-Securing Declaration form"],
            "security_form": [""],
            "amount": [""],
            "currency": [""],
            "issuer": [""],
            "valid_until": [""],
            "outcome": ["held"],
            "held_basis": ["furnished with Technical Part"],
            "returned_on": [""],
            "return_basis": [""],
            "forfeit_ground": [""],
            "forfeit_detail": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/bid-securities", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="BS-2",
                bidder="Bidder Two",
                outcome="returned",
                held_basis="",
                returned_on="2027-03-15",
                return_basis="signed Contract and furnished Performance Security",
                **SECURITY,
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="BS-3",
                bidder="Bidder Three",
                outcome="forfeited",
                held_basis="",
                forfeit_ground="withdrawn_before_validity_expiry",
                forfeit_detail="withdrew Bid before validity expiry",
                **{**SECURITY, "security_form": "irrevocable_letter_of_credit"},
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="BS-4",
                bidder="Bidder Four",
                **{**SECURITY, "security_form": "cashiers_or_certified_check"},
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="BS-5",
                bidder="Bidder Five",
                outcome="returned",
                held_basis="",
                returned_on="2027-03-16",
                return_basis="signed Contract and furnished Performance and ES Security",
                **{**SECURITY, "security_form": "other_bds_security"},
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/bid-securities")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.bid_securities_totals(self.cid)
        return (
            t["standing"],
            t["declaration"],
            t["security"],
            t["held"],
            t["returned"],
            t["forfeited"],
        )

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 1, 4, 2, 2, 1))
        body = self.page()
        self.assertIn("ITB 19", body)
        rows = {r["reference"]: r for r in self.store.list_bid_securities(self.cid)}
        self.assertEqual(rows["BS-2"]["amount"], "250000.00")
        status, *_ = self.post(f"/bid-securities/{rows['BS-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 1, 3, 2, 1, 1))
        status, *_ = self.post(f"/bid-securities/{rows['BS-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        correct = {
            "bidder": ["Bidder Four"],
            "outcome": ["returned"],
            "held_basis": [""],
            "returned_on": ["2027-03-20"],
            "return_basis": ["signed Contract and furnished Performance Security"],
            "forfeit_ground": [""],
            "forfeit_detail": [""],
            "reason": ["security returned after signing"],
        }
        correct.update({k: [v] for k, v in {**SECURITY, "security_form": "cashiers_or_certified_check"}.items()})
        status, _, payload, _ = self.post(f"/bid-securities/{rows['BS-4']['id']}/correct", correct)
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 1, 4, 1, 3, 1))
        row = self.store.get_bid_securities(rows["BS-4"]["id"])
        self.assertIn("held", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "BS-9", "bidder": ""},
            {"reference": "BS-9", "furnished_on": ""},
            {"reference": "BS-9", "instrument": ""},
            {"reference": "BS-9", "instrument": "assumed"},
            {"reference": "BS-9", "form_basis": ""},
            {"reference": "BS-9", "amount": "100"},
            {"reference": "BS-9", "security_form": "unconditional_guarantee"},
            {"reference": "BS-9", "outcome": ""},
            {"reference": "BS-9", "outcome": "assumed"},
            {"reference": "BS-9", "held_basis": ""},
            {"reference": "BS-9", "returned_on": "2027-03-15"},
            {
                "reference": "BS-9",
                "outcome": "forfeited",
                "held_basis": "",
                "forfeit_ground": "failed_to_sign",
                "forfeit_detail": "declaration cannot be forfeited",
            },
            {"reference": "BS-9", **SECURITY, "security_form": ""},
            {"reference": "BS-9", **SECURITY, "security_form": "assumed"},
            {"reference": "BS-9", **SECURITY, "amount": ""},
            {"reference": "BS-9", **SECURITY, "amount": "0"},
            {"reference": "BS-9", **SECURITY, "amount": "-5"},
            {"reference": "BS-9", **SECURITY, "amount": "lots"},
            {"reference": "BS-9", **SECURITY, "currency": ""},
            {"reference": "BS-9", **SECURITY, "issuer": ""},
            {"reference": "BS-9", **SECURITY, "valid_until": ""},
            {"reference": "BS-9", **SECURITY, "form_basis": "typed on security"},
            {
                "reference": "BS-9",
                "outcome": "returned",
                "held_basis": "",
                "return_basis": "returned",
                **SECURITY,
            },
            {
                "reference": "BS-9",
                "outcome": "forfeited",
                "held_basis": "",
                "forfeit_ground": "",
                "forfeit_detail": "x",
                **SECURITY,
            },
            {"reference": " bs-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.bid_securities_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/bid-securities",
            {"reference": ["BS-1"]},
            None,
        )
        self.assertEqual(status, 403)

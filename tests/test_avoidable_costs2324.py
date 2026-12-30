"""Avoidable costs register (SPD GCC 42.5).

Hand figures: AC-1 EGP 100000 not_given avoidable 30000; AC-2
EGP 50000 given unavoidable; AC-3 USD 4000 not_given not_yet;
AC-4 EGP 20000 not_given avoidable 20000; AC-5 USD 1000 given
not_yet. Standing 5, given 2, not given 3, avoidable 2,
unavoidable 1, not yet 2; EGP claimed 170000 avoidable 50000
remainder 120000; USD claimed 5000 avoidable 0 remainder 5000.
Cancel AC-4: standing 4, avoidable 1, EGP claimed 150000
avoidable 30000; restore. Correct AC-3 to avoidable 1500:
avoidable 3, not yet 1, USD avoidable 1500 remainder 3500,
history keeps not_yet.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class AvoidableCosts2324Test(unittest.TestCase):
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
            "reference": ["AC-1"],
            "variation_cost": ["VO-7 dewatering standby"],
            "claimed_amount": ["100000"],
            "currency": ["EGP"],
            "claim_date": ["2027-02-01"],
            "warning_state": ["not_given"],
            "warning_date": [""],
            "warning_reference": [""],
            "assessment_state": ["avoidable"],
            "avoidable_amount": ["30000"],
            "assessment_date": ["2027-02-10"],
            "assessment_reference": ["PM-DEC-11"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/avoidable-costs", form)

    def given(self, **over):
        base = {"warning_state": "given", "warning_date": "2027-01-15", "warning_reference": "EW-3"}
        base.update(over)
        return self.create(**base)

    def not_yet(self, **over):
        base = {
            "assessment_state": "not_yet",
            "avoidable_amount": "",
            "assessment_date": "",
            "assessment_reference": "",
        }
        base.update(over)
        return self.create(**base)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.given(
                reference="AC-2",
                claimed_amount="50000",
                assessment_state="unavoidable",
                avoidable_amount="",
            )[0],
            303,
        )
        self.assertEqual(self.not_yet(reference="AC-3", claimed_amount="4000", currency="USD")[0], 303)
        self.assertEqual(self.create(reference="AC-4", claimed_amount="20000", avoidable_amount="20000")[0], 303)
        self.assertEqual(
            self.given(
                reference="AC-5",
                claimed_amount="1000",
                currency="USD",
                assessment_state="not_yet",
                avoidable_amount="",
                assessment_date="",
                assessment_reference="",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/avoidable-costs")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        totals = self.store.avoidable_costs_totals(self.cid)
        self.assertEqual(
            (
                totals["standing"],
                totals["given"],
                totals["not_given"],
                totals["avoidable"],
                totals["unavoidable"],
                totals["not_yet"],
            ),
            (5, 2, 3, 2, 1, 2),
        )
        self.assertEqual(totals["claimed_by_currency"], {"EGP": Decimal("170000"), "USD": Decimal("5000")})
        self.assertEqual(totals["avoidable_by_currency"], {"EGP": Decimal("50000")})
        self.assertEqual(totals["remainder_by_currency"], {"EGP": Decimal("120000"), "USD": Decimal("5000")})
        body = self.page()
        self.assertIn("not entitled", body)
        self.assertIn("GCC 42.5", body)
        rows = {r["reference"]: r for r in self.store.list_avoidable_costs(self.cid)}
        status, *_ = self.post(f"/avoidable-costs/{rows['AC-4']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        totals = self.store.avoidable_costs_totals(self.cid)
        self.assertEqual((totals["standing"], totals["avoidable"]), (4, 1))
        self.assertEqual(totals["claimed_by_currency"]["EGP"], Decimal("150000"))
        self.assertEqual(totals["avoidable_by_currency"]["EGP"], Decimal("30000"))
        status, *_ = self.post(f"/avoidable-costs/{rows['AC-4']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/avoidable-costs/{rows['AC-3']['id']}/correct",
            {
                "warning_state": ["not_given"],
                "warning_date": [""],
                "warning_reference": [""],
                "assessment_state": ["avoidable"],
                "avoidable_amount": ["1500"],
                "assessment_date": ["2027-03-05"],
                "assessment_reference": ["PM-DEC-19"],
                "reason": ["assessment issued"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.avoidable_costs_totals(self.cid)
        self.assertEqual((totals["avoidable"], totals["not_yet"]), (3, 1))
        self.assertEqual(totals["avoidable_by_currency"]["USD"], Decimal("1500"))
        self.assertEqual(totals["remainder_by_currency"]["USD"], Decimal("3500"))
        row = self.store.get_avoidable_costs(rows["AC-3"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "AC-9", "variation_cost": ""},
            {"reference": "AC-9", "claimed_amount": ""},
            {"reference": "AC-9", "claimed_amount": "0"},
            {"reference": "AC-9", "claimed_amount": "-5"},
            {"reference": "AC-9", "claimed_amount": "abc"},
            {"reference": "AC-9", "currency": ""},
            {"reference": "AC-9", "claim_date": ""},
            {"reference": "AC-9", "warning_state": ""},
            {"reference": "AC-9", "warning_date": "2027-01-15"},
            {"reference": "AC-9", "assessment_state": ""},
            {"reference": "AC-9", "avoidable_amount": ""},
            {"reference": "AC-9", "avoidable_amount": "0"},
            {"reference": "AC-9", "avoidable_amount": "100001"},
            {"reference": "AC-9", "assessment_date": ""},
            {"reference": "AC-9", "assessment_date": "2027-01-01"},
            {"reference": "AC-9", "assessment_reference": ""},
            {"reference": " ac-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        # given without a warning reference, and not_yet carrying
        # an amount, are refused too
        status, _, payload, _ = self.given(reference="AC-9", warning_reference="")
        self.assertEqual(status, 400, payload.decode())
        status, _, payload, _ = self.not_yet(reference="AC-9", avoidable_amount="10")
        self.assertEqual(status, 400, payload.decode())
        status, _, payload, _ = self.create(reference="AC-9", assessment_state="unavoidable", avoidable_amount="10")
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.avoidable_costs_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle("POST", f"/contracts/{self.cid}/avoidable-costs", {"reference": ["AC-1"]}, None)
        self.assertEqual(status, 403)
        self.assertEqual(self.store.avoidable_costs_totals(self.cid)["standing"], 0)


if __name__ == "__main__":
    unittest.main()

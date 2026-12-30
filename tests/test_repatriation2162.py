"""Repatriation register (SPD GCC 9.4.4).

Hand figures: RP-1 departed contractor 12000 EGP maintenance
provided; RP-2 awaiting not-yet maintenance not provided; RP-3
departed employer-on-default 4500.50 EGP recoverable; RP-4
awaiting employer-on-default 900 USD recoverable; RP-5 awaiting
contractor no cost. Standing 5, departed 2, awaiting 3,
contractor 2, employer 2, not yet 1, maintenance missing 1;
recoverable EGP 4500.50, USD 900. Cancel RP-2 -> standing 4,
awaiting 2, missing 0; restore -> back. Correct RP-2 contractor
departed 2027-03-18 maintenance provided 8000 EGP -> departed 3,
awaiting 2, contractor 3, missing 0.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Repatriation2162Test(unittest.TestCase):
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

    def create(self, **over):
        form = {
            "reference": ["RP-1"],
            "person_name": ["Worker One"],
            "home_country": ["Country A"],
            "cessation_date": ["2027-03-01"],
            "programmed_departure_date": ["2027-03-10"],
            "provider": ["contractor"],
            "transport_means": ["flight ticket to capital"],
            "maintenance": ["provided"],
            "maintenance_description": ["lodging and meals until departure"],
            "departure_state": ["departed"],
            "departure_date": ["2027-03-09"],
            "cost_amount": ["12000"],
            "cost_currency": ["EGP"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/repatriation", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/repatriation/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def build(self):
        rows = (
            {},
            {
                "reference": ["RP-2"],
                "person_name": ["Worker Two"],
                "cessation_date": ["2027-03-05"],
                "programmed_departure_date": ["2027-03-20"],
                "provider": ["not_yet"],
                "transport_means": [""],
                "maintenance": ["not_provided"],
                "maintenance_description": [""],
                "departure_state": ["awaiting"],
                "departure_date": [""],
                "cost_amount": [""],
                "cost_currency": [""],
            },
            {
                "reference": ["RP-3"],
                "person_name": ["Worker Three"],
                "cessation_date": ["2027-03-02"],
                "programmed_departure_date": ["2027-03-15"],
                "provider": ["employer_on_default"],
                "transport_means": ["bus and flight arranged by employer"],
                "departure_date": ["2027-03-15"],
                "cost_amount": ["4500.50"],
            },
            {
                "reference": ["RP-4"],
                "person_name": ["Worker Four"],
                "cessation_date": ["2027-03-08"],
                "programmed_departure_date": ["2027-03-25"],
                "provider": ["employer_on_default"],
                "transport_means": ["flight arranged by employer"],
                "departure_state": ["awaiting"],
                "departure_date": [""],
                "cost_amount": ["900"],
                "cost_currency": ["USD"],
            },
            {
                "reference": ["RP-5"],
                "person_name": ["Worker Five"],
                "cessation_date": ["2027-03-10"],
                "programmed_departure_date": ["2027-03-12"],
                "transport_means": ["train then flight"],
                "departure_state": ["awaiting"],
                "departure_date": [""],
                "cost_amount": [""],
                "cost_currency": [""],
            },
        )
        for row in rows:
            status, _, payload, _ = self.create(**row)
            self.assertEqual(status, 303, payload.decode())

    def totals(self):
        return self.store.repatriation_totals(self.cid)

    def test_totals_cancel_restore_correct(self):
        self.build()
        totals = self.totals()
        self.assertEqual(totals["standing"], 5)
        self.assertEqual(totals["departed"], 2)
        self.assertEqual(totals["awaiting_departure"], 3)
        self.assertEqual(totals["contractor"], 2)
        self.assertEqual(totals["employer_on_default"], 2)
        self.assertEqual(totals["not_yet"], 1)
        self.assertEqual(totals["maintenance_missing"], 1)
        self.assertEqual(
            totals["recoverable_by_currency"],
            {"EGP": Decimal("4500.50"), "USD": Decimal("900")},
        )
        rows = {r["reference"]: r for r in self.store.list_repatriation(self.cid)}
        status, _, payload, _ = self.act(rows["RP-2"]["id"], "cancel", reason="entered twice")
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual((totals["standing"], totals["awaiting_departure"]), (4, 2))
        self.assertEqual(totals["maintenance_missing"], 0)
        status, _, payload, _ = self.act(rows["RP-2"]["id"], "restore", reason="not a duplicate")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals()["standing"], 5)
        status, _, payload, _ = self.act(
            rows["RP-2"]["id"],
            "correct",
            provider="contractor",
            transport_means="flight ticket issued",
            maintenance="provided",
            maintenance_description="lodging and meals",
            departure_state="departed",
            departure_date="2027-03-18",
            cost_amount="8000",
            cost_currency="EGP",
            reason="contractor provided transport and maintenance",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual((totals["departed"], totals["awaiting_departure"]), (3, 2))
        self.assertEqual((totals["contractor"], totals["maintenance_missing"]), (3, 0))
        row = self.store.get_repatriation(rows["RP-2"]["id"])
        self.assertIn("not_yet", row["history"])
        self.assertIn("not_provided", row["history"])

    def test_refusals_store_nothing(self):
        self.build()
        bad = (
            {"reference": ["RP-9"], "programmed_departure_date": ["2027-02-28"]},
            {"reference": ["RP-9"], "departure_date": [""]},
            {
                "reference": ["RP-9"],
                "departure_state": ["awaiting"],
            },
            {
                "reference": ["RP-9"],
                "provider": ["employer_on_default"],
                "cost_amount": [""],
                "cost_currency": [""],
            },
            {"reference": ["RP-9"], "cost_currency": [""]},
            {"reference": ["RP-9"], "cost_amount": ["-5"]},
            {"reference": [" rp-1 "]},
            {"reference": ["RP-9"], "home_country": [""]},
            {"reference": ["RP-9"], "provider": [""]},
            {"reference": ["RP-9"], "maintenance_description": [""]},
            {"reference": ["RP-9"], "departure_date": ["2027-02-27"]},
            {
                "reference": ["RP-9"],
                "provider": ["not_yet"],
            },
        )
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.totals()["standing"], 5)

    def test_page_names_clause_and_recoverable(self):
        self.build()
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/repatriation", {}, None)
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("GCC 9.4.4", text)
        self.assertIn("4500.5 EGP recoverable", text)
        self.assertIn("recoverable", text)


if __name__ == "__main__":
    unittest.main()

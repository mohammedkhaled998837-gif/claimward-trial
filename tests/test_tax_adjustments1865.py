"""Tax adjustment register (SPD GCC 47.1).

Hand figures: bid submission 2027-01-15, window start
2026-12-18 (28 days before). TAX-1865 tax changed
2027-02-10 +15000.00 EGP eligible. TAX-1865B duty changed
2026-12-01 before window excluded. TAX-1865C other levy
-2500.50 EGP already reflected excluded. TAX-1865D tax
+300 USD GCC 49 result excluded. TAX-1865E tax changed
2028-01-10 after last Completion certificate 2027-12-31
excluded. Totals standing 5 eligible 1 excluded 4
adjusted 0 awaiting_adjustment 1 EGP eligible 15000.00.
Adjusting TAX-1865: adjusted 1 awaiting 0.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class TaxAdjustments1865Test(unittest.TestCase):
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
            "reference": ["TAX-1865"],
            "levy_kind": ["tax"],
            "change_date": ["2027-02-10"],
            "bid_submission_date": ["2027-01-15"],
            "last_completion_certificate_date": [""],
            "amount_change": ["15000.00"],
            "currency": ["EGP"],
            "already_reflected": ["no"],
            "price_adjustment_result": ["no"],
            "description": ["income tax rate raised by decree"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/tax-adjustments", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/tax-adjustments/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def build(self):
        for over in (
            {},
            {
                "reference": ["TAX-1865B"],
                "levy_kind": ["duty"],
                "change_date": ["2026-12-01"],
                "amount_change": ["4000"],
                "description": ["customs duty changed before window"],
            },
            {
                "reference": ["TAX-1865C"],
                "levy_kind": ["other_levy"],
                "change_date": ["2027-03-01"],
                "amount_change": ["-2500.50"],
                "already_reflected": ["yes"],
                "description": ["levy cut already in contract price"],
            },
            {
                "reference": ["TAX-1865D"],
                "change_date": ["2027-04-01"],
                "amount_change": ["300"],
                "currency": ["USD"],
                "price_adjustment_result": ["yes"],
                "description": ["change is a GCC 49 result"],
            },
            {
                "reference": ["TAX-1865E"],
                "change_date": ["2028-01-10"],
                "last_completion_certificate_date": ["2027-12-31"],
                "amount_change": ["1000"],
                "description": ["tax changed after last completion certificate"],
            },
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())

    def test_hand_figures_and_adjustment(self):
        self.build()
        totals = self.store.tax_adjustment_totals(self.cid)
        self.assertEqual(totals["standing"], 5)
        self.assertEqual(totals["eligible"], 1)
        self.assertEqual(totals["excluded"], 4)
        self.assertEqual(totals["adjusted"], 0)
        self.assertEqual(totals["awaiting_adjustment"], 1)
        self.assertEqual(totals["currencies"]["EGP"]["eligible"], "15000.00")
        self.assertNotIn("USD", totals["currencies"])
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/tax-adjustments")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("2026-12-18", text)
        self.assertIn("GCC 47.1", text)
        rows = self.store.list_tax_adjustments(self.cid)
        first = [r for r in rows if r["reference"] == "TAX-1865"][0]
        # adjusting an excluded entry is refused named
        excluded = [r for r in rows if r["reference"] == "TAX-1865B"][0]
        status, _, payload, _ = self.act(
            excluded["id"],
            "adjust",
            adjusted_date="2027-02-20",
            adjustment_reference="ADJ-X",
        )
        self.assertEqual(status, 400)
        self.assertIn("GCC 47.1", payload.decode())
        self.assertEqual(self.store.tax_adjustment_totals(self.cid)["adjusted"], 0)
        # adjust the eligible one
        status, _, payload, _ = self.act(
            first["id"],
            "adjust",
            adjusted_date="2027-02-20",
            adjustment_reference="ADJ-1865",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.tax_adjustment_totals(self.cid)
        self.assertEqual(totals["adjusted"], 1)
        self.assertEqual(totals["awaiting_adjustment"], 0)
        self.assertEqual(totals["currencies"]["EGP"]["adjusted"], "15000.00")
        # not twice
        status, _, payload, _ = self.act(
            first["id"],
            "adjust",
            adjusted_date="2027-02-21",
            adjustment_reference="ADJ-2",
        )
        self.assertEqual(status, 400)
        # withdraw restores awaiting
        status, _, payload, _ = self.act(first["id"], "withdraw-adjustment", reason="certificate recalled")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.tax_adjustment_totals(self.cid)["awaiting_adjustment"], 1)

    def test_refusals_store_nothing(self):
        self.build()
        for over in (
            {"reference": ["tax-1865\u2060"]},
            {"reference": ["TAX-NEW"], "levy_kind": [""]},
            {"reference": ["TAX-NEW"], "already_reflected": [""]},
            {"reference": ["TAX-NEW"], "price_adjustment_result": [""]},
            {"reference": ["TAX-NEW"], "amount_change": [""]},
            {"reference": ["TAX-NEW"], "amount_change": ["0"]},
            {"reference": ["TAX-NEW"], "currency": [""]},
            {"reference": ["TAX-NEW"], "change_date": [""]},
            {"reference": ["TAX-NEW"], "bid_submission_date": [""]},
            {"reference": ["TAX-NEW"], "description": [""]},
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.tax_adjustment_totals(self.cid)["standing"], 5)

    def test_cancel_restore_and_correct(self):
        self.build()
        row = [r for r in self.store.list_tax_adjustments(self.cid) if r["reference"] == "TAX-1865"][0]
        status, _, payload, _ = self.act(
            row["id"],
            "correct",
            amount_change="15500.25",
            currency="EGP",
            description="decree amount corrected",
            reason="official gazette figure",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.tax_adjustment_totals(self.cid)
        self.assertEqual(totals["currencies"]["EGP"]["eligible"], "15500.25")
        status, _, payload, _ = self.act(row["id"], "cancel", reason="entered twice")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.tax_adjustment_totals(self.cid)
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(totals["eligible"], 0)
        status, _, payload, _ = self.act(row["id"], "restore", reason="not a duplicate")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.tax_adjustment_totals(self.cid)["eligible"], 1)


if __name__ == "__main__":
    unittest.main()

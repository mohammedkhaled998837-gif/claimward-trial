"""Local labor allocation register (SPD GCC 9.4.1).

Hand figures: LL-1 EGP Jan total 1000000 local 350000 PCC 30 ->
share 35% meets, headcounts 10/20/30. LL-2 EGP Feb total
1000000 local 250000 PCC 30 -> share 25% below, shortfall
50000. LL-3 USD Mar total 200000 local 80000 PCC 35 -> share
40% meets. Cumulative EGP 2000000/600000 = 30% meets exactly,
periods meeting 2 below 1 (USD separate). Cancel LL-2:
cumulative EGP 1000000/350000 = 35%; restore. Correct LL-2
local 250000 -> 300000: share 30% meets, cumulative local
650000 share 32.5%, history keeps 250000.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class LocalLaborTest(unittest.TestCase):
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
            "reference": ["LL-1"],
            "period_start": ["2027-01-01"],
            "period_end": ["2027-01-31"],
            "currency": ["EGP"],
            "total_labor_cost": ["1000000"],
            "local_labor_cost": ["350000"],
            "pcc_percent": ["30"],
            "skilled": ["10"],
            "semi_skilled": ["20"],
            "unskilled": ["30"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/local-labor", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/local-labor/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def seed(self):
        rows = [
            {},
            {
                "reference": ["LL-2"],
                "period_start": ["2027-02-01"],
                "period_end": ["2027-02-28"],
                "local_labor_cost": ["250000"],
                "skilled": ["5"],
                "semi_skilled": ["10"],
                "unskilled": ["15"],
            },
            {
                "reference": ["LL-3"],
                "period_start": ["2027-03-01"],
                "period_end": ["2027-03-31"],
                "currency": ["USD"],
                "total_labor_cost": ["200000"],
                "local_labor_cost": ["80000"],
                "pcc_percent": ["35"],
                "skilled": ["2"],
                "semi_skilled": ["3"],
                "unskilled": ["4"],
            },
        ]
        for row in rows:
            status, _, payload, _ = self.create(**row)
            self.assertEqual(status, 303, payload.decode())

    def test_hand_figures(self):
        self.seed()
        totals = self.store.local_labor_totals(self.cid)
        self.assertEqual(totals["standing"], 3)
        self.assertEqual((totals["meeting"], totals["below"]), (2, 1))
        egp = totals["by_currency"]["EGP"]
        self.assertEqual(egp["total"], Decimal("2000000"))
        self.assertEqual(egp["local"], Decimal("600000"))
        self.assertEqual(egp["share"], Decimal("30"))
        usd = totals["by_currency"]["USD"]
        self.assertEqual(usd["total"], Decimal("200000"))
        self.assertEqual(usd["local"], Decimal("80000"))
        self.assertEqual(usd["share"], Decimal("40"))
        self.assertEqual(
            (totals["skilled"], totals["semi_skilled"], totals["unskilled"]),
            (17, 33, 49),
        )
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/local-labor")
        self.assertEqual(status, 200)
        body = payload.decode()
        self.assertIn("GCC 9.4.1", body)
        self.assertIn("35", body)
        self.assertIn("50000", body)

    def test_cancel_restore_and_correct(self):
        self.seed()
        rows = self.store.list_local_labor(self.cid)
        ll2 = next(r for r in rows if r["reference"] == "LL-2")
        status, _, payload, _ = self.act(ll2["id"], "cancel", reason="recorded twice")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.local_labor_totals(self.cid)
        self.assertEqual((totals["standing"], totals["below"]), (2, 0))
        self.assertEqual(totals["by_currency"]["EGP"]["share"], Decimal("35"))
        status, _, payload, _ = self.act(ll2["id"], "restore", reason="record was right")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.local_labor_totals(self.cid)
        self.assertEqual((totals["standing"], totals["below"]), (3, 1))
        status, _, payload, _ = self.act(
            ll2["id"],
            "correct",
            total_labor_cost="1000000",
            local_labor_cost="300000",
            pcc_percent="30",
            skilled="5",
            semi_skilled="10",
            unskilled="15",
            reason="payroll recount",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.local_labor_totals(self.cid)
        self.assertEqual((totals["meeting"], totals["below"]), (3, 0))
        self.assertEqual(totals["by_currency"]["EGP"]["local"], Decimal("650000"))
        self.assertEqual(totals["by_currency"]["EGP"]["share"], Decimal("32.5"))
        history = self.store.get_local_labor(ll2["id"])["history"]
        self.assertIn("250000", history)

    def test_refusals_store_nothing(self):
        self.seed()
        bad = [
            {"reference": ["LL-1\u2060"]},
            {
                "reference": ["LL-4"],
                "period_start": ["2027-04-01"],
                "period_end": ["2027-04-30"],
                "pcc_percent": ["25"],
            },
            {
                "reference": ["LL-4"],
                "period_start": ["2027-04-01"],
                "period_end": ["2027-04-30"],
                "pcc_percent": ["101"],
            },
            {"reference": ["LL-4"], "period_start": ["2027-04-01"], "period_end": ["2027-04-30"], "pcc_percent": [""]},
            {
                "reference": ["LL-4"],
                "period_start": ["2027-04-01"],
                "period_end": ["2027-04-30"],
                "local_labor_cost": ["1000001"],
            },
            {
                "reference": ["LL-4"],
                "period_start": ["2027-04-01"],
                "period_end": ["2027-04-30"],
                "total_labor_cost": ["0"],
            },
            {
                "reference": ["LL-4"],
                "period_start": ["2027-04-01"],
                "period_end": ["2027-04-30"],
                "local_labor_cost": ["-1"],
            },
            {"reference": ["LL-4"], "period_start": ["2027-04-30"], "period_end": ["2027-04-01"]},
            {"reference": ["LL-4"], "period_start": ["2027-01-15"], "period_end": ["2027-02-15"]},
            {"reference": ["LL-4"], "period_start": ["2027-04-01"], "period_end": ["2027-04-30"], "currency": [""]},
            {"reference": ["LL-4"], "period_start": ["2027-04-01"], "period_end": ["2027-04-30"], "skilled": [""]},
            {"reference": ["LL-4"], "period_start": ["2027-04-01"], "period_end": ["2027-04-30"], "skilled": ["-1"]},
            {"reference": ["LL-4"], "period_start": ["2027-04-01"], "period_end": ["2027-04-30"], "skilled": ["1.5"]},
            {"reference": ["LL-4"], "period_start": ["2027-13-01"], "period_end": ["2027-04-30"]},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.local_labor_totals(self.cid)["standing"], 3)


if __name__ == "__main__":
    unittest.main()

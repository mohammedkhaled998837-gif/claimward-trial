"""Agreed five week survives a program restart, then continues.

Hand calculation: the five-week (see test_week_five3049) ends with
materials cumulative 6,000, claim 2 net 7,650, gross cumulative
61,000, supplier payable 15,000, cost forecast 270,000 / margin
30,000, diary labor 96/80 and equipment 16/12, nothing blocked.
The program is then closed and reopened on the same database file:
every number must read back unchanged, the five screens must open,
and a form token issued before the restart must be refused with
nothing stored. Each of the five then takes one more write through
the screen: materials installed 30 -> 45, so cumulative
(60-45)x250x80% = 3,000 (delta -3,000); a second diary day labor
6x8 idle 8 makes labor totals 144/120; a new RFI blocks A; ten more
delivered makes payable min(80,70,70)x250 = 17,500. Claim 3 measures
B 10x500 = 5,000 of work less the 3,000 materials delta: gross
2,000, retention 5% = 100, advance recovery 10% = 200, net 1,700,
gross cumulative 63,000 = work 60,000 + on-site 3,000 (no double
count). A new cost position actual 75,000 + to-complete 190,000 =
forecast 265,000, margin 35,000, commitments 40,000, remaining
300,000 - 63,000 = 237,000, headroom 197,000. A second restart must
read all of that back unchanged, A still blocked.
"""

import tempfile
from decimal import Decimal
from pathlib import Path

from claimward.store import Store
from claimward.web import App
from tests.test_week_five3049 import MAT, WeekFiveTest

D = Decimal
MEAS3 = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"3,A,0,2027-01-11,axis-a,blocked by RFI\n"
    b"3,B,10,2027-01-11,axis-b,more concrete\n"
    b"3,C,0,2027-01-11,axis-c,no work\n"
)
FIVE_SCREENS = (
    "materials",
    "site-diary",
    "temporary-works",
    "cash-flow-forecasts",
    "purchase-orders",
)


class WeekFiveRestartTest(WeekFiveTest):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self._tmp.name) / "claimward.db")
        self.store = Store(self.db_path)
        self.app = App(self.store)

    def tearDown(self) -> None:
        self.store.close()
        self._tmp.cleanup()

    def restart(self) -> str:
        """Close program and reopen same file; return the old token."""
        old_token = self.app.csrf_token
        self.store.close()
        self.store = Store(self.db_path)
        self.app = App(self.store)
        return old_token

    def assert_week_numbers(self, cid: int) -> None:
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("6000.00"))
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("96"), D("80")))
        self.assertEqual((totals["equipment_gross"], totals["equipment_productive"]), (D("16"), D("12")))
        self.assertEqual(self.store.blocked_boq_items(cid), [])
        po = self.store.list_purchase_orders(cid)[0]
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("15000"))
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("270000"))
        self.assertEqual(cost["margin"], D("30000"))
        claims = self.store.list_claims(cid)
        self.assertEqual(len(claims), 2)
        s2 = self.summary(int(claims[-1]["id"]))
        self.assertEqual(s2["gross_cum"], D("61000.00"))
        self.assertEqual(s2["net_current"], D("7650.00"))

    def test_restart_persistence_then_continue(self) -> None:
        super().test_five_together_one_week()
        cid = int(self.store.list_contracts()[0]["id"])
        self.assert_week_numbers(cid)

        # Crash shape: a fresh copy opened on the same file while the
        # first was never closed still reads every committed number.
        crashed = Store(self.db_path)
        try:
            self.assertEqual(crashed.materials_totals(cid)["claim_cum"], D("6000.00"))
            self.assertEqual(len(crashed.list_claims(cid)), 2)
            self.assertEqual(crashed.cost_position_summary(cid)["forecast_final_cost"], D("270000"))
        finally:
            crashed.close()

        old_token = self.restart()
        self.assert_week_numbers(cid)
        for screen in FIVE_SCREENS:
            status, _, payload, _ = self.app.handle("GET", f"/contracts/{cid}/{screen}", {}, None)
            self.assertEqual(status, 200, f"{screen}: {payload.decode()[:200]}")

        # A form opened before the restart carries the old token:
        # refused, and the diary day it tried to add is not stored.
        status, _, payload, _ = self.app.handle(
            "POST",
            f"/contracts/{cid}/site-diary",
            {
                "csrf_token": [old_token],
                "diary_date": ["2027-01-10"],
                "weather": ["clear"],
                "stopped_hours": ["0"],
                "work_done": ["stale form"],
                "resources": ["labor|crew|6|8|8"],
            },
            None,
        )
        self.assertEqual(status, 403, payload.decode())
        self.assertEqual(len(self.store.list_site_diary(cid)), 1)

        # 1. Materials: 45 installed, cumulative 3,000.
        mat = self.store.list_materials(cid)[0]
        self.ok(
            f"/materials/{mat['id']}/correct",
            dict(MAT, installed_qty=["45"], reason=["more installed after restart"]),
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("3000.00"))

        # 2. Diary: second day, labor totals 144/120.
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-10"],
                "weather": ["clear"],
                "stopped_hours": ["0"],
                "work_done": ["concrete continues"],
                "resources": ["labor|crew|6|8|8"],
            },
        )
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("144"), D("120")))

        # 3. RFI blocks A again.
        self.ok(
            f"/contracts/{cid}/temporary-works",
            {
                "reference": ["RFI-RESTART"],
                "kind": ["rfi"],
                "submitted_date": ["2027-01-10"],
                "due_date": ["2027-01-12"],
                "revision": [""],
                "description": ["RFI-RESTART"],
                "third_party": ["not_required"],
                "blocked_items": ["A"],
            },
        )
        self.assertEqual(self.store.blocked_boq_items(cid), ["A"])

        # 5. Purchase: ten more delivered, payable 17,500.
        po = self.store.list_purchase_orders(cid)[0]
        line_id = po["lines"][0]["id"]
        self.ok(
            f"/purchase-orders/{po['id']}/deliveries",
            {"reference": ["DN-RESTART"], "delivered_on": ["2027-01-10"], f"qty_{line_id}": ["10"]},
        )
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("17500"))

        # Claim 3 by hand above: gross 2,000, net 1,700, cum 63,000.
        claim3 = self.claim(cid, MEAS3, "2027-01-10", "2027-01-11")
        s3 = self.summary(claim3)
        self.assertEqual(s3["materials_current"], D("-3000.00"))
        self.assertEqual(s3["gross_current"], D("2000.00"))
        self.assertEqual(s3["gross_cum"], D("63000.00"))
        self.assertEqual(s3["net_current"], D("1700.00"))

        # 4. Cost position after claim 3: forecast 265,000.
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-RESTART"],
                "as_of_date": ["2027-01-11"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["75000"],
                "cost_to_complete": ["190000"],
                "commitments_subcontract": ["30000"],
                "commitments_purchase": ["10000"],
                "commitments_other": ["0"],
            },
        )
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("265000"))
        self.assertEqual(cost["margin"], D("35000"))
        self.assertEqual(cost["remaining_value"], D("237000"))
        self.assertEqual(cost["commitments_headroom"], D("197000"))

        # Second restart: the continued week reads back whole.
        self.restart()
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("3000.00"))
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("144"), D("120")))
        self.assertEqual((totals["equipment_gross"], totals["equipment_productive"]), (D("16"), D("12")))
        self.assertEqual(self.store.blocked_boq_items(cid), ["A"])
        po = self.store.list_purchase_orders(cid)[0]
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("17500"))
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("265000"))
        self.assertEqual(cost["margin"], D("35000"))
        self.assertEqual(cost["commitments_headroom"], D("197000"))
        claims = self.store.list_claims(cid)
        self.assertEqual(len(claims), 3)
        s3 = self.summary(int(claims[-1]["id"]))
        self.assertEqual(s3["gross_cum"], D("63000.00"))
        self.assertEqual(s3["net_current"], D("1700.00"))
        for screen in FIVE_SCREENS:
            status, _, payload, _ = self.app.handle("GET", f"/contracts/{cid}/{screen}", {}, None)
            self.assertEqual(status, 200, f"{screen}: {payload.decode()[:200]}")

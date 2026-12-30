"""Week of the agreed five, backed up, mutated, restored, recomputed.

Hand calculation: the five-week ends with materials cumulative
(60-30)x250x80% = 6,000, claim 2 net 7,650, supplier payable 15,000,
cost forecast 270,000 / margin 30,000, diary labor 96/80 and
equipment 16/12, nothing blocked. After the backup the week is
mutated (materials fully installed so cumulative 0, a second diary
day, a second cost position). Restoring without explicit rollback
confirmation must refuse and keep the mutations; restoring with it
must bring every number back. Claim 3 then measures B 10x500 =
5,000 of work with no materials movement: gross 5,000, retention
5% = 250, advance recovery 10% = 500, net 4,250, cumulative gross
61,000 + 5,000 = 66,000.
"""

from decimal import Decimal

from tests.test_week_five3049 import MAT, WeekFiveTest

D = Decimal
MEAS3 = (
    b"claim_no,item_code,quantity_current,measured_date,location,notes\n"
    b"3,A,0,2027-01-12,axis-a,no work\n"
    b"3,B,10,2027-01-12,axis-b,more concrete\n"
    b"3,C,0,2027-01-12,axis-c,no work\n"
)


class WeekFiveBackupTest(WeekFiveTest):
    def test_backup_restore_recompute(self) -> None:
        super().test_five_together_one_week()
        cid = int(self.store.list_contracts()[0]["id"])

        status, _, payload, headers = self.app.handle("GET", "/backup", {}, None)
        self.assertEqual(status, 200)
        self.assertIn("claimward-backup", headers["Content-Disposition"])
        backup = payload
        self.assertTrue(backup.startswith(b"SQLite format 3"))

        # Mutate every one of the five after the backup.
        mat = self.store.list_materials(cid)[0]
        self.ok(
            f"/materials/{mat['id']}/correct",
            dict(MAT, installed_qty=["60"], reason=["all installed"]),
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("0.00"))
        self.ok(
            f"/contracts/{cid}/site-diary",
            {
                "diary_date": ["2027-01-10"],
                "weather": ["clear"],
                "stopped_hours": ["0"],
                "work_done": ["extra day"],
                "resources": ["labor|crew|4|8|0"],
            },
        )
        self.assertEqual(len(self.store.list_site_diary(cid)), 2)
        self.ok(
            f"/contracts/{cid}/cost-positions",
            {
                "reference": ["CP-LATER"],
                "as_of_date": ["2027-01-10"],
                "currency": ["جنيه مصري EGP"],
                "actual_cost": ["90000"],
                "cost_to_complete": ["200000"],
                "commitments_subcontract": ["0"],
                "commitments_purchase": ["0"],
                "commitments_other": ["0"],
            },
        )
        self.assertEqual(self.store.cost_position_summary(cid)["forecast_final_cost"], D("290000"))

        # Restore without confirmation: refused, mutations stay.
        status, _, payload, _ = self.post("/restore", {}, files={"backup_file": ("backup.sqlite3", backup)})
        self.assertNotEqual(status, 303, payload.decode())
        self.assertIn("confirm_rollback", payload.decode())
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("0.00"))
        self.assertEqual(len(self.store.list_site_diary(cid)), 2)

        # Restore with confirmation: the backed-up week returns whole.
        self.ok(
            "/restore",
            {"confirm_rollback": ["1"]},
            files={"backup_file": ("backup.sqlite3", backup)},
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("6000.00"))
        self.assertEqual(len(self.store.list_site_diary(cid)), 1)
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
        self.assertEqual(s2["net_current"], D("7650.00"))

        # Recompute from the restored state: claim 3 by hand above.
        claim3 = self.claim(cid, MEAS3, "2027-01-10", "2027-01-12")
        s3 = self.summary(claim3)
        self.assertEqual(s3["materials_current"], D("0.00"))
        self.assertEqual(s3["gross_current"], D("5000.00"))
        self.assertEqual(s3["gross_cum"], D("66000.00"))
        self.assertEqual(s3["net_current"], D("4250.00"))

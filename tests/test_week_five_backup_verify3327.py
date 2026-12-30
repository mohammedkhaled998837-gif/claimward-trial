"""Week of the agreed five: verify the backup before rolling back.

Hand calculation (week3049): materials cum (60-30)x250x80% = 6,000,
diary labor 96/80 and equipment 16/12, nothing blocked, cost
forecast 270,000 / margin 30,000, supplier payable 15,000, claim 2
net 7,650. After the backup, materials are fully installed (cum 0)
and a second diary day is added (2 days), so rolling back loses
one diary day and restores cum 6,000.

Verification defects: a backup whose materials row points at a
contract that does not exist passes integrity_check and the schema
check and restores silently, the row vanishing from every total;
and the rollback warning counts none of the agreed five, so after
mutating only the five it shows two identical count tuples.
"""

import os
import sqlite3
import tempfile
from decimal import Decimal

from tests.test_week_five3049 import MAT, WeekFiveTest

D = Decimal


class WeekFiveBackupVerifyTest(WeekFiveTest):
    def test_verify_before_rollback(self) -> None:
        super().test_five_together_one_week()
        cid = int(self.store.list_contracts()[0]["id"])

        status, _, backup, _ = self.app.handle("GET", "/backup", {}, None)
        self.assertEqual(status, 200)
        self.assertTrue(backup.startswith(b"SQLite format 3"))

        # Mutate only the five: materials installed, extra diary day.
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

        # The warning must let the contractor verify the five:
        # backup diary 1 day vs current 2, and the other registers
        # named, not two identical tuples.
        status, _, payload, _ = self.post("/restore", {}, files={"backup_file": ("week-backup.sqlite3", backup)})
        self.assertNotEqual(status, 303, payload.decode())
        warning = payload.decode()
        self.assertIn("confirm_rollback", warning)
        for label in ("materials", "site diary", "temporary works", "cost positions", "purchase orders"):
            self.assertIn(label, warning)
        self.assertEqual(len(self.store.list_site_diary(cid)), 2)

        # A backup with an orphan materials row (contract that does
        # not exist) must be refused by name, even with confirmation,
        # and the current week stays untouched.
        fd, path = tempfile.mkstemp(dir=os.environ.get("TMPDIR") or None, suffix=".sqlite3")
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(backup)
            conn = sqlite3.connect(path)
            conn.execute("PRAGMA foreign_keys = OFF")
            conn.execute("UPDATE materials_on_site SET contract_id = 999999")
            conn.commit()
            conn.close()
            with open(path, "rb") as handle:
                orphan = handle.read()
        finally:
            os.unlink(path)
        status, _, payload, _ = self.post(
            "/restore",
            {"confirm_rollback": ["1"]},
            files={"backup_file": ("orphan-backup.sqlite3", orphan)},
        )
        self.assertNotEqual(status, 303, payload.decode())
        refusal = payload.decode()
        self.assertIn("orphan-backup.sqlite3", refusal)
        self.assertIn("materials_on_site", refusal)
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("0.00"))
        self.assertEqual(len(self.store.list_site_diary(cid)), 2)

        # The clean backup still restores whole with confirmation.
        self.ok(
            "/restore",
            {"confirm_rollback": ["1"]},
            files={"backup_file": ("week-backup.sqlite3", backup)},
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("6000.00"))
        self.assertEqual(len(self.store.list_site_diary(cid)), 1)
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("96"), D("80")))
        self.assertEqual(self.store.blocked_boq_items(cid), [])
        self.assertEqual(self.store.cost_position_summary(cid)["forecast_final_cost"], D("270000"))
        po = self.store.list_purchase_orders(cid)[0]
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("15000"))

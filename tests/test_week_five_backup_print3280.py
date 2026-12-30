"""Agreed five: print, backup, mutate, restore, reprint.

Hand calculation (week3049): materials cum (60-30)x250x80% = 6,000,
diary labor 96/80 and equipment 16/12, nothing blocked, cost
forecast 270,000 / margin 30,000, supplier payable 15,000, claim 2
net 7,650. The printed five screens must carry those totals, the
date they were printed (paper only, hidden on screen), and no
entry forms; the backup file name must carry its date so successive
backups do not overwrite each other unnamed. After mutating
materials to fully installed (cum 0) and restoring the backup, the
reprint must show 6,000 again.
"""

from datetime import date
from decimal import Decimal

from tests.test_week_five3049 import MAT, WeekFiveTest

D = Decimal


class WeekFiveBackupPrintTest(WeekFiveTest):
    def printed(self, path: str) -> str:
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode("utf-8-sig")

    def test_print_backup_restore_reprint(self) -> None:
        super().test_five_together_one_week()
        cid = int(self.store.list_contracts()[0]["id"])
        today = date.today().isoformat()

        screens = {
            f"/contracts/{cid}/materials": "6,000.00",
            f"/contracts/{cid}/site-diary": ">96<",
            f"/contracts/{cid}/temporary-works?as_of=2027-01-09": "Blocked BOQ items now: <strong class='num'>none</strong>",
            f"/contracts/{cid}/cash-flow-forecasts": "270,000.00",
            f"/contracts/{cid}/purchase-orders": "15,000.00",
        }
        for path, total in screens.items():
            with self.subTest(path=path):
                html = self.printed(path)
                self.assertIn(total, html)
                # Paper is dated, screen is not cluttered: the line is
                # print-only and names today's date.
                self.assertIn(f"class='printonly'>طُبع في — Printed on {today}", html)
                self.assertRegex(html, r"\.printonly\{display:none\}")
                self.assertRegex(html, r"@media print\{.*?\.printonly\{display:block")
                self.assertRegex(html, r"@media print\{.*?form\{display:none\}")
                self.assertIn("<form", html)

        status, _, backup, headers = self.app.handle("GET", "/backup", {}, None)
        self.assertEqual(status, 200)
        self.assertRegex(
            headers["Content-Disposition"],
            r"filename=claimward-backup-\d{8}-\d{6}-\d{6}\.sqlite3",
        )
        self.assertTrue(backup.startswith(b"SQLite format 3"))

        mat = self.store.list_materials(cid)[0]
        self.ok(
            f"/materials/{mat['id']}/correct",
            dict(MAT, installed_qty=["60"], reason=["all installed"]),
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("0.00"))
        self.assertNotIn("6,000.00", self.printed(f"/contracts/{cid}/materials"))

        self.ok(
            "/restore",
            {"confirm_rollback": ["1"]},
            files={"backup_file": ("backup.sqlite3", backup)},
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("6000.00"))
        html = self.printed(f"/contracts/{cid}/materials")
        self.assertIn("6,000.00", html)
        self.assertIn(f"Printed on {today}", html)

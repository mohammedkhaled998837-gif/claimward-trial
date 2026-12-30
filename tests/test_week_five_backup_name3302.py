"""Week of the agreed five, backups told apart by name.

Hand calculation: the five-week ends with materials cumulative
(60-30)x250x80% = 6,000, diary labor 96/80 and equipment 16/12,
nothing blocked, cost forecast 270,000 / margin 30,000, supplier
payable 15,000, claim 2 net 7,650. Two backups taken back to back
must carry different filenames, or the second overwrites the first
in the downloads folder. After mutating materials to fully
installed (cumulative 0), restoring the first copy under a chosen
name without rollback confirmation must refuse and name that file;
a file that is not a backup at all must also be refused by name.
Restoring with confirmation brings 6,000 back.
"""

import re
from decimal import Decimal

from tests.test_week_five3049 import MAT, WeekFiveTest

D = Decimal
NAME_RE = re.compile(r"filename=(claimward-backup-\d{8}-\d{6}-\d{6}\.sqlite3)")


class WeekFiveBackupNameTest(WeekFiveTest):
    def test_backup_names_unique_and_refusals_named(self) -> None:
        super().test_five_together_one_week()
        cid = int(self.store.list_contracts()[0]["id"])
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("6000.00"))

        names = []
        payloads = []
        for _ in range(2):
            status, _, payload, headers = self.app.handle("GET", "/backup", {}, None)
            self.assertEqual(status, 200)
            match = NAME_RE.search(headers["Content-Disposition"])
            self.assertIsNotNone(match, headers["Content-Disposition"])
            assert match is not None
            names.append(match.group(1))
            payloads.append(payload)
        self.assertNotEqual(names[0], names[1], "two backups share one filename")

        # Mutate, then try to restore the first copy under its name.
        mat = self.store.list_materials(cid)[0]
        self.ok(
            f"/materials/{mat['id']}/correct",
            dict(MAT, installed_qty=["60"], reason=["all installed"]),
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("0.00"))

        chosen = "before-<b>all</b>-installed.sqlite3"
        status, _, payload, _ = self.post("/restore", {}, files={"backup_file": (chosen, payloads[0])})
        self.assertNotEqual(status, 303, payload.decode())
        body = payload.decode()
        self.assertIn("confirm_rollback", body)
        self.assertIn("before-&lt;b&gt;all&lt;/b&gt;-installed.sqlite3", body)
        self.assertNotIn("<b>all</b>", body)
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("0.00"))

        # A file that is not a backup is refused by its chosen name.
        status, _, payload, _ = self.post(
            "/restore",
            {"confirm_rollback": ["1"]},
            files={"backup_file": ("notes.txt", b"not a database")},
        )
        self.assertNotEqual(status, 303, payload.decode())
        self.assertIn("notes.txt", payload.decode())
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("0.00"))

        # Confirmed restore of the named copy brings the week back.
        self.ok(
            "/restore",
            {"confirm_rollback": ["1"]},
            files={"backup_file": (names[0], payloads[0])},
        )
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("6000.00"))
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("96"), D("80")))
        self.assertEqual(self.store.blocked_boq_items(cid), [])
        po = self.store.list_purchase_orders(cid)[0]
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("15000"))
        cost = self.store.cost_position_summary(cid)
        self.assertEqual(cost["forecast_final_cost"], D("270000"))
        self.assertEqual(cost["margin"], D("30000"))

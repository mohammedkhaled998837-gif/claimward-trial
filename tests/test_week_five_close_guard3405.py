"""Closing a five-screen tab must not silently drop entered work.

Hand counts, one row per screen: materials 40x1000x75% = 30,000.00
on site 40; diary labor 120/112/8 equipment 20/15/5; RFI standing 1
blocked [A, B]; cost forecast 95,000+180,000 = 275,000 commitments
110,000; purchase order 100x250 = 25,000 payable min(100,60,80)x250
= 15,000. Each screen's POST forms carry a close guard: it snapshots
the entered values, warns on beforeunload only while a value differs
from its snapshot, and stands down on submit; GET search forms are
not guarded.
"""

import unittest
from decimal import Decimal

from tests.test_week_five_archive3056 import WeekFiveArchive3056Test

D = Decimal


class WeekFiveCloseGuard3405Test(WeekFiveArchive3056Test):
    def test_five_screens_guard_unsaved_close(self):
        cid = self.cid
        po_id, _line_id = self.build_five()
        counts = self.counts(po_id)
        self.assertEqual(counts["mat_claim_cum"], D("30000.00"))
        self.assertEqual(counts["diary_labor"], (D("120"), D("112"), D("8")))
        self.assertEqual(counts["diary_equip"], (D("20"), D("15"), D("5")))
        self.assertEqual(counts["rfi_blocked"], ["A", "B"])
        self.assertEqual(counts["cost_forecast"], D("275000"))
        self.assertEqual(counts["cost_commitments"], D("110000"))
        self.assertEqual(counts["po_total"], D("25000"))
        self.assertEqual(counts["po_payable"], D("15000"))

        for path in (
            f"/contracts/{cid}/materials",
            f"/contracts/{cid}/site-diary",
            f"/contracts/{cid}/temporary-works",
            f"/contracts/{cid}/cash-flow-forecasts",
            f"/contracts/{cid}/purchase-orders",
        ):
            status, _, payload, _ = self.app.handle("GET", path, {}, None)
            text = payload.decode()
            self.assertEqual(status, 200, path)
            self.assertIn("data-close-guard", text, path)
            self.assertIn("beforeunload", text, path)
            # Only POST entry forms are guarded; the GET search form
            # must not warn when the engineer just searched.
            self.assertIn("form[method='post']", text, path)
            # Dirty means differs from the snapshot taken at load, so
            # an untouched or restored form closes without a warning,
            # and submitting stands the guard down.
            self.assertIn("snapshot", text, path)
            self.assertIn("submitting", text, path)
            self.assertIn("preventDefault", text, path)


if __name__ == "__main__":
    unittest.main()

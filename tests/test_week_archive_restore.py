"""Archive then restore a contract: the agreed five keep their counts.

Hand calc: materials claim cumulative 40*1000*75% = 30,000.00 on site
40; diary 1 day labor 120/112/8 equipment 20/15/5; RFI standing 1
awaiting 1 blocked [A, B]; cost forecast 95,000+180,000 = 275,000
commitments 110,000; PO total 100*250 = 25,000 payable
min(100,60,80)*250 = 15,000. Archiving and restoring change none of
these. After restore each of the five accepts one new entry exactly
once: MAT-2 adds 10*500*50% = 2,500 (cumulative 32,500), a second
diary day, RFI approval unblocks, CP-2 forecasts 270,000, and one
more delivery of 10 makes payable min(100,70,80)*250 = 17,500.
"""

from decimal import Decimal

from tests.test_week_five_archive3056 import COST, DAY1, MAT, WeekFiveArchive3056Test

D = Decimal


class WeekArchiveRestoreTest(WeekFiveArchive3056Test):
    def test_archive_restore_counts_unchanged_then_writes_once(self):
        cid = self.cid
        po_id, line_id = self.build_five()
        before = self.counts(po_id)
        self.assertEqual(before["mat_claim_cum"], D("30000.00"))
        self.assertEqual(before["cost_forecast"], D("275000"))
        self.assertEqual(before["po_payable"], D("15000"))

        self.ok(f"/contracts/{cid}/archive", {"archived": ["1"], "reason": ["week closed"]})
        self.assertEqual(self.counts(po_id), before)

        # Archiving an archived contract is refused, nothing changes.
        status, _, payload, _ = self.post(f"/contracts/{cid}/archive", {"archived": ["1"], "reason": ["again"]})
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.counts(po_id), before)

        # Restore needs a reason.
        status, _, payload, _ = self.post(f"/contracts/{cid}/archive", {"archived": ["0"], "reason": [""]})
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.counts(po_id), before)

        self.ok(f"/contracts/{cid}/archive", {"archived": ["0"], "reason": ["reopened"]})
        self.assertEqual(self.counts(po_id), before)

        # Restoring a live contract is refused, nothing changes.
        status, _, payload, _ = self.post(f"/contracts/{cid}/archive", {"archived": ["0"], "reason": ["again"]})
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.counts(po_id), before)

        # Writes work again, exactly once each.
        mat2 = dict(
            MAT,
            reference=["MAT-2"],
            delivered_qty=["10"],
            unit_value=["500"],
            contract_pct=["50"],
        )
        self.ok(f"/contracts/{cid}/materials", mat2)
        status, _, payload, _ = self.post(f"/contracts/{cid}/materials", mat2)
        self.assertEqual(status, 400, payload.decode())
        self.ok(f"/contracts/{cid}/site-diary", dict(DAY1, diary_date=["2027-01-06"]))
        rfi_id = self.store.list_temporary_works(cid)[0]["id"]
        self.ok(
            f"/temporary-works/{rfi_id}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-07"]},
        )
        self.ok(
            f"/contracts/{cid}/cost-positions",
            dict(
                COST,
                reference=["CP-2"],
                as_of_date=["2027-02-02"],
                actual_cost=["100000"],
                cost_to_complete=["170000"],
            ),
        )
        self.ok(
            f"/purchase-orders/{po_id}/deliveries",
            {"reference": ["DN-2"], "delivered_on": ["2027-01-08"], f"qty_{line_id}": ["10"]},
        )
        after = self.counts(po_id)
        self.assertEqual(after["mat_rows"], 2)
        self.assertEqual(after["mat_claim_cum"], D("32500.00"))
        self.assertEqual(after["diary_days"], 2)
        self.assertEqual(after["rfi_blocked"], [])
        self.assertEqual(after["cost_forecast"], D("270000"))
        self.assertEqual(after["po_payable"], D("17500"))

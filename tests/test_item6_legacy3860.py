"""Legacy rate parts rebuilt from the approved chain; deduction value
is the cumulative movement (hand-calc in
workspace/tasks/3860-claimward-item6-legacy-parts.md).

Claims certified before rate parts were recorded carry snapshots
without ``rate_parts``.  The parts must be rebuilt from the approved
chain itself: each claim's movement at the rate printed in it,
deductions off the last part.  If the rebuilt amount is not within
one piastre of rounding per certified claim of the approved amount,
refuse naming the item instead of guessing.
"""

import json
from decimal import Decimal

from claimward.domain import ZERO_PREVIOUS, to_jsonable
from tests.review_blockers_base import ReviewBlockerBase

D = Decimal
BOQ = "code,description,unit,qty,rate\nX,بند Item,m,100,1.40\n"


class LegacyParts3860Test(ReviewBlockerBase):
    def setup_legacy(self, chain):
        """Contract at today's rate 1.40 with legacy certified claims.

        ``chain``: (cum_qty, printed rate, approved cum_amount) per
        claim; snapshots carry no rate_parts, as certified before
        rate parts existed.
        """
        contract_id = self.create_contract(contract_amount=["140"])
        self.import_boq(contract_id, BOQ.encode())
        item_id = self.ids(contract_id)["X"]
        prev_qty, prev_amount = D("0"), D("0")
        for index, (cum_qty, rate, cum_amount) in enumerate(chain, start=1):
            claim_id = self.store.create_claim(
                contract_id,
                f"2027-{index:02d}-01",
                f"2027-{index:02d}-28",
                0,
                D("0"),
                D("0"),
                D("0"),
                {item_id: D(cum_qty)},
            )
            summary = {key: D("0") for key in ZERO_PREVIOUS}
            summary["gross_cum"] = D(cum_amount)
            snapshot = {
                "summary": summary,
                "lines": [
                    {
                        "code": "X",
                        "description": "بند Item",
                        "unit": "m",
                        "rate": D(rate),
                        "boq_qty": D("100"),
                        "prev_cum_qty": prev_qty,
                        "prev_amount": prev_amount,
                        "cum_qty": D(cum_qty),
                        "cum_amount": D(cum_amount),
                        "current_qty": D(cum_qty) - prev_qty,
                        "current_amount": D(cum_amount) - prev_amount,
                    }
                ],
                "meta": {},
            }
            self.store.conn.execute(
                "UPDATE claims SET status='certified', certified_snapshot_json=? WHERE id=?",
                (json.dumps(to_jsonable(snapshot)), claim_id),
            )
            self.store.conn.commit()
            prev_qty, prev_amount = D(cum_qty), D(cum_amount)
        return contract_id

    def next_claim_line(self, contract_id, current, period):
        claim_id = self.create_claim(contract_id, {"X": current}, period)
        self.certify(claim_id)
        _, snapshot = self.store.last_certified(contract_id)
        return snapshot["lines"][0]

    def test_legacy_rate_change_parts_rebuilt_from_chain(self):
        # 20.02@1.25 then 10.01@1.40 approved 39.04; claim 4 +10.01:
        # cumulative 53.06, current 14.02 (not 56.06 / 17.02).
        contract_id = self.setup_legacy(
            [("10.01", "1.25", "12.51"), ("20.02", "1.25", "25.03"), ("30.03", "1.40", "39.04")]
        )
        _, per_item = self.store.previous_position(contract_id)
        parts = [(p["qty"], p["rate"]) for p in per_item["X"]["rate_parts"]]
        self.assertEqual(parts, [(D("20.02"), D("1.25")), (D("10.01"), D("1.40"))])
        line = self.next_claim_line(contract_id, "10.01", ("2027-04-01", "2027-04-30"))
        self.assertEqual(line["prev_amount"], D("39.04"))
        self.assertEqual(line["cum_amount"], D("53.06"))
        self.assertEqual(line["current_amount"], D("14.02"))

    def test_legacy_deduction_comes_off_last_part(self):
        # Claim 3 certified cum drops 20.02 -> 15.02 at printed rate
        # 1.40, approved 18.78 = 15.02@1.25: the deduction comes off
        # the last (only) part, it is not repriced at 1.40.
        contract_id = self.setup_legacy(
            [("10.01", "1.25", "12.51"), ("20.02", "1.25", "25.03"), ("15.02", "1.40", "18.78")]
        )
        _, per_item = self.store.previous_position(contract_id)
        parts = [(p["qty"], p["rate"]) for p in per_item["X"]["rate_parts"]]
        self.assertEqual(parts, [(D("15.02"), D("1.25"))])
        line = self.next_claim_line(contract_id, "10.01", ("2027-04-01", "2027-04-30"))
        self.assertEqual(line["cum_amount"], D("32.79"))
        self.assertEqual(line["current_amount"], D("14.01"))

    def test_legacy_parts_not_close_to_approved_refused_named(self):
        # Approved 39.10 but the chain rebuilds to 39.04: 0.06 off,
        # more than a piastre per claim (3 x 0.01).  Refuse by name.
        contract_id = self.setup_legacy(
            [("10.01", "1.25", "12.51"), ("20.02", "1.25", "25.03"), ("30.03", "1.40", "39.10")]
        )
        # Pages open with the mismatch recorded; only calculating,
        # submitting or certifying a claim containing X is refused
        # by name (2026-12-30 02:19, sheet 3937).
        _, per_item = self.store.previous_position(contract_id)
        self.assertIsNotNone(per_item["X"]["legacy_mismatch"])
        errors = self.store.legacy_mismatch_errors(contract_id, codes={"X"})
        self.assertEqual(len(errors), 1)
        self.assertIn("X", errors[0])
        self.assertIn("39.04", errors[0])
        self.assertIn("39.10", errors[0])

    def test_quantity_deduction_value_is_cumulative_movement(self):
        # Legacy submitted claim 3, snapshot without rate_parts:
        # claimed cum 30.03 amount 39.04.  Deducting 20.02 leaves
        # 10.01@1.25 = 12.51, so the deduction is worth 26.53, not
        # qty x rate = 28.03.
        contract_id = self.setup_legacy([("10.01", "1.25", "12.51"), ("20.02", "1.25", "25.03")])
        claim3 = self.create_claim(contract_id, {"X": "10.01"}, ("2027-03-01", "2027-03-31"))
        status, _, payload, _ = self.submit(claim3)
        self.assertEqual(status, 303, payload.decode())
        # Strip rate parts to stand in for a claim submitted before
        # they were recorded; the claimed amount stays as printed.
        claim = self.store.get_claim(claim3)
        snapshot = json.loads(claim["snapshot_json"])
        for line in snapshot["lines"]:
            line.pop("rate_parts", None)
            line.pop("prev_rate_parts", None)
        self.store.conn.execute("UPDATE claims SET snapshot_json=? WHERE id=?", (json.dumps(snapshot), claim3))
        self.store.conn.commit()
        item_id = self.ids(contract_id)["X"]
        status, _, payload, _ = self.post(
            f"/claims/{claim3}/deductions",
            {
                "item_id": [str(item_id)],
                "qty_deducted": ["20.02"],
                "amount_deducted": ["26.53"],
                "reason": ["consultant deduction"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/claims/{claim3}/certify", {"confirm_negative_net": ["1"]})
        self.assertEqual(status, 303, payload.decode())
        _, certified = self.store.last_certified(contract_id)
        line = certified["lines"][0]
        self.assertEqual(line["cum_qty"], D("10.01"))
        self.assertEqual(line["cum_amount"], D("12.51"))

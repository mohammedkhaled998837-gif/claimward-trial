"""Item 6: cumulative rounding and rate-change parts (hand-calc in
workspace/tasks/3747-claimward-cumulative-rounding-item6.md).

Cumulative amount = round(cumulative qty x rate) by the contract rule;
current = cumulative - previously certified (frozen).  A rate change
splits the item into one part per rate, each part rounded per the
contract rule; certified quantities stay at the old rate unless the
approved VO decision explicitly includes them, in which case the
difference is a named line in the next claim.
"""

import unittest
from decimal import Decimal

from claimward.domain import ZERO_PREVIOUS, compute_claim
from tests.review_blockers_base import ReviewBlockerBase
from tests.test_domain import CONTRACT

D = Decimal


def one_line(cum_qty, prev_qty="0", prev_amount="0", rate="84.75", **extra):
    line = {
        "code": "X",
        "description": "X",
        "unit": "m",
        "rate": D(rate),
        "boq_qty": D("2000"),
        "prev_cum_qty": D(prev_qty),
        "prev_amount": D(prev_amount),
        "cum_qty": D(cum_qty),
    }
    line.update(extra)
    return line


def previous(gross_cum):
    prev = dict(ZERO_PREVIOUS)
    prev["gross_cum"] = D(gross_cum)
    return prev


class CumulativeRoundingDomainTest(unittest.TestCase):
    def test_a_five_months_piastre_not_duplicated(self):
        # 1,310.5 x 84.75 = 111,064.875 -> 111,064.88 (sheet table).
        months = [
            # cum qty, cum amount, current
            ("100.1", "8483.48", "8483.48"),
            ("300.3", "25450.43", "16966.95"),
            ("600.6", "50900.85", "25450.42"),
            ("1001.0", "84834.75", "33933.90"),
            ("1310.5", "111064.88", "26230.13"),
        ]
        prev_qty, prev_amount = "0", "0"
        currents = []
        for cum_qty, cum_amount, current in months:
            result = compute_claim(
                CONTRACT,
                [one_line(cum_qty, prev_qty, prev_amount)],
                previous(prev_amount),
            )
            line = result["lines"][0]
            self.assertEqual(line["cum_amount"], D(cum_amount), cum_qty)
            self.assertEqual(line["current_amount"], D(current), cum_qty)
            self.assertEqual(line["prev_amount"], D(prev_amount))
            currents.append(line["current_amount"])
            prev_qty, prev_amount = cum_qty, cum_amount
        self.assertEqual(sum(currents, D(0)), D("111064.88"))

    def test_b_rate_change_from_now_parts(self):
        # Certified 100.1 x 84.75 = 8,483.48 frozen; rate -> 90.10;
        # cum 300.3: parts 8,483.48 + 200.2x90.10=18,038.02 = 26,521.50.
        result = compute_claim(
            CONTRACT,
            [
                one_line(
                    "300.3",
                    "100.1",
                    "8483.48",
                    rate="90.10",
                    prev_rate_parts=[{"qty": D("100.1"), "rate": D("84.75")}],
                )
            ],
            previous("8483.48"),
        )
        line = result["lines"][0]
        self.assertEqual(line["cum_amount"], D("26521.50"))
        self.assertEqual(line["current_amount"], D("18038.02"))
        self.assertEqual(line["prev_amount"], D("8483.48"))
        self.assertEqual(line["rate_change_difference"], D("0"))
        parts = [(p["qty"], p["rate"], p["amount"]) for p in line["rate_parts"]]
        self.assertEqual(
            parts,
            [(D("100.1"), D("84.75"), D("8483.48")), (D("200.2"), D("90.10"), D("18038.02"))],
        )

    def test_b_rate_change_includes_certified_named_difference(self):
        # Amendment includes certified: cum round(300.3x90.10)=27,057.03;
        # current 18,573.55 = 18,038.02 + named difference 535.53
        # (round(100.1x90.10)=9,019.01 - 8,483.48 certified).
        result = compute_claim(
            CONTRACT,
            [
                one_line(
                    "300.3",
                    "100.1",
                    "8483.48",
                    rate="90.10",
                    prev_rate_parts=[{"qty": D("100.1"), "rate": D("84.75")}],
                    rate_change_includes_certified=True,
                    rate_change_label="VO-7 (ref 7)",
                )
            ],
            previous("8483.48"),
        )
        line = result["lines"][0]
        self.assertEqual(line["cum_amount"], D("27057.03"))
        self.assertEqual(line["current_amount"], D("18573.55"))
        self.assertEqual(line["rate_change_difference"], D("535.53"))
        self.assertEqual(line["rate_change_label"], "VO-7 (ref 7)")
        self.assertEqual(line["prev_amount"], D("8483.48"))

    def test_c_legacy_per_month_base_piastre_returns_in_current(self):
        # Certified printed 600.6 -> 50,900.86 (old per-month rounding);
        # next cum 1,001.0 -> 84,834.75; current 33,933.89, not 33,933.90.
        result = compute_claim(
            CONTRACT,
            [one_line("1001.0", "600.6", "50900.86")],
            previous("50900.86"),
        )
        line = result["lines"][0]
        self.assertEqual(line["prev_amount"], D("50900.86"))
        self.assertEqual(line["cum_amount"], D("84834.75"))
        self.assertEqual(line["current_amount"], D("33933.89"))

    def test_deduction_rerun_uses_cumulative_movement(self):
        # Claimed cum 600.6 -> 50,900.85; deduct 300.3 -> cum 300.3
        # -> 25,450.43.  Movement 25,450.42, not round(300.3x84.75).
        claimed = compute_claim(CONTRACT, [one_line("600.6")], previous("0"))
        line = dict(claimed["lines"][0])
        line["cum_qty"] = D("300.3")
        certified = compute_claim(CONTRACT, [line], previous("0"))
        self.assertEqual(certified["lines"][0]["cum_amount"], D("25450.43"))
        self.assertEqual(
            claimed["lines"][0]["cum_amount"] - certified["lines"][0]["cum_amount"],
            D("25450.42"),
        )


BOQ = "code,description,unit,qty,rate\nX,بند Item,m,2000,84.75\n"


class CumulativeRoundingWebTest(ReviewBlockerBase):
    def setup_item(self):
        contract_id = self.create_contract(contract_amount=["169500"])
        self.import_boq(contract_id, BOQ.encode())
        claim1 = self.create_claim(contract_id, {"X": "100.1"}, ("2027-01-01", "2027-01-31"))
        self.certify(claim1)
        _, snapshot = self.store.last_certified(contract_id)
        line = snapshot["lines"][0]
        self.assertEqual(line["cum_amount"], D("8483.48"))
        return contract_id

    def rate_change_vo(self, contract_id, resolution):
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/variations",
            {
                "number": ["VO-7"],
                "title": ["rate"],
                "approved": ["yes"],
                "approval_date": ["2027-02-01"],
                "approval_ref": ["ref 7"],
                "lines": ["X,,,0,90.10"],
                "vo_resolution": [resolution],
            },
        )
        self.assertEqual(status, 303, payload.decode())

    def second_claim_line(self, contract_id):
        claim2 = self.create_claim(contract_id, {"X": "200.2"}, ("2027-02-01", "2027-02-28"))
        status, _, payload, _ = self.submit(claim2)
        self.assertEqual(status, 303, payload.decode())
        self.post(f"/claims/{claim2}/certify")
        _, snapshot = self.store.last_certified(contract_id)
        return claim2, snapshot["lines"][0]

    def test_web_rate_change_from_now_keeps_certified_at_old_rate(self):
        contract_id = self.setup_item()
        self.rate_change_vo(contract_id, "rate_change")
        _, line = self.second_claim_line(contract_id)
        self.assertEqual(line["prev_amount"], D("8483.48"))
        self.assertEqual(line["cum_amount"], D("26521.50"))
        self.assertEqual(line["current_amount"], D("18038.02"))

    def test_web_rate_change_includes_certified_named_line_on_screen_and_csv(self):
        contract_id = self.setup_item()
        self.rate_change_vo(contract_id, "rate_change_includes_certified")
        claim2, line = self.second_claim_line(contract_id)
        self.assertEqual(line["prev_amount"], D("8483.48"))
        self.assertEqual(line["cum_amount"], D("27057.03"))
        self.assertEqual(line["current_amount"], D("18573.55"))
        self.assertEqual(line["rate_change_difference"], D("535.53"))
        page = self.text(self.app.handle("GET", f"/claims/{claim2}", {}, None))
        self.assertIn("VO-7", page)
        self.assertIn("535.53", page)
        csv_text = self.text(self.app.handle("GET", f"/claims/{claim2}/export.csv", {}, None))
        self.assertIn("rate_change_difference", csv_text)
        self.assertIn("535.53", csv_text)


if __name__ == "__main__":
    unittest.main()

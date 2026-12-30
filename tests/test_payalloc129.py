"""Payment-allocation refusals, hand figures.

Claim 1 net 63000 certified 2026-01-10; claim 2 net 27000 certified
2026-02-10.  Payment 50000 = 35000 + 15000, corrected to 43000 + 7000.
"""

import json
import unittest
from decimal import Decimal

from claimward.domain import to_jsonable
from claimward.store import Store
from claimward.web import App

D = Decimal


class PayAlloc129Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        self.cid = self._contract("Payalloc")
        self.other_cid = self._contract("Other")
        # gross 70000/30000, retention 10%: nets 63000/27000.
        self.cl1 = self._certified(
            self.cid,
            1,
            "2026-01-10",
            {
                "gross_cum": D("70000"),
                "gross_current": D("70000"),
                "retention_held_cum": D("7000"),
                "net_current": D("63000"),
                "net_paid_cum": D("63000"),
            },
        )
        self.cl2 = self._certified(
            self.cid,
            2,
            "2026-02-10",
            {
                "gross_cum": D("100000"),
                "gross_current": D("30000"),
                "retention_held_cum": D("10000"),
                "net_current": D("27000"),
                "net_paid_cum": D("90000"),
            },
        )

    def tearDown(self):
        self.store.close()

    def _contract(self, name):
        return self.store.create_contract(
            {
                "name": name,
                "currency": "EGP",
                "country": "مصر",
                "rule_set": "spd-small-works",
                "contract_amount": "100000",
                "retention_pct": "10",
                "retention_release_mode": "half_at_completion",
                "advance_kind": "percent",
                "advance_value": "0",
                "advance_recovery_method": "percent_of_gross",
                "advance_recovery_value": "0",
                "ld_rate_kind": "none",
                "ld_rate_value": "0",
                "ld_cap_kind": "none",
                "ld_cap_value": "0",
                "ld_cap_basis": "original",
                "rounding_rule": "line_half_up_2",
                "fiscal_year_start_month": 7,
            }
        )

    def _certified(self, cid, number, cert_date, summary):
        summary = dict(
            summary, retention_released_cum=D(0), advance_recovered_cum=D(0), advance_balance=D(0), ld_deducted_cum=D(0)
        )
        cur = self.store.conn.execute(
            "INSERT INTO claims (contract_id, number, period_from,"
            " period_to, status, certified_snapshot_json, certificate_date)"
            " VALUES (?,?, '2026-01-01', '2026-01-31', 'certified', ?, ?)",
            (cid, number, json.dumps(to_jsonable({"lines": [], "summary": summary})), cert_date),
        )
        self.store.conn.commit()
        return cur.lastrowid

    def post(self, path, form):
        form = {k: [v] for k, v in form.items()}
        form["csrf_token"] = [self.app.csrf_token]
        status, _, payload, _ = self.app.handle("POST", path, form)
        return status, payload.decode("utf-8")

    def pay50000(self):
        return self.store.record_payment(
            self.cid, "PAY-1", "2026-03-01", D("50000"), [(self.cl1, D("35000")), (self.cl2, D("15000"))]
        )

    def test_over_by_one_cent_names_excess_already_attempted(self):
        with self.assertRaises(ValueError) as ctx:
            self.store.record_payment(self.cid, "PAY-OVER", "2026-03-01", D("63000.01"), [(self.cl1, D("63000.01"))])
        msg = str(ctx.exception)
        for figure in ("excess 0.01", "already allocated 0", "attempted 63000.01", "63000"):
            self.assertIn(figure, msg)
        self.assertEqual(self.store.list_payments(self.cid), [])

    def test_cumulative_over_names_excess_already_attempted(self):
        self.pay50000()
        with self.assertRaises(ValueError) as ctx:
            self.store.record_payment(self.cid, "PAY-2", "2026-03-02", D("28000.01"), [(self.cl1, D("28000.01"))])
        msg = str(ctx.exception)
        for figure in ("excess 0.01", "already allocated 35000", "attempted 28000.01"):
            self.assertIn(figure, msg)
        self.assertEqual(len(self.store.list_payments(self.cid)), 1)

    def test_negative_allocation_named_negative_not_exceeds(self):
        with self.assertRaises(ValueError) as ctx:
            self.store.record_payment(
                self.cid, "PAY-NEG", "2026-03-01", D("100"), [(self.cl2, D("-100")), (self.cl1, D("200"))]
            )
        msg = str(ctx.exception)
        self.assertIn("negative", msg)
        self.assertIn("-100", msg)
        self.assertNotIn("exceeds", msg)
        self.assertEqual(self.store.list_payments(self.cid), [])

    def test_correction_over_names_figures_and_saves_nothing(self):
        pid = self.pay50000()
        with self.assertRaises(ValueError) as ctx:
            self.store.correct_allocation(pid, [(self.cl1, D("22999.99")), (self.cl2, D("27000.01"))], "wrong split")
        msg = str(ctx.exception)
        for figure in ("excess 0.01", "already allocated 0", "attempted 27000.01", "27000"):
            self.assertIn(figure, msg)
        allocs = self.store.list_payments(self.cid)[0]["allocations"]
        self.assertEqual(
            [(a["claim_id"], a["amount"]) for a in allocs], [(self.cl1, D("35000")), (self.cl2, D("15000"))]
        )

    def test_correction_history_keeps_old_split_on_screen(self):
        pid = self.pay50000()
        self.store.correct_allocation(pid, [(self.cl1, D("43000")), (self.cl2, D("7000"))], "bank split corrected")
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}")
        text = payload.decode("utf-8")
        self.assertEqual(status, 200, text)
        self.assertIn("bank split corrected", text)
        self.assertIn("43,000.00", text)  # new split
        self.assertIn("35,000.00", text)  # old split kept in history
        self.assertIn("15,000.00", text)  # old split kept in history

    def test_payment_before_certificate_refused_named(self):
        with self.assertRaises(ValueError) as ctx:
            self.store.record_payment(self.cid, "PAY-EARLY", "2025-12-01", D("100"), [(self.cl1, D("100"))])
        msg = str(ctx.exception)
        for named in ("2025-12-01", "2026-01-10", "before"):
            self.assertIn(named, msg)
        self.assertEqual(self.store.list_payments(self.cid), [])
        # On the certificate date itself is not before it: accepted.
        self.store.record_payment(self.cid, "PAY-ON-CERT", "2026-01-10", D("100"), [(self.cl1, D("100"))])
        self.assertEqual(len(self.store.list_payments(self.cid)), 1)

    def test_reverse_via_wrong_contract_url_404_unchanged(self):
        pid = self.pay50000()
        for wrong in (999, self.other_cid):
            status, text = self.post(f"/contracts/{wrong}/payments/{pid}/reverse", {"reason": "wrong contract"})
            self.assertEqual(status, 404, text)
            self.assertFalse(self.store.list_payments(self.cid)[0]["reversed"])

    def test_correct_via_wrong_contract_url_404_unchanged(self):
        pid = self.pay50000()
        for wrong in (999, self.other_cid):
            status, text = self.post(
                f"/contracts/{wrong}/payments/{pid}/correct",
                {"reason": "wrong contract", f"alloc_{self.cl1}": "43000", f"alloc_{self.cl2}": "7000"},
            )
            self.assertEqual(status, 404, text)
            allocs = self.store.list_payments(self.cid)[0]["allocations"]
            self.assertEqual(
                [(a["claim_id"], a["amount"]) for a in allocs], [(self.cl1, D("35000")), (self.cl2, D("15000"))]
            )


if __name__ == "__main__":
    unittest.main()

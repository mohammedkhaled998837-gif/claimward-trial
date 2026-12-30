"""Concurrency and refusal-naming regressions.

- two processes, same sub-payment reference PAY-TWO 500 paid twice.
- raw IntegrityError instead of named refusal (claim event, supersede).
- decided claim event silently re-decided / re-lined.
- Io=1e-999 passes settings, Pc=1E+999, claim crashes raw.
"""

import os
import tempfile
import threading
import unittest
from decimal import Decimal

from claimward import domain
from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


def seed_sub_claim(store):
    app = App(store)
    form = dict(CONTRACT_FORM)
    form["csrf_token"] = [app.csrf_token]
    status, _, payload, headers = app.handle("POST", "/contracts", form, None)
    assert status == 303, payload.decode()
    cid = int(headers["Location"].rsplit("/", 1)[1])
    sub_id = store.create_subcontract(cid, {"code": "SUB-1"})
    claim_id = store.create_sub_claim(sub_id, "2027-01-01", "2027-01-31")
    store.set_sub_claim_status(claim_id, "certified", certified_date="2027-02-01")
    return cid, sub_id, claim_id


class TwoProcessPaymentTest(unittest.TestCase):
    def test_same_reference_two_stores_paid_once(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            path = os.path.join(tmp, "claimward.db")
            store_a = Store(path)
            _, _, claim_id = seed_sub_claim(store_a)
            store_b = Store(path)
            results, errors = [], []

            def pay(store):
                try:
                    results.append(store.add_sub_payment(claim_id, Decimal("500.00"), "2027-02-02", "PAY-TWO"))
                except Exception as exc:  # noqa: BLE001 - assert type below
                    errors.append(exc)

            threads = [threading.Thread(target=pay, args=(s,)) for s in (store_a, store_b) * 3]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            rows = store_a.list_sub_payments(claim_id)
            self.assertEqual([(r["reference"], r["amount"]) for r in rows], [("PAY-TWO", "500.00")])
            self.assertEqual(len(results), 1)
            self.assertEqual(len(errors), 5)
            for exc in errors:
                self.assertIsInstance(exc, ValueError, repr(exc))
                self.assertIn("PAY-TWO", str(exc))


class NamedRefusalTest(unittest.TestCase):
    def test_concurrent_claim_event_duplicate_named(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            path = os.path.join(tmp, "claimward.db")
            store_a = Store(path)
            cid, _, _ = seed_sub_claim(store_a)
            store_b = Store(path)
            fields = {"number": "CL-60", "event_start": "2027-02-01"}
            errors = []

            def create(store):
                try:
                    store.create_claim_event(cid, dict(fields))
                except Exception as exc:  # noqa: BLE001
                    errors.append(exc)

            threads = [threading.Thread(target=create, args=(s,)) for s in (store_a, store_b) * 3]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            self.assertEqual(len(store_a.list_claim_events(cid)), 1)
            self.assertEqual(len(errors), 5)
            for exc in errors:
                self.assertIsInstance(exc, ValueError, repr(exc))
                self.assertIn("CL-60", str(exc))

    def test_concurrent_supersede_named_refusal(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            path = os.path.join(tmp, "claimward.db")
            store_a = Store(path)
            _, _, claim_id = seed_sub_claim(store_a)
            store_b = Store(path)
            apps = [App(store_a), App(store_b)]
            outcomes = []

            def supersede(app):
                form = {"reason": ["correction"], "csrf_token": [app.csrf_token]}
                try:
                    status, _, payload, _ = app.handle("POST", f"/subclaims/{claim_id}/supersede", form, None)
                    outcomes.append((status, payload.decode()))
                except Exception as exc:  # noqa: BLE001
                    outcomes.append(("raised", repr(exc)))

            threads = [threading.Thread(target=supersede, args=(a,)) for a in apps * 2]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            statuses = [s for s, _ in outcomes]
            self.assertEqual(statuses.count(303), 1, outcomes)
            for status, text in outcomes:
                if status != 303:
                    self.assertEqual(status, 400, outcomes)
                    self.assertNotIn("IntegrityError", text)


class DecidedClaimTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def post(self, path, form):
        form = dict(form)
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def test_decided_event_not_redecided_or_relined(self):
        cid, _, _ = seed_sub_claim(self.store)
        eid = self.store.create_claim_event(cid, {"number": "CL-01", "event_start": "2027-02-01"})
        status, _, payload, _ = self.post(
            f"/claim-events/{eid}/decide",
            {
                "decision": ["partly"],
                "eot_days_granted": ["9"],
                "decision_date": ["2027-03-01"],
                "decision_reference": ["DEC-1"],
                "certified_amount": [""],
                "certified_in_claim": [""],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        # second decision refused by name, first stands
        status, _, payload, _ = self.post(
            f"/claim-events/{eid}/decide",
            {
                "decision": ["rejected"],
                "eot_days_granted": ["0"],
                "decision_date": ["2027-03-02"],
                "decision_reference": ["DEC-2"],
                "certified_amount": [""],
                "certified_in_claim": [""],
            },
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("reopen", payload.decode())
        ev = self.store.get_claim_event(eid)
        self.assertEqual((ev["decision"], ev["eot_days_granted"], ev["decision_reference"]), ("partly", 9, "DEC-1"))
        # prolongation line after decision refused, totals unchanged
        status, _, payload, _ = self.post(
            f"/claim-events/{eid}/lines",
            {
                "description_ar": ["طاقم"],
                "description_en": ["Staff"],
                "quantity": ["1"],
                "rate": ["100.00"],
                "assessed_quantity": ["1"],
                "assessed_rate": ["100.00"],
                "assessed_basis": ["as claimed"],
                "evidence_reference": ["EV-1"],
            },
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.list_claim_events(cid)[0]["lines"], [])
        # reopen with reason is the correction path; then decide works
        status, _, payload, _ = self.post(f"/claim-events/{eid}/reopen", {"reason": ["new decision letter DEC-2"]})
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(
            f"/claim-events/{eid}/decide",
            {
                "decision": ["rejected"],
                "eot_days_granted": ["0"],
                "decision_date": ["2027-03-02"],
                "decision_reference": ["DEC-2"],
                "certified_amount": [""],
                "certified_in_claim": [""],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        ev = self.store.get_claim_event(eid)
        self.assertEqual(ev["decision_reference"], "DEC-2")
        self.assertIn("DEC-1", ev["history"])
        self.assertIn("new decision letter DEC-2", ev["history"])


class TinyIndexTest(unittest.TestCase):
    def test_tiny_base_index_refused_by_name(self):
        with self.assertRaises(ValueError) as ctx:
            domain.price_factor(
                "0", [{"name": "Steel", "coefficient_b": "1", "base_index_io": "1e-999", "current_index_im": "1"}]
            )
        self.assertIn("Steel", str(ctx.exception))

    def test_absurd_ratio_refused_not_raw_crash(self):
        contract = {"price_adjustment_basis": "spd-gcc49-formula", "rounding_rule": "line_half_up_2"}
        with self.assertRaises(ValueError):
            domain.price_adjustment(
                contract,
                Decimal("100000.00"),
                "0",
                [
                    {
                        "name": "Steel",
                        "coefficient_b": "1",
                        "base_index_io": "0.000000001",
                        "current_index_im": "999999999999999",
                    }
                ],
            )

    def test_normal_factor_still_exact(self):
        pc = domain.price_factor(
            "0.15",
            [
                {"name": "Steel", "coefficient_b": "0.50", "base_index_io": "100", "current_index_im": "112"},
                {"name": "Labour", "coefficient_b": "0.35", "base_index_io": "200", "current_index_im": "210"},
            ],
        )
        self.assertEqual(pc, Decimal("1.0775"))


if __name__ == "__main__":
    unittest.main()

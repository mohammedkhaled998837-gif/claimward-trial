"""Atomic BOQ confirmation and payment recording.

BOQ confirm race x6, two copies, same preview: one winner, every
loser a named 400 (already applied / 0 imported), never raw
IntegrityError, items imported once.
Recording a payment with duplicate claim allocations must be refused
by name with nothing saved (no orphan payment, reference not burned);
payment + allocations are one transaction.
"""

import os
import tempfile
import threading
import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


def make_contract(app):
    form = dict(CONTRACT_FORM)
    form["csrf_token"] = [app.csrf_token]
    status, _, payload, headers = app.handle("POST", "/contracts", form, None)
    assert status == 303, payload.decode()
    return int(headers["Location"].rsplit("/", 1)[1])


class AtomicConfirmPaymentTest(unittest.TestCase):
    def test_boq_confirm_race_one_winner_named_losers(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            path = os.path.join(tmp, "claimward.db")
            stores = [Store(path), Store(path)]
            apps = [App(s) for s in stores]
            cid = make_contract(apps[0])
            form = {"encoding": ["utf-8"], "csrf_token": [apps[0].csrf_token]}
            status, _, payload, _ = apps[0].handle(
                "POST", f"/contracts/{cid}/import-boq", form, {"boq_file": ("boq.csv", BOQ_CSV)}
            )
            self.assertEqual(status, 200)
            preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]

            results, errors = [], []

            def run(index):
                app = apps[index % 2]
                try:
                    status, _, payload, _ = app.handle(
                        "POST",
                        f"/contracts/{cid}/import-boq/confirm",
                        {"preview_id": [preview_id], "csrf_token": [app.csrf_token]},
                        None,
                    )
                    results.append((status, payload.decode()))
                except Exception as exc:  # raw 500-class failure
                    errors.append(repr(exc))

            threads = [threading.Thread(target=run, args=(i,)) for i in range(6)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()

            self.assertEqual(errors, [])
            statuses = sorted(s for s, _ in results)
            self.assertEqual(statuses, [303, 400, 400, 400, 400, 400], results)
            for status, text in results:
                if status == 400:
                    self.assertIn("0 imported", text)
            self.assertEqual(len(stores[0].list_items(cid)), 3)

    def test_duplicate_allocations_refused_nothing_saved(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            store = Store(os.path.join(tmp, "claimward.db"))
            app = App(store)
            cid = make_contract(app)
            claim_id = store.create_claim(cid, "2026-01-01", "2026-01-31", False, 0, Decimal("0"), Decimal("0"), {})
            store.set_claim_status(
                claim_id, "submitted", snapshot={"summary": {"net_current": "93500"}}, submitted_date="2026-02-01"
            )
            store.set_claim_status(
                claim_id,
                "certified",
                certified_snapshot={"summary": {"net_current": "93500"}},
                certificate_date="2026-02-05",
            )

            with self.assertRaises(ValueError) as caught:
                store.record_payment(
                    cid,
                    "PAY-DUPALLOC",
                    "2026-02-10",
                    Decimal("100000"),
                    [(claim_id, Decimal("50000")), (claim_id, Decimal("50000"))],
                )
            self.assertIn("duplicate", str(caught.exception).lower())
            self.assertEqual(store.list_payments(cid), [])

            # Reference was not burned: a correct payment reuses it.
            payment_id = store.record_payment(
                cid, "PAY-DUPALLOC", "2026-02-10", Decimal("93500"), [(claim_id, Decimal("93500"))]
            )
            self.assertTrue(payment_id)
            payments = store.list_payments(cid)
            self.assertEqual(len(payments), 1)
            self.assertEqual(len(payments[0]["allocations"]), 1)

            # Same guard on allocation correction.
            with self.assertRaises(ValueError):
                store.correct_allocation(
                    payment_id, [(claim_id, Decimal("46750")), (claim_id, Decimal("46750"))], "split twice by mistake"
                )
            payments = store.list_payments(cid)
            self.assertEqual(payments[0]["allocations"][0]["amount"], Decimal("93500"))


if __name__ == "__main__":
    unittest.main()

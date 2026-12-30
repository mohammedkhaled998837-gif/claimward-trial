"""Atomic claim status transitions under concurrency.

Two copies of the program on one database file submit/certify the
same claim at once: both won, audit duplicated, frozen snapshot and
certificate date were last-writer-wins. The status transition itself
must be atomic: exactly one winner, every loser a named refusal, and
the stored snapshot/date are the winner's.
"""

import os
import tempfile
import threading
import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


def seed_claim(store):
    app = App(store)
    form = dict(CONTRACT_FORM)
    form["csrf_token"] = [app.csrf_token]
    status, _, payload, headers = app.handle("POST", "/contracts", form, None)
    assert status == 303, payload.decode()
    cid = int(headers["Location"].rsplit("/", 1)[1])
    claim_id = store.create_claim(cid, "2027-01-01", "2027-01-31", False, 0, Decimal("0"), Decimal("0"), {})
    return cid, claim_id


def race(stores, fn):
    wins, refusals = [], []

    def run(index, store):
        try:
            fn(index, store)
            wins.append(index)
        except ValueError as exc:
            refusals.append((index, str(exc)))

    threads = [threading.Thread(target=run, args=(i, stores[i % 2])) for i in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return wins, refusals


class AtomicClaimStatusTest(unittest.TestCase):
    def test_two_stores_submit_and_certify_one_winner_each(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            path = os.path.join(tmp, "claimward.db")
            store_a, store_b = Store(path), Store(path)
            _, claim_id = seed_claim(store_a)

            wins, refusals = race(
                (store_a, store_b),
                lambda i, s: s.set_claim_status(
                    claim_id,
                    "submitted",
                    snapshot={"summary": {"net_current": str(i)}},
                    submitted_date=f"2027-02-0{i + 1}",
                ),
            )
            self.assertEqual(len(wins), 1, (wins, refusals))
            self.assertEqual(len(refusals), 5)
            for _, message in refusals:
                self.assertIn("submitted", message)
                self.assertIn("draft", message)
            claim = store_a.get_claim(claim_id)
            self.assertEqual(claim["status"], "submitted")
            self.assertEqual(claim["submitted_date"], f"2027-02-0{wins[0] + 1}")
            self.assertIn(f'"net_current": "{wins[0]}"', claim["snapshot_json"])

            wins, refusals = race(
                (store_a, store_b),
                lambda i, s: s.set_claim_status(
                    claim_id,
                    "certified",
                    certified_snapshot={"summary": {"net_current": str(i)}},
                    certificate_date=f"2027-03-0{i + 1}",
                ),
            )
            self.assertEqual(len(wins), 1, (wins, refusals))
            self.assertEqual(len(refusals), 5)
            for _, message in refusals:
                self.assertIn("certified", message)
                self.assertIn("submitted", message)
            claim = store_a.get_claim(claim_id)
            self.assertEqual(claim["status"], "certified")
            self.assertEqual(claim["certificate_date"], f"2027-03-0{wins[0] + 1}")
            self.assertIn(f'"net_current": "{wins[0]}"', claim["certified_snapshot_json"])

    def test_wrong_state_and_missing_claim_refused_by_name(self):
        store = Store(":memory:")
        _, claim_id = seed_claim(store)
        with self.assertRaises(ValueError) as ctx:
            store.set_claim_status(claim_id, "certified", certified_snapshot={}, certificate_date="2027-03-01")
        self.assertIn("draft", str(ctx.exception))
        self.assertEqual(store.get_claim(claim_id)["status"], "draft")
        with self.assertRaises(ValueError):
            store.set_claim_status(999999, "submitted", snapshot={}, submitted_date="2027-02-01")


if __name__ == "__main__":
    unittest.main()

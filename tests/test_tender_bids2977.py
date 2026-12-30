"""Subcontractor tender comparison: bids the engineer enters per work
package, compliance declared by the leader, lowest / lowest-compliant
flagged, award declared with a reason.  No compliance judgement and
no award rule is invented by the program.

Hand calculation (sheet 2977): package Masonry, EGP.
A 1,200,000 compliant; B 1,050,000 non-compliant; C 1,140,000
compliant.  Lowest overall B 1,050,000 (non-compliant).  Lowest
compliant C 1,140,000.  A above lowest compliant by 60,000 =
5.26%; C difference 0; B difference -90,000.  Award C, then awarding
A is refused naming C; unaward C, award A works.  Cancel B ->
lowest overall C; restore B -> lowest overall B again.
"""

import unittest
from decimal import Decimal
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

D = Decimal


class TenderBidsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)
        headers = self.ok("/contracts", dict(CONTRACT_FORM))
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self) -> None:
        self.store.close()

    def post(self, path: str, form: dict[str, Any] | None = None) -> Any:
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form)

    def ok(self, path: str, form: dict[str, Any] | None = None) -> Any:
        status, _, payload, headers = self.post(path, form)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def add(self, bidder: str, amount: str, compliance: str, **over: str) -> None:
        form = {
            "package": ["Masonry"],
            "bidder": [bidder],
            "bid_amount": [amount],
            "currency": ["EGP"],
            "compliance": [compliance],
            "validity_date": ["2027-03-01"],
            "notes": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        self.ok(f"/contracts/{self.cid}/tender-bids", form)

    def bid(self, bidder: str) -> dict[str, Any]:
        return next(b for b in self.store.list_tender_bids(self.cid) if b["bidder"] == bidder)

    def test_tender_hand_calc(self) -> None:
        self.add("Alpha Build", "1200000", "compliant")
        self.add("Beta Works", "1050000", "non_compliant")
        self.add("Cairo Masonry", "1140000", "compliant")
        totals = self.store.tender_bid_totals(self.cid)
        self.assertEqual(totals["standing"], 3)
        self.assertEqual(totals["compliant"], 2)
        self.assertEqual(totals["non_compliant"], 1)
        pkg = totals["packages"][("Masonry", "EGP")]
        self.assertEqual(pkg["lowest_overall"], "Beta Works")
        self.assertEqual(pkg["lowest_overall_amount"], D("1050000"))
        self.assertEqual(pkg["lowest_compliant"], "Cairo Masonry")
        self.assertEqual(pkg["lowest_compliant_amount"], D("1140000"))
        alpha, beta, cairo = self.bid("Alpha Build"), self.bid("Beta Works"), self.bid("Cairo Masonry")
        self.assertEqual(alpha["diff_from_lowest_compliant"], D("60000"))
        self.assertEqual(alpha["diff_percent"], D("5.26"))
        self.assertEqual(cairo["diff_from_lowest_compliant"], D("0"))
        self.assertEqual(beta["diff_from_lowest_compliant"], D("-90000"))
        self.assertTrue(beta["is_lowest_overall"])
        self.assertTrue(cairo["is_lowest_compliant"])
        self.assertFalse(alpha["is_lowest_overall"])

        # Award is leader-declared with a reason; one standing award
        # per package, the second is refused naming the awarded bidder.
        self.ok(f"/tender-bids/{cairo['id']}/award", {"reason": ["lowest compliant, programme accepted"]})
        status, _, payload, _ = self.post(f"/tender-bids/{alpha['id']}/award", {"reason": ["changed mind"]})
        self.assertEqual(status, 400)
        self.assertIn("Cairo Masonry", payload.decode())
        self.assertFalse(self.bid("Alpha Build")["awarded"])
        self.ok(f"/tender-bids/{cairo['id']}/unaward", {"reason": ["award letter not issued yet"]})
        self.ok(f"/tender-bids/{alpha['id']}/award", {"reason": ["Cairo withdrew verbally, recorded"]})
        self.assertTrue(self.bid("Alpha Build")["awarded"])

        # Cancel/restore moves the lowest-overall flag, nothing double.
        self.ok(f"/tender-bids/{beta['id']}/cancel", {"reason": ["bid withdrawn by letter"]})
        pkg = self.store.tender_bid_totals(self.cid)["packages"][("Masonry", "EGP")]
        self.assertEqual(pkg["lowest_overall"], "Cairo Masonry")
        self.ok(f"/tender-bids/{beta['id']}/restore", {"reason": ["withdrawal letter was for another package"]})
        pkg = self.store.tender_bid_totals(self.cid)["packages"][("Masonry", "EGP")]
        self.assertEqual(pkg["lowest_overall"], "Beta Works")

        # Screen + CSV carry the flags and differences.
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/tender-bids", {})
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("Beta Works", text)
        self.assertIn("lowest compliant", text)
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/tender-bids.csv", {})
        self.assertEqual(status, 200)
        csv_text = payload.decode("utf-8-sig")
        self.assertIn("Alpha Build", csv_text)
        self.assertIn("60000", csv_text)

    def test_refusals_store_nothing(self) -> None:
        self.add("Alpha Build", "1200000", "compliant")
        before = len(self.store.list_tender_bids(self.cid))
        bad_forms = [
            # same bidder again in the package, case variant
            {
                "package": ["Masonry"],
                "bidder": ["alpha build"],
                "bid_amount": ["1"],
                "currency": ["EGP"],
                "compliance": ["compliant"],
                "validity_date": [""],
                "notes": [""],
            },
            # blank amount / currency / compliance not chosen
            {
                "package": ["Masonry"],
                "bidder": ["Delta"],
                "bid_amount": [""],
                "currency": ["EGP"],
                "compliance": ["compliant"],
                "validity_date": [""],
                "notes": [""],
            },
            {
                "package": ["Masonry"],
                "bidder": ["Delta"],
                "bid_amount": ["10"],
                "currency": [""],
                "compliance": ["compliant"],
                "validity_date": [""],
                "notes": [""],
            },
            {
                "package": ["Masonry"],
                "bidder": ["Delta"],
                "bid_amount": ["10"],
                "currency": ["EGP"],
                "compliance": [""],
                "validity_date": [""],
                "notes": [""],
            },
            # negative amount
            {
                "package": ["Masonry"],
                "bidder": ["Delta"],
                "bid_amount": ["-5"],
                "currency": ["EGP"],
                "compliance": ["compliant"],
                "validity_date": [""],
                "notes": [""],
            },
        ]
        for form in bad_forms:
            status, _, payload, _ = self.post(f"/contracts/{self.cid}/tender-bids", form)
            self.assertEqual(status, 400, payload.decode())
        self.assertEqual(len(self.store.list_tender_bids(self.cid)), before)

    def test_correct_bid_with_reason(self) -> None:
        self.add("Alpha Build", "1200000", "compliant")
        self.add("Cairo Masonry", "1140000", "compliant")
        alpha = self.bid("Alpha Build")
        self.ok(
            f"/tender-bids/{alpha['id']}/correct",
            {"bid_amount": ["1100000"], "compliance": ["compliant"], "reason": ["arithmetic correction agreed"]},
        )
        pkg = self.store.tender_bid_totals(self.cid)["packages"][("Masonry", "EGP")]
        self.assertEqual(pkg["lowest_compliant"], "Alpha Build")
        self.assertIn("1200000 -> 1100000", self.bid("Alpha Build")["history"])

    def test_case_variant_package_and_currency_compare_together(self) -> None:
        # "Glass"/"EGP" and "glass"/"egp" are one package (the
        # duplicate and award checks already treat them so), so the
        # lowest-compliant comparison must span both spellings:
        # G2 400 is lowest compliant, G1 500 differs by +100 = +25%.
        self.add("G1", "500", "compliant", package="Glass")
        self.add("G2", "400", "compliant", package="glass", currency="egp")
        self.assertTrue(self.bid("G2")["is_lowest_compliant"])
        self.assertEqual(self.bid("G1")["diff_from_lowest_compliant"], D("100"))
        self.assertEqual(self.bid("G1")["diff_percent"], D("25.00"))
        packages = self.store.tender_bid_totals(self.cid)["packages"]
        self.assertEqual(len(packages), 1)
        pkg = next(iter(packages.values()))
        self.assertEqual(pkg["bids"], 2)
        self.assertEqual(pkg["lowest_compliant"], "G2")

    def test_extreme_ratio_percent_does_not_crash(self) -> None:
        # A tiny compliant bid against a near-maximum one: the
        # percent difference is enormous but must still be shown,
        # never crash the list after the bid was recorded.
        self.add("T1", "0.000000000000001", "compliant", package="Tiny")
        self.add("T2", "999999999999999", "compliant", package="Tiny")
        t2 = self.bid("T2")
        self.assertIsNotNone(t2["diff_percent"])
        self.assertGreater(t2["diff_percent"], 0)
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/tender-bids", {})
        self.assertEqual(status, 200, payload.decode())


if __name__ == "__main__":
    unittest.main()

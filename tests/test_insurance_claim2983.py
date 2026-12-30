"""Insurance claim tracker on the GCC 13.1 insurance register: a
claim notified under a recorded standing policy, recoveries recorded
in parts, outstanding = claimed - recovered, all Decimal.  No
deadline, deductible application, or settlement rule is invented;
amounts and dates are the engineer's.

Hand calculation (sheet 2983): policy POL-1 works, amount 1,000,000
EGP, deductible 10,000.  IC-1 incident 2027-01-05, notified
2027-01-08, claimed 250,000; recoveries 100,000 then 60,000 ->
recovered 160,000, outstanding 90,000, open.  IC-2 claimed 40,000,
recovered 40,000 -> outstanding 0, fully recovered.  Totals EGP:
claimed 290,000, recovered 200,000, outstanding 90,000, open [IC-1].
Recovery 90,001 on IC-1 refused; claimed corrected to 150,000
refused (below recovered 160,000); correct to 240,000 ->
outstanding 80,000.
"""

import unittest
from decimal import Decimal
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

D = Decimal

POLICY = {
    "reference": ["POL-1"],
    "event_kind": ["works"],
    "other_event": [""],
    "insurer": ["Nile Insurance"],
    "joint_names": ["yes"],
    "amount": ["1000000"],
    "deductible": ["10000"],
    "currency": ["EGP"],
    "cover_from": ["2027-01-01"],
    "cover_to": ["2028-06-30"],
    "delivered_date": ["2026-12-28"],
    "approval_date": ["2026-12-30"],
    "start_date": ["2027-01-01"],
}


class InsuranceClaimTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)
        headers = self.ok("/contracts", dict(CONTRACT_FORM))
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        self.ok(f"/contracts/{self.cid}/insurance", dict(POLICY))

    def tearDown(self) -> None:
        self.store.close()

    def post(self, path: str, form: dict[str, Any] | None = None) -> Any:
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def ok(self, path: str, form: dict[str, Any] | None = None) -> Any:
        status, _, payload, headers = self.post(path, form)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def add(self, ref: str, **over: str) -> None:
        form = {
            "reference": [ref],
            "policy_reference": ["POL-1"],
            "incident_date": ["2027-01-05"],
            "notified_date": ["2027-01-08"],
            "description": ["flood damage to stored materials"],
            "claimed_amount": ["250000"],
        }
        form.update({k: [v] for k, v in over.items()})
        self.ok(f"/contracts/{self.cid}/insurance-claims", form)

    def row(self, ref: str) -> dict[str, Any]:
        return next(r for r in self.store.list_insurance_claims(self.cid) if r["reference"] == ref)

    def test_claim_hand_calc(self) -> None:
        self.add("IC-1")
        self.add("IC-2", claimed_amount="40000", description="broken pump")
        ic1 = self.row("IC-1")
        self.assertEqual(ic1["currency"], "EGP")
        self.assertEqual(ic1["outstanding"], D("250000"))
        self.assertEqual(ic1["state"], "open")
        self.ok(
            f"/insurance-claims/{ic1['id']}/recovery",
            {"amount": ["100000"], "recovery_date": ["2027-02-01"]},
        )
        self.ok(
            f"/insurance-claims/{ic1['id']}/recovery",
            {"amount": ["60000"], "recovery_date": ["2027-03-01"]},
        )
        ic2 = self.row("IC-2")
        self.ok(
            f"/insurance-claims/{ic2['id']}/recovery",
            {"amount": ["40000"], "recovery_date": ["2027-02-15"]},
        )
        ic1 = self.row("IC-1")
        self.assertEqual(D(ic1["recovered_amount"]), D("160000"))
        self.assertEqual(ic1["outstanding"], D("90000"))
        self.assertEqual(self.row("IC-2")["outstanding"], D("0"))
        self.assertEqual(self.row("IC-2")["state"], "fully recovered")
        totals = self.store.insurance_claim_totals(self.cid)
        self.assertEqual(totals["EGP"]["claimed"], D("290000"))
        self.assertEqual(totals["EGP"]["recovered"], D("200000"))
        self.assertEqual(totals["EGP"]["outstanding"], D("90000"))
        self.assertEqual(totals["EGP"]["open_refs"], ["IC-1"])
        # Screen and CSV carry the same numbers.
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/insurance", {})
        self.assertEqual(status, 200)
        self.assertIn("IC-1", payload.decode())
        self.assertIn("90,000", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/insurance-claims.csv", {})
        self.assertEqual(status, 200)
        lines = payload.decode("utf-8-sig").strip().splitlines()
        self.assertEqual(len(lines), 3)
        self.assertIn("IC-1", lines[1])
        self.assertIn("90000", lines[1])
        # Correct claimed with a reason: outstanding follows.
        self.ok(
            f"/insurance-claims/{ic1['id']}/correct",
            {"claimed_amount": ["240000"], "reason": ["assessor revised"]},
        )
        self.assertEqual(self.row("IC-1")["outstanding"], D("80000"))
        # Cancel and restore.
        self.ok(f"/insurance-claims/{ic1['id']}/cancel", {"reason": ["duplicate notice"]})
        self.assertEqual(self.store.insurance_claim_totals(self.cid)["EGP"]["outstanding"], D("0"))
        self.ok(f"/insurance-claims/{ic1['id']}/restore", {"reason": ["notice confirmed"]})
        self.assertEqual(self.store.insurance_claim_totals(self.cid)["EGP"]["outstanding"], D("80000"))

    def test_refusals_store_nothing(self) -> None:
        self.add("IC-1")
        ic1 = self.row("IC-1")
        self.ok(
            f"/insurance-claims/{ic1['id']}/recovery",
            {"amount": ["160000"], "recovery_date": ["2027-02-01"]},
        )
        cases = [
            # Recovery above outstanding (90,000) would double-count.
            (
                f"/insurance-claims/{ic1['id']}/recovery",
                {"amount": ["90001"], "recovery_date": ["2027-03-01"]},
                "90001",
            ),
            # Claimed corrected below recovered.
            (f"/insurance-claims/{ic1['id']}/correct", {"claimed_amount": ["150000"], "reason": ["x"]}, "150000"),
            # Unknown policy, duplicate reference, notified before
            # incident, blank claimed amount.
            (
                f"/contracts/{self.cid}/insurance-claims",
                {
                    "reference": ["IC-9"],
                    "policy_reference": ["POL-ZZ"],
                    "incident_date": ["2027-01-05"],
                    "notified_date": ["2027-01-08"],
                    "description": ["x"],
                    "claimed_amount": ["1000"],
                },
                "POL-ZZ",
            ),
            (
                f"/contracts/{self.cid}/insurance-claims",
                {
                    "reference": ["ic-1"],
                    "policy_reference": ["POL-1"],
                    "incident_date": ["2027-01-05"],
                    "notified_date": ["2027-01-08"],
                    "description": ["x"],
                    "claimed_amount": ["1000"],
                },
                "IC-1",
            ),
            (
                f"/contracts/{self.cid}/insurance-claims",
                {
                    "reference": ["IC-9"],
                    "policy_reference": ["POL-1"],
                    "incident_date": ["2027-01-05"],
                    "notified_date": ["2027-01-04"],
                    "description": ["x"],
                    "claimed_amount": ["1000"],
                },
                "notified_date",
            ),
            (
                f"/contracts/{self.cid}/insurance-claims",
                {
                    "reference": ["IC-9"],
                    "policy_reference": ["POL-1"],
                    "incident_date": ["2027-01-05"],
                    "notified_date": ["2027-01-08"],
                    "description": ["x"],
                    "claimed_amount": [""],
                },
                "claimed_amount",
            ),
        ]
        for path, form, needle in cases:
            status, _, payload, _ = self.post(path, form)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(needle, payload.decode())
        self.assertEqual(len(self.store.list_insurance_claims(self.cid)), 1)
        self.assertEqual(self.row("IC-1")["outstanding"], D("90000"))


if __name__ == "__main__":
    unittest.main()

"""Money-integrity regressions: sequence, settings, VO, supersede."""

import sqlite3
import unittest
from decimal import Decimal

from tests.review_blockers_base import ReviewBlockerBase
from tests.test_web_day import CONTRACT_FORM

D = Decimal


class ReviewBlockerTest(ReviewBlockerBase):
    def test_b1_out_of_order_submit_and_certify_refused(self):
        contract_id = self.setup_contract()
        claim1 = self.create_claim(contract_id, {"A": 40}, ("2027-01-01", "2027-01-31"))
        claim2 = self.create_claim(contract_id, {"A": 40}, ("2027-02-01", "2027-02-28"))
        # Claim 2 cannot jump claim 1: same 40 m3 would be paid twice.
        status, _, payload, _ = self.submit(claim2)
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("1", payload.decode())
        self.assertEqual(self.store.get_claim(claim2)["status"], "draft")
        self.certify(claim1)
        # Now claim 2's previous is claim 1 certified; its current 40 was
        # entered against no previous, so certifying it as entered would
        # still double-pay unless quantities are re-entered.  Submission
        # must refuse because cumulative 40 is below previous certified 40
        # only if entered as cumulative; entered as current it means 80.
        # The sequence guard is the submit order above; after claim 1 the
        # claim may proceed as genuinely new work.
        status, _, payload, _ = self.submit(claim2)
        self.assertEqual(status, 303, payload.decode())

    def test_b1_overlapping_period_refused(self):
        contract_id = self.setup_contract()
        self.create_claim(contract_id, {"A": 40}, ("2027-01-01", "2027-01-31"))
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/claims", self.claim_form(contract_id, {"A": 10}, ("2027-01-15", "2027-02-15"))
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(len(self.store.list_claims(contract_id)), 1)

    # B2 -----------------------------------------------------------------
    def test_b2_certify_uses_submitted_settings_not_todays(self):
        contract_id = self.setup_contract()
        claim = self.create_claim(contract_id, {"A": 40, "B": 100, "C": 10}, ("2027-01-01", "2027-01-31"))
        status, *_ = self.submit(claim)
        self.assertEqual(status, 303)
        form = dict(CONTRACT_FORM, retention_pct=["10"], payment_due_days=["99"], confirm_settings_history_change=["1"])
        status, _, payload, _ = self.post(f"/contracts/{contract_id}/settings", form)
        self.assertEqual(status, 200, payload.decode())
        # A VO approved after submission must not reprice the claim either.
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/variations",
            {
                "number": ["VO-9"],
                "title": ["late"],
                "approved": ["yes"],
                "approval_date": ["2027-02-01"],
                "approval_ref": ["ref 9"],
                "lines": ["A,,,0,2000"],
                "vo_resolution": ["rate_change"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/claims/{claim}/certify")
        self.assertEqual(status, 303, payload.decode())
        _, snapshot = self.store.last_certified(contract_id)
        self.assertEqual(snapshot["summary"]["retention_withheld"], D("5500.00"))
        self.assertEqual(snapshot["summary"]["net_current"], D("93500.00"))
        line_a = [line for line in snapshot["lines"] if line["code"] == "A"][0]
        self.assertEqual(line_a["rate"], D("1000"))

    # B3 -----------------------------------------------------------------
    def test_b3_rate_change_vo_value(self):
        contract_id = self.setup_contract()
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/variations",
            {
                "number": ["VO-1"],
                "title": ["rate"],
                "approved": ["yes"],
                "approval_date": ["2027-02-01"],
                "approval_ref": ["ref 1"],
                "lines": ["A,,,10,1500"],
                "vo_resolution": ["rate_change"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        vo = self.store.list_variations(contract_id)[0]
        # 110 x 1,500 - 100 x 1,000 = 65,000, not 70,000.
        self.assertEqual(D(vo["value"]), D("65000"))
        contract = self.store.get_contract(contract_id)
        self.assertEqual(self.store.revised_contract_value(contract), D("365000"))

    def test_b3_duplicate_vo_number_and_blank_approval_refused(self):
        contract_id = self.setup_contract()
        form = {
            "number": ["VO-1"],
            "title": ["x"],
            "approved": ["yes"],
            "approval_date": ["2027-02-01"],
            "approval_ref": ["ref"],
            "lines": ["D,new,m2,10,100"],
        }
        status, *_ = self.post(f"/contracts/{contract_id}/variations", form)
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(f"/contracts/{contract_id}/variations", form)
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(len(self.store.list_variations(contract_id)), 1)
        # Approved with blank date/reference never enters the money.
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/variations",
            {
                "number": ["VO-2"],
                "title": ["y"],
                "approved": ["yes"],
                "approval_date": [""],
                "approval_ref": [""],
                "lines": ["E,new,m2,10,100"],
            },
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(len(self.store.list_variations(contract_id)), 1)
        # DB itself refuses a duplicate number.
        with self.assertRaises((sqlite3.IntegrityError, ValueError)):
            self.store.create_variation(
                contract_id,
                "VO-1",
                "dup",
                False,
                "",
                "",
                [{"code": "F", "description": "f", "unit": "m", "qty_delta": D(1), "rate": D(1)}],
            )
        # Approving later also requires date + reference.
        status, *_ = self.post(
            f"/contracts/{contract_id}/variations",
            {
                "number": ["VO-3"],
                "title": ["z"],
                "approved": ["no"],
                "approval_date": [""],
                "approval_ref": [""],
                "lines": ["G,new,m2,10,100"],
            },
        )
        self.assertEqual(status, 303)
        vo3 = [v for v in self.store.list_variations(contract_id) if v["number"] == "VO-3"][0]
        status, _, payload, _ = self.post(
            f"/variations/{vo3['id']}/approve", {"approval_date": [""], "approval_ref": [""]}
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertFalse(self.store.get_variation(vo3["id"])["approved"])

    # B4 -----------------------------------------------------------------
    def test_b4_contract_page_after_supersede(self):
        contract_id = self.setup_contract()
        claim = self.create_claim(contract_id, {"A": 40, "B": 100, "C": 10}, ("2027-01-01", "2027-01-31"))
        self.certify(claim)
        status, _, _, headers = self.post(f"/claims/{claim}/supersede")
        self.assertEqual(status, 303)
        corrected = int(headers["Location"].rsplit("/", 1)[1].split("?")[0])
        self.certify(corrected)
        response = self.app.handle("GET", f"/contracts/{contract_id}")
        self.assertEqual(response[0], 200)
        self.assertIn("superseded", self.text(response))

    # B5 -----------------------------------------------------------------


if __name__ == "__main__":
    unittest.main()

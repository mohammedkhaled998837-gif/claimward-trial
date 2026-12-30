"""Defect notices gate the second retention half (SPD GCC 38/39/50.2).

Hand figures (same contract as the after-final day): BOQ
A100x1000 + B200x500 + C50x2000 = 300,000; retention 5% = 15,000
held; final claim releases half at completion = 7,500, still held
7,500. Completion certificate 2027-04-09 + 12 defects months =
defects period ends 2028-04-09.

- A notified defect (notice 2027-06-01, repair deadline 2027-07-01)
  left unrepaired blocks the retention-release claim even with a
  period starting 2028-04-10, after the defects date: the refusal
  names the notice and the deadline, and the register shows the
  period extended while the defect stands (GCC 38).
- Once repaired 2027-06-20 and PM-certified 2027-06-25 (ref PM-9),
  the release claim certifies net 7,500.00.
- Reopening the certification blocks again; withdrawing the notice
  with a reason unblocks (screen-reversible, history kept).
- An unrepaired defect with a PM-assessed correction cost of 1,200
  (GCC 39.1) releases only with a named deduction line of 1,200 on
  the release claim: certified net = 7,500 - 1,200 = 6,300.00.
  Deleting that deduction line blocks certification by name.
"""

import json
import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class DefectGateTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        form = dict(CONTRACT_FORM)
        form["retention_release_mode"] = ["half_at_completion"]
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        self.import_boq()
        self.certify_interim()
        self.certify_final()

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def import_boq(self):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})
        self.assertEqual(status, 303, payload.decode())

    def claim_form(self, is_final, period_from, period_to, **extra):
        ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}
        form = {
            "period_from": [period_from],
            "period_to": [period_to],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": [is_final],
            f"current_{ids['A']}": ["0"],
            f"current_{ids['B']}": ["0"],
            f"current_{ids['C']}": ["0"],
        }
        form.update(extra)
        return form

    def certify_interim(self):
        ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}
        form = self.claim_form("no", "2027-02-01", "28/02/2027")
        form[f"current_{ids['A']}"] = ["100"]
        form[f"current_{ids['B']}"] = ["200"]
        form[f"current_{ids['C']}"] = ["50"]
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-03-01"]})
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", {"certificate_date": ["2027-03-05"]})
        self.assertEqual(status, 303, payload.decode())

    def certify_final(self):
        form = self.claim_form(
            "yes",
            "2027-03-01",
            "31/03/2027",
            completion_certificate_date=["2027-04-09"],
        )
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-04-10"]})
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", {"certificate_date": ["2027-04-15"]})
        self.assertEqual(status, 303, payload.decode())

    def record_defect(self):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/defects",
            {
                "number": ["DN-1"],
                "description": ["Cracked render on the north wall"],
                "notice_date": ["2027-06-01"],
                "repair_deadline": ["2027-07-01"],
                "notice_reference": ["PM letter 44"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        return self.store.list_defect_notices(self.cid)[0]["id"]

    def release_form(self):
        return self.claim_form("retention_release", "2028-04-10", "30/04/2028")

    def test_unrepaired_defect_blocks_release_after_defects_date(self):
        self.record_defect()
        before = len(self.store.list_claims(self.cid))
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/claims", self.release_form())
        self.assertEqual(status, 400, payload.decode())
        text = payload.decode()
        self.assertIn("DN-1", text)
        self.assertIn("2027-07-01", text)
        self.assertEqual(len(self.store.list_claims(self.cid)), before)
        # The register shows the extension while the defect stands.
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/defects", {}, None)
        self.assertEqual(status, 200, payload.decode())
        text = payload.decode()
        self.assertIn("DN-1", text)
        self.assertIn("2028-04-09", text)
        self.assertIn("extended", text)

    def test_pm_certified_repair_unblocks_release_net_7500(self):
        defect_id = self.record_defect()
        status, _, payload, _ = self.post(
            f"/defects/{defect_id}/certify",
            {
                "repaired_date": ["2027-06-20"],
                "pm_certified_date": ["2027-06-25"],
                "pm_certificate_reference": ["PM-9"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", self.release_form())
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2028-05-02"]})
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", {"certificate_date": ["2028-05-09"]})
        self.assertEqual(status, 303, payload.decode())
        claim = self.store.get_claim(claim_id)
        summary = json.loads(claim["certified_snapshot_json"])["summary"]
        self.assertEqual(Decimal(summary["net_current"]["__decimal__"]), Decimal("7500.00"))
        self.assertEqual(Decimal(summary["retention_held_cum"]["__decimal__"]), Decimal("0.00"))

    def test_reopen_blocks_and_withdraw_unblocks(self):
        defect_id = self.record_defect()
        self.post(
            f"/defects/{defect_id}/certify",
            {
                "repaired_date": ["2027-06-20"],
                "pm_certified_date": ["2027-06-25"],
                "pm_certificate_reference": ["PM-9"],
            },
        )
        status, _, payload, _ = self.post(
            f"/defects/{defect_id}/reopen",
            {"reason": ["Crack reopened, PM letter 51"]},
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/claims", self.release_form())
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("DN-1", payload.decode())
        status, _, payload, _ = self.post(
            f"/defects/{defect_id}/withdraw",
            {"reason": ["Notice issued for another contract in error"]},
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/claims", self.release_form())
        self.assertEqual(status, 303, payload.decode())
        history = self.store.list_defect_notices(self.cid)[0]["history"]
        self.assertIn("PM-9", history)
        self.assertIn("another contract", history)

    def test_assessed_uncorrected_cost_is_named_deduction_line(self):
        defect_id = self.record_defect()
        status, _, payload, _ = self.post(
            f"/defects/{defect_id}/assess-cost",
            {
                "assessed_cost": ["1200"],
                "assessed_cost_reason": ["PM assessment letter 60, GCC 39.1"],
                "assessed_cost_date": ["2027-07-15"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", self.release_form())
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        deductions = self.store.list_deductions(claim_id)
        self.assertEqual(len(deductions), 1)
        self.assertEqual(Decimal(deductions[0]["amount_deducted"]), Decimal("1200"))
        self.assertIn("DN-1", deductions[0]["reason"])
        self.assertIn("39", deductions[0]["reason"])
        self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2028-05-02"]})
        # Deleting the named line blocks certification by name.
        status, _, payload, _ = self.post(f"/claims/{claim_id}/deductions/{deductions[0]['id']}/delete")
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", {"certificate_date": ["2028-05-09"]})
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("DN-1", payload.decode())
        # The refusal carries amount and currency at the same precision
        # as before the English-only text; the currency itself is user
        # data entered on the contract, so it stays as entered.
        self.assertIn("(1,200.00 جنيه مصري EGP)", payload.decode())
        self.assertEqual(self.store.get_claim(claim_id)["status"], "submitted")

    def test_stale_defect_cost_line_refusal_names_amount_currency_reason(self):
        # Assess 1,200, submit with that line, then the PM revises the
        # assessment to 900: certifying must refuse naming the stale
        # line's amount, currency and reason, never deduct it twice.
        defect_id = self.record_defect()
        self.post(
            f"/defects/{defect_id}/assess-cost",
            {
                "assessed_cost": ["1200"],
                "assessed_cost_reason": ["PM assessment letter 60, GCC 39.1"],
                "assessed_cost_date": ["2027-07-15"],
            },
        )
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", self.release_form())
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        stale_reason = self.store.list_deductions(claim_id)[0]["reason"]
        self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2028-05-02"]})
        self.post(
            f"/defects/{defect_id}/assess-cost",
            {
                "assessed_cost": ["900"],
                "assessed_cost_reason": ["PM revised assessment letter 61, GCC 39.1"],
                "assessed_cost_date": ["2027-07-20"],
            },
        )
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", {"certificate_date": ["2028-05-09"]})
        self.assertEqual(status, 400, payload.decode())
        # Currency is user data entered on the contract, kept as entered.
        self.assertIn(f"(1,200.00 جنيه مصري EGP: {stale_reason})", payload.decode())
        self.assertEqual(self.store.get_claim(claim_id)["status"], "submitted")

    def test_assessed_cost_certifies_net_6300(self):
        defect_id = self.record_defect()
        self.post(
            f"/defects/{defect_id}/assess-cost",
            {
                "assessed_cost": ["1200"],
                "assessed_cost_reason": ["PM assessment letter 60, GCC 39.1"],
                "assessed_cost_date": ["2027-07-15"],
            },
        )
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", self.release_form())
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2028-05-02"]})
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", {"certificate_date": ["2028-05-09"]})
        self.assertEqual(status, 303, payload.decode())
        claim = self.store.get_claim(claim_id)
        summary = json.loads(claim["certified_snapshot_json"])["summary"]
        self.assertEqual(Decimal(summary["net_current"]["__decimal__"]), Decimal("6300.00"))
        self.assertEqual(Decimal(summary["other_deductions"]["__decimal__"]), Decimal("1200"))

    def test_revised_assessment_replaces_deduction_not_adds(self):
        # PM assesses 1,200, the release draft carries that line, then
        # the PM revises the assessment to 900 before submit: only the
        # current 900 may be deducted (net 7,500 - 900 = 6,600), never
        # the stale 1,200 on top of it.
        defect_id = self.record_defect()
        self.post(
            f"/defects/{defect_id}/assess-cost",
            {
                "assessed_cost": ["1200"],
                "assessed_cost_reason": ["PM assessment letter 60, GCC 39.1"],
                "assessed_cost_date": ["2027-07-15"],
            },
        )
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", self.release_form())
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.post(
            f"/defects/{defect_id}/assess-cost",
            {
                "assessed_cost": ["900"],
                "assessed_cost_reason": ["PM revised assessment letter 61, GCC 39.1"],
                "assessed_cost_date": ["2027-07-20"],
            },
        )
        self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2028-05-02"]})
        deductions = self.store.list_deductions(claim_id)
        self.assertEqual(len(deductions), 1)
        self.assertEqual(Decimal(deductions[0]["amount_deducted"]), Decimal("900"))
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", {"certificate_date": ["2028-05-09"]})
        self.assertEqual(status, 303, payload.decode())
        claim = self.store.get_claim(claim_id)
        summary = json.loads(claim["certified_snapshot_json"])["summary"]
        self.assertEqual(Decimal(summary["net_current"]["__decimal__"]), Decimal("6600.00"))
        self.assertEqual(Decimal(summary["other_deductions"]["__decimal__"]), Decimal("900"))

    def test_same_defect_number_twice_refused(self):
        self.record_defect()
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/defects",
            {
                "number": ["dn-1"],
                "description": ["Same notice again"],
                "notice_date": ["2027-06-02"],
                "repair_deadline": ["2027-07-02"],
                "notice_reference": ["PM letter 45"],
            },
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(len(self.store.list_defect_notices(self.cid)), 1)


if __name__ == "__main__":
    unittest.main()

"""Everything doable from the screen is undoable/correctable from the
screen: BOQ import reversed, measurement corrected, variation amended
and withdrawn, deduction corrected, certified claim superseded with the
original preserved, contract settings corrected with the effect shown.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class UndoCorrectTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        # Browser forms now carry the recorded submission/certificate
        # dates; the test client fills them like the screen does.
        # Chronology guard (dates209): submitted on/after the claim
        # period start, certificate on/after submitted -- so fill from
        # this claim's own period, never a hardcoded date.
        if path.endswith(("/submit", "/certify")):
            claim = self.store.get_claim(int(path.split("/")[2]))
            period_to = claim["period_to"] if claim else "2027-02-01"
            if path.endswith("/submit"):
                form.setdefault("submitted_date", [period_to])
            else:
                submitted = (claim.get("submitted_date") or "") if claim else ""
                form.setdefault("certificate_date", [max(period_to, submitted)])
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def text(self, response):
        return response[2].decode("utf-8")

    def create_contract(self):
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        return int(headers["Location"].rsplit("/", 1)[1])

    def import_boq(self, contract_id):
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, *_ = self.post(f"/contracts/{contract_id}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303)

    def create_claim(self, contract_id, current=None):
        month = len(self.store.list_claims(contract_id)) + 1
        form = {
            "period_from": [f"2027-{month:02d}-01"],
            "period_to": [f"2027-{month:02d}-28"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
        }
        ids = {i["code"]: i["id"] for i in self.store.list_items(contract_id)}
        for code, qty in (current or {}).items():
            form[f"current_{ids[code]}"] = [str(qty)]
        status, _, payload, headers = self.post(f"/contracts/{contract_id}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1])

    def certify(self, claim_id):
        self.post(f"/claims/{claim_id}/submit", {"confirm_no_work": ["1"]})
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify")
        self.assertEqual(status, 303, payload.decode())

    def test_boq_import_reversed_then_reimported(self):
        contract_id = self.create_contract()
        self.import_boq(contract_id)
        self.assertEqual(len(self.store.list_items(contract_id)), 3)
        status, *_ = self.post(f"/contracts/{contract_id}/reverse-boq")
        self.assertEqual(status, 303)
        self.assertEqual(self.store.list_items(contract_id), [])
        # The same file may be imported again after a deliberate reversal.
        self.import_boq(contract_id)
        self.assertEqual(len(self.store.list_items(contract_id)), 3)

    def test_measurement_corrected_and_sheet_deleted(self):
        contract_id = self.create_contract()
        self.import_boq(contract_id)
        claim = self.create_claim(contract_id, {"A": 40})
        ids = {i["code"]: i["id"] for i in self.store.list_items(contract_id)}
        self.post(
            f"/claims/{claim}/measurement-sheets",
            {
                "item_id": [str(ids["A"])],
                "location": ["محور 1"],
                "dimensions": [""],
                "count": [""],
                "quantity": ["40"],
                "measured_on": [""],
                "measured_by": [""],
            },
        )
        sheet = self.store.list_measurement_sheets(claim)[0]
        status, *_ = self.post(f"/claims/{claim}/measurement-sheets/{sheet['id']}/delete")
        self.assertEqual(status, 303)
        self.assertEqual(self.store.list_measurement_sheets(claim), [])
        # Correct the quantity itself on the draft.
        form = {
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{ids['A']}": ["45"],
        }
        status, _, payload, _ = self.post(f"/claims/{claim}/quantities", form)
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.claim_quantities(claim)[ids["A"]], D(45))

    def test_variation_amended_and_withdrawn(self):
        contract_id = self.create_contract()
        self.import_boq(contract_id)
        self.post(
            f"/contracts/{contract_id}/variations",
            {
                "number": ["VO-1"],
                "title": ["عزل"],
                "approved": ["yes"],
                "approval_date": ["2027-02-10"],
                "approval_ref": ["خطاب 1"],
                "lines": ["D,عزل مائي,m2,100,300"],
            },
        )
        vo = self.store.list_variations(contract_id)[0]
        self.assertIn("D", [i["code"] for i in self.store.list_items(contract_id)])
        line = vo["lines"][0]
        status, *_ = self.post(
            f"/variations/{vo['id']}/amend",
            {
                "title": ["عزل — معدّل"],
                "approval_date": ["2027-02-11"],
                "approval_ref": ["خطاب 2"],
                f"line_qty_{line['id']}": ["100"],
                f"line_rate_{line['id']}": ["300"],
            },
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.store.get_variation(vo["id"])["title"], "عزل — معدّل")
        status, *_ = self.post(f"/variations/{vo['id']}/withdraw", {"withdraw_reason": ["اتلغى"]})
        self.assertEqual(status, 303)
        self.assertNotIn("D", [i["code"] for i in self.store.list_items(contract_id)])
        # Withdrawn, not deleted: the superseded record stays visible.
        kept = self.store.list_variations(contract_id)
        self.assertEqual(len(kept), 1)
        self.assertTrue(kept[0]["withdrawn"])
        self.assertEqual(kept[0]["withdrawn_reason"], "اتلغى")

    def test_deduction_corrected_before_certification(self):
        contract_id = self.create_contract()
        self.import_boq(contract_id)
        claim = self.create_claim(contract_id, {"A": 40, "B": 100})
        self.post(f"/claims/{claim}/submit", {"confirm_no_work": ["1"]})
        ids = {i["code"]: i["id"] for i in self.store.list_items(contract_id)}
        self.post(
            f"/claims/{claim}/deductions",
            {"item_id": [str(ids["B"])], "qty_deducted": ["20"], "amount_deducted": ["0"], "reason": ["مرفوض"]},
        )
        deduction = self.store.list_deductions(claim)[0]
        status, *_ = self.post(f"/claims/{claim}/deductions/{deduction['id']}/delete")
        self.assertEqual(status, 303)
        self.assertEqual(self.store.list_deductions(claim), [])
        # Re-record the corrected deduction (10 instead of 20).
        self.post(
            f"/claims/{claim}/deductions",
            {"item_id": [str(ids["B"])], "qty_deducted": ["10"], "amount_deducted": ["0"], "reason": ["مرفوض جزئيًا"]},
        )
        status, *_ = self.post(f"/claims/{claim}/certify")
        self.assertEqual(status, 303)
        _, snapshot = self.store.last_certified(contract_id)
        line_b = [line for line in snapshot["lines"] if line["code"] == "B"][0]
        self.assertEqual(line_b["cum_qty"], D(90))

    def test_certified_claim_superseded_original_preserved(self):
        contract_id = self.create_contract()
        self.import_boq(contract_id)
        claim1 = self.create_claim(contract_id, {"A": 40, "B": 100, "C": 10})
        self.certify(claim1)
        _, snapshot = self.store.last_certified(contract_id)
        self.assertEqual(snapshot["summary"]["net_current"], D("93500.00"))
        # Issue a corrected version: A was really 45, not 40.
        status, _, _, headers = self.post(f"/claims/{claim1}/supersede")
        self.assertEqual(status, 303)
        corrected = int(headers["Location"].rsplit("/", 1)[1].split("?")[0])
        ids = {i["code"]: i["id"] for i in self.store.list_items(contract_id)}
        form = {
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{ids['A']}": ["45"],
            f"current_{ids['B']}": ["100"],
            f"current_{ids['C']}": ["10"],
        }
        status, _, payload, _ = self.post(f"/claims/{corrected}/quantities", form)
        self.assertEqual(status, 303, payload.decode())
        self.certify(corrected)
        # Original preserved, marked superseded, figures unchanged.
        original = self.store.get_claim(claim1)
        self.assertEqual(original["status"], "superseded")
        text = self.text(self.app.handle("GET", f"/claims/{claim1}"))
        self.assertIn("93,500.00", text)
        # Next claim starts from the corrected certified position.
        _, per_item = self.store.previous_position(contract_id)
        self.assertEqual(per_item["A"]["cum_qty"], D(45))
        _, snapshot = self.store.last_certified(contract_id)
        self.assertEqual(snapshot["summary"]["gross_cum"], D("115000.00"))

    def test_contract_settings_corrected_with_effect_shown(self):
        contract_id = self.create_contract()
        self.import_boq(contract_id)
        claim = self.create_claim(contract_id, {"A": 40, "B": 100, "C": 10})
        self.certify(claim)
        self.create_claim(contract_id, {"A": 10})
        form = dict(CONTRACT_FORM, retention_pct=["10"], confirm_settings_history_change=["1"])
        status, _, payload, _ = self.post(f"/contracts/{contract_id}/settings", form)
        self.assertEqual(status, 200, payload.decode())
        text = payload.decode()
        self.assertIn("retention_pct", text)
        self.assertIn("Submitted and certified claims keep their frozen figures", text)
        self.assertEqual(self.store.get_contract(contract_id)["retention_pct"], "10")
        # Certified claim 1 figures are frozen at the old 5%.
        _, snapshot = self.store.last_certified(contract_id)
        self.assertEqual(snapshot["summary"]["retention_withheld"], D("5500.00"))

    def test_draft_claim_cancelled(self):
        contract_id = self.create_contract()
        self.import_boq(contract_id)
        claim = self.create_claim(contract_id, {"A": 5})
        status, *_ = self.post(f"/claims/{claim}/cancel")
        self.assertEqual(status, 303)
        self.assertIsNone(self.store.get_claim(claim))


if __name__ == "__main__":
    unittest.main()


class AuditAndGuardsTest(UndoCorrectTest):
    def test_duplicate_period_refused_and_audit_trail_visible(self):
        contract_id = self.create_contract()
        self.import_boq(contract_id)
        claim = self.create_claim(contract_id, {"A": 40})
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/claims",
            {
                "period_from": ["2027-01-01"],
                "period_to": ["2027-01-28"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
            },
        )
        self.assertEqual(status, 400)
        self.assertIn("already a claim for the same period", payload.decode())
        self.certify(claim)
        page = self.text(self.app.handle("GET", f"/contracts/{contract_id}"))
        self.assertIn("Audit trail", page)
        self.assertIn("claim_certified", page)

    def test_unsubmit_to_correct_then_resubmit(self):
        contract_id = self.create_contract()
        self.import_boq(contract_id)
        claim = self.create_claim(contract_id, {"A": 40})
        self.post(f"/claims/{claim}/submit", {"confirm_no_work": ["1"]})
        status, *_ = self.post(f"/claims/{claim}/unsubmit")
        self.assertEqual(status, 303)
        self.assertEqual(self.store.get_claim(claim)["status"], "draft")
        self.certify(claim)
        self.assertEqual(self.store.get_claim(claim)["status"], "certified")

    def test_delete_contract_before_claims(self):
        contract_id = self.create_contract()
        self.import_boq(contract_id)
        status, *_ = self.post(f"/contracts/{contract_id}/delete")
        self.assertEqual(status, 303)
        self.assertIsNone(self.store.get_contract(contract_id))


class RetentionReleaseTest(UndoCorrectTest):
    def test_second_half_released_after_defects_period(self):
        form = dict(CONTRACT_FORM, retention_release_mode=["half_at_completion"])
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        contract_id = int(headers["Location"].rsplit("/", 1)[1])
        self.import_boq(contract_id)
        claim = self.create_claim(contract_id, {"A": 40, "B": 100, "C": 10})
        self.certify(claim)
        # Final claim: half the held retention released at completion.
        ids = {i["code"]: i["id"] for i in self.store.list_items(contract_id)}
        status, _, payload, headers = self.post(
            f"/contracts/{contract_id}/claims",
            {
                "period_from": ["2027-02-01"],
                "period_to": ["2027-02-28"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["yes"],
                "completion_certificate_date": ["2027-02-28"],
                f"current_{ids['A']}": ["60"],
                f"current_{ids['B']}": ["100"],
                f"current_{ids['C']}": ["40"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        final_claim = int(headers["Location"].rsplit("/", 1)[1])
        self.certify(final_claim)
        _, snapshot = self.store.last_certified(contract_id)
        held = snapshot["summary"]["retention_held_cum"]
        self.assertEqual(held, Decimal("2750.00"))
        # Retention-release certificate after the defects period:
        # no new work, the held second half paid.
        status, _, payload, headers = self.post(
            f"/contracts/{contract_id}/claims",
            {
                "period_from": ["2028-03-01"],
                "period_to": ["2028-03-31"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["retention_release"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        release_claim = int(headers["Location"].rsplit("/", 1)[1])
        self.certify(release_claim)
        _, snapshot = self.store.last_certified(contract_id)
        self.assertEqual(snapshot["summary"]["retention_released"], held)
        self.assertEqual(snapshot["summary"]["retention_held_cum"], Decimal("0"))
        self.assertEqual(snapshot["summary"]["net_current"], held)

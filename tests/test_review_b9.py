"""Cumulative delay days must not silently drop.

Cumulative delay days could drop from the certified 9 to 0 on the
retention-release claim (or any later claim) with no reason recorded,
silently refunding every delay-damages pound deducted in the final
claim.  The previous cumulative was computed for the new-claim form
but never shown, and a reason was only demanded when a completion
certificate date was entered on the same form.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class ClaimwardCase(unittest.TestCase):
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

    def get(self, path):
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def setup_contract(self):
        form = dict(
            CONTRACT_FORM,
            retention_release_mode=["half_at_completion"],
            completion_date=["2027-03-31"],
            ld_rate_value=["3000"],
        )
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        contract_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{contract_id}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303, payload.decode())
        return contract_id

    def claim_form(self, contract_id, current, period, **extra):
        ids = {i["code"]: i["id"] for i in self.store.list_items(contract_id)}
        form = {
            "period_from": [period[0]],
            "period_to": [period[1]],
            "delay_days": ["9"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
        }
        for code, qty in current.items():
            form[f"current_{ids[code]}"] = [str(qty)]
        form.update(extra)
        return form

    def create_claim(self, contract_id, current, period, **extra):
        status, _, payload, headers = self.post(
            f"/contracts/{contract_id}/claims", self.claim_form(contract_id, current, period, **extra)
        )
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1])

    def certify(self, claim_id, confirm_negative_net=False):
        status, _, payload, _ = self.post(f"/claims/{claim_id}/submit", {"confirm_no_work": ["1"]})
        self.assertEqual(status, 303, payload.decode())
        # Only ticked where the fixture's hand numbers are negative
        # (negative-net guard); never by default.
        form = {"confirm_negative_net": ["1"]} if confirm_negative_net else None
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", form)
        self.assertEqual(status, 303, payload.decode())
        claim = self.store.get_claim(claim_id)
        _, snapshot = self.store.last_certified(claim["contract_id"], before_number=claim["number"] + 1)
        return snapshot["summary"]

    def certified_final_nine_days(self, contract_id):
        # Certificate 2027-04-09 vs completion 2027-03-31: 9 days,
        # derived; damages 9 x 3,000 = 27,000 deducted in the final.
        first = self.create_claim(
            contract_id, {"A": 100, "B": 200, "C": 50}, ("2027-01-01", "2027-01-31"), delay_days=["0"]
        )
        self.certify(first)
        final = self.create_claim(
            contract_id,
            {},
            ("2027-03-01", "2027-03-31"),
            is_final=["yes"],
            completion_certificate_date=["2027-04-09"],
            delay_days=[""],
        )
        # Final net is negative by hand: no new work, half retention
        # 7,500 released, damages 27,000 deducted => -19,500.00, so
        # the certifier ticks confirm_negative_net explicitly.
        summary = self.certify(final, confirm_negative_net=True)
        self.assertEqual(summary["delay_days_cumulative"], D(9))
        self.assertEqual(summary["ld_this"], D("27000.00"))
        self.assertEqual(summary["retention_held_cum"], D("7500.00"))
        return final


class DelayDecreaseReasonTest(ClaimwardCase):
    def test_new_claim_form_shows_previous_cumulative_delay(self):
        contract_id = self.setup_contract()
        self.certified_final_nine_days(contract_id)
        form_page = self.get(f"/contracts/{contract_id}/claims/new")
        self.assertIn("Previous certified: 9 days", form_page)
        self.assertIn("27,000.00", form_page)

    def test_release_delay_drop_without_reason_refused_nothing_saved(self):
        contract_id = self.setup_contract()
        self.certified_final_nine_days(contract_id)
        before = len(self.store.list_claims(contract_id))
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/claims",
            self.claim_form(
                contract_id, {}, ("2028-04-10", "2028-04-30"), is_final=["retention_release"], delay_days=["0"]
            ),
        )
        self.assertEqual(status, 400, payload.decode())
        text = payload.decode()
        self.assertIn("9", text)  # previous days named
        self.assertIn("27,000", text)  # money effect named
        self.assertEqual(len(self.store.list_claims(contract_id)), before)

    def test_release_carrying_nine_forward_exact_figures(self):
        contract_id = self.setup_contract()
        self.certified_final_nine_days(contract_id)
        release = self.create_claim(
            contract_id, {}, ("2028-04-10", "2028-04-30"), is_final=["retention_release"], delay_days=["9"]
        )
        summary = self.certify(release)
        self.assertEqual(summary["ld_this"], D("0.00"))
        self.assertEqual(summary["retention_released"], D("7500.00"))
        self.assertEqual(summary["net_current"], D("7500.00"))
        self.assertEqual(summary["retention_held_cum"], D("0.00"))
        pack = self.get(f"/claims/{release}")
        self.assertIn("previous certified 9 days ← this claim 9 days", pack)

    def test_reasoned_eot_correction_stands_and_prints(self):
        contract_id = self.setup_contract()
        final = self.certified_final_nine_days(contract_id)
        release = self.create_claim(
            contract_id,
            {},
            ("2028-04-10", "2028-04-30"),
            is_final=["retention_release"],
            delay_days=["0"],
            delay_days_reason=["مدّ معتمد 9 أيام — approved EOT"],
        )
        summary = self.certify(release)
        # Correcting line: damages refunded openly, original preserved.
        self.assertEqual(summary["ld_this"], D("-27000.00"))
        self.assertEqual(summary["net_current"], D("34500.00"))
        pack = self.get(f"/claims/{release}")
        self.assertIn("approved EOT", pack)
        self.assertIn("previous certified 9 days ← this claim 0 days", pack)
        csv_text = self.get(f"/claims/{release}/export.csv")
        self.assertIn("approved EOT", csv_text)
        self.assertIn("delay_days_previous_cumulative,9", csv_text)
        # The certified final still shows its own 27,000 deduction.
        _, snapshot = self.store.last_certified(contract_id, before_number=3)
        self.assertEqual(snapshot["summary"]["ld_this"], D("27000.00"))
        self.assertEqual(self.store.get_claim(final)["status"], "certified")

    def test_any_claim_delay_drop_without_reason_refused(self):
        contract_id = self.setup_contract()
        first = self.create_claim(contract_id, {"A": 40}, ("2027-01-01", "2027-01-31"), delay_days=["5"])
        self.certify(first)
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/claims",
            self.claim_form(contract_id, {"A": 10}, ("2027-02-01", "2027-02-28"), delay_days=["0"]),
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("15,000", payload.decode())
        self.assertEqual(len(self.store.list_claims(contract_id)), 1)

    def test_edit_draft_delay_drop_without_reason_saves_nothing(self):
        contract_id = self.setup_contract()
        self.certified_final_nine_days(contract_id)
        release = self.create_claim(
            contract_id, {}, ("2028-04-10", "2028-04-30"), is_final=["retention_release"], delay_days=["9"]
        )
        form = self.claim_form(
            contract_id, {}, ("2028-04-10", "2028-04-30"), is_final=["retention_release"], delay_days=["0"]
        )
        status, _, payload, _ = self.post(f"/claims/{release}/quantities", form)
        self.assertEqual(status, 400, payload.decode())
        stored = self.store.get_claim(release)
        self.assertEqual(Decimal(stored["delay_days_cumulative"]), D(9))

    def test_submit_gate_catches_pre_fix_draft(self):
        contract_id = self.setup_contract()
        self.certified_final_nine_days(contract_id)
        release = self.create_claim(
            contract_id, {}, ("2028-04-10", "2028-04-30"), is_final=["retention_release"], delay_days=["9"]
        )
        # Simulate a draft saved before the gate existed.
        self.store.update_claim_quantities(release, {}, D(0), D(0), D(0), 2)
        status, _, payload, _ = self.post(f"/claims/{release}/submit", {"confirm_no_work": ["1"]})
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("27,000", payload.decode())
        self.assertEqual(self.store.get_claim(release)["status"], "draft")


class ManualOverrideSweepTest(ClaimwardCase):
    def test_manual_advance_recovery_over_balance_refused_named(self):
        # Same class: a manual override must not silently change the
        # cumulative.  Advance is 10% of 300,000 = 30,000; asking to
        # recover 99,999 manually was silently capped at the balance.
        form = dict(CONTRACT_FORM, advance_recovery_method=["manual"], advance_recovery_value=[""])
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        contract_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.post(f"/contracts/{contract_id}/import-boq/confirm", {"preview_id": [preview_id]})
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/claims",
            self.claim_form(
                contract_id, {"A": 40}, ("2027-01-01", "2027-01-31"), delay_days=["0"], advance_recovery=["99999"]
            ),
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("30,000", payload.decode())
        self.assertEqual(self.store.list_claims(contract_id), [])


if __name__ == "__main__":
    unittest.main()

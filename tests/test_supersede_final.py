"""The corrected version of a certified final claim
could not be submitted — the final-exists guard counted the original
 final against its own corrected version.
Same guard class for the retention-release claim.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class SupersedeFinalTest(unittest.TestCase):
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

    def create_contract(self, **overrides):
        form = dict(CONTRACT_FORM)
        form.update(overrides)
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

    def ids(self, contract_id):
        return {i["code"]: i["id"] for i in self.store.list_items(contract_id)}

    def claim_form(self, contract_id, current, period, **extra):
        ids = self.ids(contract_id)
        form = {
            "period_from": [period[0]],
            "period_to": [period[1]],
            "delay_days": ["0"],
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

    def submit(self, claim_id):
        return self.post(f"/claims/{claim_id}/submit", {"confirm_no_work": ["1"]})

    def certify(self, claim_id):
        status, _, payload, _ = self.submit(claim_id)
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify")
        self.assertEqual(status, 303, payload.decode())

    def supersede(self, claim_id):
        status, _, payload, headers = self.post(f"/claims/{claim_id}/supersede")
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1].split("?")[0])

    def certified_final(self, contract_id):
        final = self.create_claim(
            contract_id,
            {"A": 100, "B": 200, "C": 50},
            ("2027-01-01", "2027-01-31"),
            is_final=["yes"],
            completion_certificate_date=["2027-01-31"],
        )
        self.certify(final)
        return final

    def test_corrected_final_submits_and_certifies_same_numbers(self):
        contract_id = self.create_contract()
        final = self.certified_final(contract_id)
        _, before = self.store.last_certified(contract_id)
        corrected = self.supersede(final)
        self.assertEqual(self.store.get_claim(corrected)["version"], 2)
        # Saving the corrected draft's quantities must not trip the
        # final-exists guard either.
        ids = self.ids(contract_id)
        form = {
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["yes"],
            "completion_certificate_date": ["2027-01-31"],
            f"current_{ids['A']}": ["100"],
            f"current_{ids['B']}": ["200"],
            f"current_{ids['C']}": ["50"],
        }
        status, _, payload, _ = self.post(f"/claims/{corrected}/quantities", form)
        self.assertEqual(status, 303, payload.decode())
        # This submit was once refused with
        # "فيه مستخلص ختامي رقم 4 أصلًا".
        self.certify(corrected)
        self.assertEqual(self.store.get_claim(corrected)["status"], "certified")
        # Original preserved as superseded, figures unchanged.
        self.assertEqual(self.store.get_claim(final)["status"], "superseded")
        _, after = self.store.last_certified(contract_id)
        # Money delta explicit: same numbers, delta exactly zero.
        self.assertEqual(after["summary"]["net_current"] - before["summary"]["net_current"], D("0.00"))
        self.assertEqual(after["summary"]["net_paid_cum"], before["summary"]["net_paid_cum"])

    def test_second_final_and_interim_after_final_still_refused(self):
        contract_id = self.create_contract()
        self.certified_final(contract_id)
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/claims",
            self.claim_form(
                contract_id,
                {"A": 1},
                ("2027-02-01", "2027-02-28"),
                is_final=["yes"],
                completion_certificate_date=["2027-02-28"],
            ),
        )
        self.assertEqual(status, 400, payload.decode())
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/claims", self.claim_form(contract_id, {"A": 1}, ("2027-02-01", "2027-02-28"))
        )
        self.assertEqual(status, 400, payload.decode())

    def test_corrected_retention_release_submits_and_certifies(self):
        contract_id = self.create_contract(retention_release_mode=["half_at_completion"])
        self.certified_final(contract_id)
        release = self.create_claim(contract_id, {}, ("2028-02-01", "2028-02-29"), is_final=["retention_release"])
        self.certify(release)
        _, before = self.store.last_certified(contract_id)
        self.assertEqual(before["summary"]["retention_held_cum"], D(0))
        corrected = self.supersede(release)
        self.certify(corrected)
        self.assertEqual(self.store.get_claim(corrected)["status"], "certified")
        self.assertEqual(self.store.get_claim(release)["status"], "superseded")
        _, after = self.store.last_certified(contract_id)
        self.assertEqual(after["summary"]["net_current"] - before["summary"]["net_current"], D("0.00"))
        self.assertEqual(after["summary"]["retention_held_cum"], D(0))


if __name__ == "__main__":
    unittest.main()

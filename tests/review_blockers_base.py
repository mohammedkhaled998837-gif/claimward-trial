"""Shared setup and helpers for the review-blocker tests."""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class ReviewBlockerBase(unittest.TestCase):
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

    def create_contract(self, **overrides):
        form = dict(CONTRACT_FORM)
        form.update(overrides)
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1])

    def import_boq(self, contract_id, data=BOQ_CSV):
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", data)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{contract_id}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303, payload.decode())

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

    def submit(self, claim_id, **form):
        form.setdefault("confirm_no_work", ["1"])
        return self.post(f"/claims/{claim_id}/submit", form)

    def certify(self, claim_id):
        status, _, payload, _ = self.submit(claim_id)
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify")
        self.assertEqual(status, 303, payload.decode())

    def setup_contract(self, **overrides):
        contract_id = self.create_contract(**overrides)
        self.import_boq(contract_id)
        return contract_id

    # B1 -----------------------------------------------------------------

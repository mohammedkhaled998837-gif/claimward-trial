"""Performance security register (SPD GCC 54.1).

Hand figures: BG-1336 performance bank guarantee 66,000 EGP issued
2026-12-20, expiry 2027-05-01, provided 2026-12-21 against a Letter
of Acceptance deadline of 2026-12-20 => late by 1 day. Certified
final claim completion certificate 2027-04-09 => a bank guarantee
must stay valid until 2027-05-07 (28 days), so expiry 2027-05-01 is
6 days short; a performance bond must stay valid until 2028-04-09
(one year). As-of 2027-05-02 the guarantee is expired.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class PerformanceSecurity1336Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})
        self.assertEqual(status, 303, payload.decode())

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    def record(self, **over):
        form = {
            "reference": ["BG-1336"],
            "kind": ["performance"],
            "form_kind": ["bank_guarantee"],
            "issuer": ["Bank1336"],
            "amount": ["66000"],
            "currency": ["EGP"],
            "issue_date": ["2026-12-20"],
            "expiry_date": ["2027-05-01"],
            "provided_date": ["2026-12-21"],
            "loa_deadline_date": ["2026-12-20"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/securities", form)

    def certify_final(self):
        ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}
        form = {
            "period_from": ["2027-03-01"],
            "period_to": ["31/03/2027"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["yes"],
            "completion_certificate_date": ["2027-04-09"],
            f"current_{ids['A']}": ["100"],
            f"current_{ids['B']}": ["200"],
            f"current_{ids['C']}": ["50"],
        }
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-04-10"]})
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", {"certificate_date": ["2027-04-15"]})
        self.assertEqual(status, 303, payload.decode())

    def test_register_late_provision_and_validity_shortfall(self):
        status, _, payload, _ = self.record()
        self.assertEqual(status, 303, payload.decode())
        rows = self.store.list_securities(self.cid)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["amount"], "66000")
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/securities")
        body = payload.decode()
        self.assertEqual(status, 200, body)
        self.assertIn("late by 1 day", body)
        self.assertIn("66,000.00", body)
        # No completion certificate recorded yet: nothing assumed.
        self.assertIn("completion certificate date is not recorded", body)
        self.certify_final()
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/securities?as_of=2027-05-02")
        body = payload.decode()
        self.assertIn("2027-05-07", body)
        self.assertIn("6 days short", body)
        self.assertIn("expired", body)
        # A performance bond on the same certificate: one year.
        status, _, payload, _ = self.record(
            reference=["PB-1336"],
            form_kind=["performance_bond"],
            amount=["10000"],
            expiry_date=["2028-04-09"],
            provided_date=["2026-12-20"],
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/securities")
        body = payload.decode()
        self.assertIn("2028-04-09", body)
        self.assertIn("76,000.00", body)

    def test_duplicate_blank_and_bad_dates_refused(self):
        status, _, payload, _ = self.record()
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.record(reference=[" bg-1336 "])
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("BG-1336", payload.decode())
        for over in (
            {"reference": ["BG-2"], "kind": [""]},
            {"reference": ["BG-2"], "form_kind": [""]},
            {"reference": ["BG-2"], "currency": [""]},
            {"reference": ["BG-2"], "amount": ["0"]},
            {"reference": ["BG-2"], "amount": [""]},
            {"reference": ["BG-2"], "expiry_date": ["2026-12-19"]},
            {"reference": ["BG-2"], "issuer": [""]},
        ):
            status, _, payload, _ = self.record(**over)
            self.assertEqual(status, 400, payload.decode())
        self.assertEqual(len(self.store.list_securities(self.cid)), 1)

    def test_correct_cancel_restore_and_archived(self):
        status, _, payload, _ = self.record()
        self.assertEqual(status, 303, payload.decode())
        sec_id = self.store.list_securities(self.cid)[0]["id"]
        status, _, payload, _ = self.post(
            f"/securities/{sec_id}/correct",
            {
                "issuer": ["Bank1336"],
                "amount": ["70000"],
                "expiry_date": ["2027-06-01"],
                "reason": ["bank extended the guarantee"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_security(sec_id)
        self.assertEqual(row["amount"], "70000")
        self.assertEqual(row["expiry_date"], "2027-06-01")
        self.assertIn("corrected", row["history"])
        status, _, payload, _ = self.post(f"/securities/{sec_id}/cancel", {"reason": ["replaced"]})
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/securities")
        self.assertNotIn("70,000.00", payload.decode().split("standing total")[1].split("<")[0])
        status, _, payload, _ = self.post(f"/securities/{sec_id}/restore", {"reason": ["replacement bounced"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.get_security(sec_id)["status"], "standing")
        self.store.set_archived(self.cid, True, "done")
        status, _, payload, _ = self.record(reference=["BG-9"])
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(len(self.store.list_securities(self.cid)), 1)


if __name__ == "__main__":
    unittest.main()

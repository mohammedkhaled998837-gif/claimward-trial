"""Extension of intended completion date register (SPD GCC 31/32).

Hand figures: original intended completion 2027-03-31, completion
certificate 2027-04-09 is 9 days late at LD 1,000/day = 9,000.
EOT-1 (decision 2027-02-01, compensation event) moves the intended
date to 2027-04-30 (+30 days): the same certificate is then 0 days
late and LD is 0. Cancelling EOT-1 with a reason restores
2027-03-31; restoring it brings 2027-04-30 back. Original date is
never overwritten.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class Extension1294Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        form = dict(CONTRACT_FORM)
        form["completion_date"] = ["2027-03-31"]
        status, _, payload, headers = self.post("/contracts", form)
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

    def record_eot(self, **over):
        form = {
            "reference": ["EOT-1"],
            "decision_date": ["2027-02-01"],
            "new_intended_date": ["2027-04-30"],
            "cause_kind": ["compensation_event"],
            "reason": ["PM decision on late site possession"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/extensions", form)

    def test_register_and_final_delay_uses_revised_date(self):
        status, _, payload, _ = self.record_eot()
        self.assertEqual(status, 303, payload.decode())
        rows = self.store.list_completion_extensions(self.cid)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["previous_intended_date"], "2027-03-31")
        self.assertEqual(rows[0]["new_intended_date"], "2027-04-30")
        self.assertEqual(self.store.revised_completion_date(self.cid), "2027-04-30")
        contract = self.store.get_contract(self.cid)
        self.assertEqual(contract["completion_date"], "2027-03-31")

        ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}
        form = {
            "period_from": ["2027-03-01"],
            "period_to": ["2027-03-31"],
            "delay_days": [""],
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
        claim = self.store.get_claim(claim_id)
        self.assertEqual(str(claim["delay_days_cumulative"]), "0")

    def test_duplicate_variant_and_non_extension_refused(self):
        status, _, payload, _ = self.record_eot()
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.record_eot(reference=[" eot-1 "])
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("EOT-1", payload.decode())
        status, _, payload, _ = self.record_eot(reference=["EOT-2"], new_intended_date=["2027-04-15"])
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("2027-04-30", payload.decode())
        self.assertEqual(len(self.store.list_completion_extensions(self.cid)), 1)

    def test_cancel_restore_and_acceleration(self):
        status, _, payload, _ = self.record_eot()
        self.assertEqual(status, 303, payload.decode())
        ext_id = self.store.list_completion_extensions(self.cid)[0]["id"]
        status, _, payload, _ = self.post(f"/extensions/{ext_id}/cancel", {"reason": ["decision withdrawn"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.revised_completion_date(self.cid), "2027-03-31")
        status, _, payload, _ = self.post(f"/extensions/{ext_id}/restore", {"reason": ["decision reinstated"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.revised_completion_date(self.cid), "2027-04-30")
        # Accepted acceleration (GCC 32) moves the date earlier.
        status, _, payload, _ = self.record_eot(
            reference=["ACC-1"],
            decision_date=["2027-03-01"],
            new_intended_date=["2027-04-20"],
            cause_kind=["acceleration"],
            reason=["accepted priced acceleration proposal"],
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.revised_completion_date(self.cid), "2027-04-20")
        history = self.store.list_completion_extensions(self.cid)[0]["history"]
        self.assertIn("cancelled", history)
        self.assertIn("restored", history)

    def test_blank_and_archived_refused(self):
        status, _, payload, _ = self.record_eot(reason=[""])
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.list_completion_extensions(self.cid), [])
        self.store.set_archived(self.cid, True, "done")
        status, _, payload, _ = self.record_eot()
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.list_completion_extensions(self.cid), [])


if __name__ == "__main__":
    unittest.main()

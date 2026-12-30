"""Duplicate deductions, absurd quantity, bad xlsx, backup."""

import threading
import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class DuplicateDeductionsBackupTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def setup_claim(self):
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
        ids = {i["code"]: i["id"] for i in self.store.list_items(cid)}
        form = {
            "period_from": ["2027-01-01"],
            "period_to": ["2027-01-31"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{ids['A']}": ["10"],
        }
        status, _, payload, headers = self.post(f"/contracts/{cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-02-01"], "confirm_no_work": ["1"]})
        return cid, claim_id, ids

    def test_concurrent_identical_deductions_recorded_once(self):
        cid, claim_id, ids = self.setup_claim()
        form = {
            "item_id": [str(ids["A"])],
            "qty_deducted": ["0"],
            "amount_deducted": ["100"],
            "reason": ["same deduction"],
            "csrf_token": [self.app.csrf_token],
        }
        results = []

        def hit():
            results.append(self.app.handle("POST", f"/claims/{claim_id}/deductions", dict(form), {})[0])

        threads = [threading.Thread(target=hit) for _ in range(6)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        deductions = self.store.list_deductions(claim_id)
        self.assertEqual(len(deductions), 1, results)
        self.assertEqual(sorted(results), [303, 400, 400, 400, 400, 400])

    def fresh_contract(self, name):
        # BOQ import is refused once a claim is submitted, so import
        # refusal cases run on a contract with no claim standing.
        form = dict(CONTRACT_FORM, name=[name])
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1])

    def test_absurd_quantity_and_rate_refused(self):
        cid, claim_id, ids = self.setup_claim()
        status, _, payload, _ = self.post(
            f"/claims/{claim_id}/quantities", {f"current_{ids['A']}": ["999999999999999999999"]}
        )
        self.assertIn(status, (400, 303))
        if status == 303:
            status, _, payload, _ = self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-02-01"]})
            self.assertEqual(status, 400, payload.decode())
        bad_boq = b"code,description,unit,qty,rate\nX,Item,m,1,999999999999999999999999999\n"
        fresh = self.fresh_contract("عقد السعر العبثي — Absurd rate")
        status, _, payload, _ = self.post(
            f"/contracts/{fresh}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", bad_boq)}
        )
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("0 imported", payload.decode())
        self.assertEqual(self.store.list_items(fresh), [])

    def test_truncated_xlsx_reports_zero_imported(self):
        fresh = self.fresh_contract("عقد الملف المقطوع — Truncated file")
        status, _, payload, _ = self.post(
            f"/contracts/{fresh}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.xlsx", b"not a zip at all")},
        )
        self.assertEqual(status, 200, payload.decode())
        text = payload.decode()
        self.assertIn("0 imported", text)
        self.assertIn("xlsx", text.lower())
        self.assertEqual(self.store.list_items(fresh), [])

    def test_backup_download_and_stale_restore_warns(self):
        cid, claim_id, ids = self.setup_claim()
        status, ctype, payload, headers = self.app.handle("GET", "/backup")
        self.assertEqual(status, 200)
        self.assertTrue(payload.startswith(b"SQLite format 3"))
        # Certify after backup, then restore stale backup without confirm.
        self.post(f"/claims/{claim_id}/certify", {"certificate_date": ["2027-02-05"]})
        status, _, body, _ = self.post("/restore", {}, files={"backup_file": ("backup.sqlite3", payload)})
        self.assertEqual(status, 400)
        self.assertIn("rollback", body.decode().lower())
        self.assertEqual(self.store.get_claim(claim_id)["status"], "certified")
        status, _, body, _ = self.post(
            "/restore", {"confirm_rollback": ["1"]}, files={"backup_file": ("backup.sqlite3", payload)}
        )
        self.assertEqual(status, 303, body.decode())
        self.assertEqual(self.store.get_claim(claim_id)["status"], "submitted")

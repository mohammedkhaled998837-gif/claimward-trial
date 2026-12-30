"""Independent-review blockers for subcontractors + breaker fixes."""

from decimal import Decimal

from tests.test_subcontractors import SubcontractorTest


class ReviewBlockersTest(SubcontractorTest):
    def setup_one(self):
        cid = self.main_contract()
        self.main_claim(cid, ("2027-01-01", "2027-01-31"), {"03.02": 600, "04.01": 0, "03.01": 80})
        a = self.add_sub(cid, "SUB-A", "after_certification", 7, 10, "0.00", 0)
        self.add_item(a, "A-01", "m2", 2400, "100.00", "03.02")
        return cid, a

    def test_supersede_keeps_deductions_and_payments(self):
        cid, a = self.setup_one()
        back = {
            "kind": ["back_charge"],
            "item_code": [""],
            "qty": ["0"],
            "amount": ["1000.00"],
            "reason": ["Damage"],
            "notice_date": ["2027-02-02"],
            "remedial_action": ["Pay"],
            "reference": ["BC-1"],
        }
        claim = self.sub_claim(a, ("2027-01-01", "2027-01-31"), {"A-01": 100}, [back])
        self.pay(claim, "8000.00", "2027-02-10", "PAY-1")
        status, _, payload, headers = self.post(f"/subclaims/{claim}/supersede", {"reason": ["correct qty"]})
        self.assertEqual(status, 303, payload.decode())
        new_id = int(headers["Location"].rsplit("/", 1)[1])
        self.assertEqual(len(self.store.list_sub_deductions(new_id)), 1)
        self.assertEqual(len(self.store.list_sub_payments(new_id)), 1)
        self.post(f"/subclaims/{new_id}/submit", {})
        status, _, payload, _ = self.post(
            f"/subclaims/{new_id}/certify",
            {"certified_date": ["2027-02-12"], "main_received_date": [""], "certifier": ["مهندس"]},
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.subcontractor_totals(cid, as_of="2027-02-15")
        self.assertEqual(totals["net_payable"], Decimal("8000.00"))
        self.assertEqual(totals["paid"], Decimal("8000.00"))
        self.assertEqual(totals["outstanding"], Decimal("0.00"))

    def test_cross_claim_ownership_and_validation(self):
        cid, a = self.setup_one()
        claim = self.sub_claim(a, ("2027-01-01", "2027-01-31"), {"A-01": 100})
        self.pay(claim, "100.00", "2027-02-10", "PAY-1")
        payment = self.store.list_sub_payments(claim)[0]
        status, _, payload, headers = self.post(
            f"/subcontractors/{a}/claims", {"period_from": ["2027-02-01"], "period_to": ["2027-02-28"]}
        )
        claim2 = int(headers["Location"].rsplit("/", 1)[1])
        status, *_ = self.post(f"/subclaims/{claim2}/payments/{payment['id']}/reverse", {"reason": ["wrong claim"]})
        self.assertEqual(status, 400)
        self.assertFalse(self.store.list_sub_payments(claim)[0]["reversed"])
        for form in (
            {
                "kind": ["whatever"],
                "item_code": [""],
                "qty": ["0"],
                "amount": ["500"],
                "reason": ["x"],
                "notice_date": ["2027-02-02"],
                "remedial_action": ["y"],
                "reference": ["G1"],
            },
            {
                "kind": ["back_charge"],
                "item_code": [""],
                "qty": ["0"],
                "amount": ["-500"],
                "reason": ["x"],
                "notice_date": ["2027-02-02"],
                "remedial_action": ["y"],
                "reference": ["N1"],
            },
        ):
            status, *_ = self.post(f"/subclaims/{claim2}/deductions", form)
            self.assertEqual(status, 400, form)
        self.assertEqual(self.store.list_sub_deductions(claim2), [])
        # Empty claim cannot submit without explicit no-work confirmation.
        status, *_ = self.post(f"/subclaims/{claim2}/submit", {})
        self.assertEqual(status, 400)
        # Reversed period refused.
        status, *_ = self.post(
            f"/subcontractors/{a}/claims", {"period_from": ["2027-04-30"], "period_to": ["2027-04-01"]}
        )
        self.assertEqual(status, 400)

    def test_asof_excludes_future_and_invalid_asof(self):
        cid, a = self.setup_one()
        self.sub_claim(a, ("2027-01-01", "2027-01-31"), {"A-01": 100}, certified_date="2027-02-05")
        totals = self.store.subcontractor_totals(cid, as_of="2027-02-01")
        self.assertEqual(totals["certified_gross"], Decimal("0.00"))
        status, text = self.get(f"/contracts/{cid}/subcontractors?as_of=garbage")
        self.assertEqual(status, 400)
        status, text = self.get(f"/contracts/{cid}/subcontractors")
        self.assertNotIn("2027-04-15", text)

    def test_restore_foreign_and_stale_sub_work(self):
        cid, a = self.setup_one()
        status, _, backup, _ = self.app.handle("GET", "/backup")
        self.assertEqual(status, 200)
        self.sub_claim(a, ("2027-01-01", "2027-01-31"), {"A-01": 100})
        status, _, payload, _ = self.post("/restore", {}, files={"backup_file": ("b.sqlite3", backup)})
        self.assertEqual(status, 400)
        self.assertIn("rollback", payload.decode().lower())
        import os
        import sqlite3
        import tempfile

        fd, path = tempfile.mkstemp(dir=os.environ.get("TMPDIR"), suffix=".sqlite3")
        os.close(fd)
        conn = sqlite3.connect(path)
        conn.execute("CREATE TABLE other (x)")
        conn.commit()
        conn.close()
        with open(path, "rb") as handle:
            foreign = handle.read()
        os.unlink(path)
        status, _, payload, _ = self.post(
            "/restore", {"confirm_rollback": ["1"]}, files={"backup_file": ("f.sqlite3", foreign)}
        )
        self.assertEqual(status, 400)
        self.assertIsNotNone(self.store.get_contract(cid))


class ReReviewBlockersTest(SubcontractorTest):
    def test_cancel_superseding_draft_with_payments_refused(self):
        cid = self.main_contract()
        self.main_claim(cid, ("2027-01-01", "2027-01-31"), {"03.02": 600, "04.01": 0, "03.01": 80})
        a = self.add_sub(cid, "SUB-A", "after_certification", 7, 10, "0.00", 0)
        self.add_item(a, "A-01", "m2", 2400, "100.00", "03.02")
        claim = self.sub_claim(a, ("2027-01-01", "2027-01-31"), {"A-01": 100})
        self.pay(claim, "9000.00", "2027-02-10", "PAY-1")
        status, _, _, headers = self.post(f"/subclaims/{claim}/supersede", {"reason": ["fix"]})
        new_id = int(headers["Location"].rsplit("/", 1)[1])
        status, *_ = self.post(f"/subclaims/{new_id}/cancel", {})
        self.assertEqual(status, 400)
        self.assertEqual(self.store.get_sub_claim(new_id)["status"], "draft")
        self.assertEqual(len(self.store.list_sub_payments(new_id)), 1)

    def test_restore_content_change_and_fake_schema_refused(self):
        cid = self.main_contract()
        self.main_claim(cid, ("2027-01-01", "2027-01-31"), {"03.02": 600, "04.01": 0, "03.01": 80})
        a = self.add_sub(cid, "SUB-A", "after_certification", 7, 10, "0.00", 0)
        self.add_item(a, "A-01", "m2", 2400, "100.00", "03.02")
        claim = self.sub_claim(a, ("2027-01-01", "2027-01-31"), {"A-01": 100})
        self.pay(claim, "100.00", "2027-02-10", "PAY-1")
        status, _, backup, _ = self.app.handle("GET", "/backup")
        payment = self.store.list_sub_payments(claim)[0]
        self.post(
            f"/subclaims/{claim}/payments/{payment['id']}/reverse", {"reason": ["wrong"], "reversed_on": ["2027-02-11"]}
        )
        status, _, payload, _ = self.post("/restore", {}, files={"backup_file": ("b.sqlite3", backup)})
        self.assertEqual(status, 400)
        self.assertTrue(self.store.list_sub_payments(claim)[0]["reversed"])
        import os
        import sqlite3
        import tempfile

        fd, path = tempfile.mkstemp(dir=os.environ.get("TMPDIR"), suffix=".sqlite3")
        os.close(fd)
        conn = sqlite3.connect(path)
        for table in ("contracts", "claims", "items", "deductions"):
            conn.execute(f"CREATE TABLE {table} (x)")
        conn.commit()
        conn.close()
        with open(path, "rb") as handle:
            fake = handle.read()
        os.unlink(path)
        status, *_ = self.post("/restore", {"confirm_rollback": ["1"]}, files={"backup_file": ("f.sqlite3", fake)})
        self.assertEqual(status, 400)
        self.assertIsNotNone(self.store.get_contract(cid))

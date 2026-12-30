"""Item 8: refusal messages read in English, with exact values.

Payments refusals, a corrupt/non-Claimward backup, the BOQ
header-line decision, and date refusals each state the exact
refused value and that nothing was saved, changed, or imported.
The restore rollback warning labels every count with its name
instead of a bare tuple.  Arabic below is user input data only.
"""

import os
import sqlite3
import tempfile
import unittest
from decimal import Decimal

from claimward import importing
from claimward.store import Store
from claimward.store_fields import date_field, iso_or_compact_date, recorded_date_field
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class EnglishRefusalsTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        form = dict(CONTRACT_FORM)
        form["csrf_token"] = [self.app.csrf_token]
        status, _, payload, headers = self.app.handle("POST", "/contracts", form, None)
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        self.claim_id = self.store.create_claim(
            self.cid, "2027-01-01", "2027-01-31", False, 0, Decimal("0"), Decimal("0"), {}
        )
        self.store.set_claim_status(
            self.claim_id, "submitted", snapshot={"summary": {"net_current": "1000"}}, submitted_date="2027-02-01"
        )
        self.store.set_claim_status(
            self.claim_id,
            "certified",
            certified_snapshot={"summary": {"net_current": "1000"}},
            certificate_date="2027-02-05",
        )

    def tearDown(self):
        self.store.close()

    def refusal(self, fn, *args):
        with self.assertRaises(ValueError) as caught:
            fn(*args)
        return str(caught.exception)

    def test_payment_refusals_english_exact(self):
        cases = [
            # amount not positive
            (
                "payment amount must be positive; nothing saved",
                lambda: self.store.record_payment(self.cid, "P1", "2027-02-10", Decimal("0"), []),
            ),
            # bad payment date
            (
                "payment date '10/02/2027' is not YYYY-MM-DD; nothing saved",
                lambda: self.store.record_payment(self.cid, "P1", "10/02/2027", Decimal("10"), []),
            ),
            # allocations do not sum to the amount
            (
                "allocations must sum exactly to the payment amount; nothing saved",
                lambda: self.store.record_payment(
                    self.cid, "P1", "2027-02-10", Decimal("10"), [(self.claim_id, Decimal("9"))]
                ),
            ),
            # allocation exceeds certified net
            (
                f"allocation exceeds claim {self.claim_id} certified net 1000 by excess 1000; "
                "already allocated 0, attempted 2000; refused, nothing saved",
                lambda: self.store.record_payment(
                    self.cid, "P1", "2027-02-10", Decimal("2000"), [(self.claim_id, Decimal("2000"))]
                ),
            ),
            # negative allocation
            (
                "payment amount must be positive; nothing saved",
                lambda: self.store.record_payment(
                    self.cid, "P1", "2027-02-10", Decimal("-5"), [(self.claim_id, Decimal("-5"))]
                ),
            ),
            # payment before certificate date
            (
                f"payment date 2027-02-01 is before claim {self.claim_id} first certificate date 2027-02-05; "
                "allocation refused, nothing saved",
                lambda: self.store.record_payment(
                    self.cid, "P1", "2027-02-01", Decimal("10"), [(self.claim_id, Decimal("10"))]
                ),
            ),
            # claim does not exist
            (
                "claim 999999 does not exist; nothing saved",
                lambda: self.store.record_payment(
                    self.cid, "P1", "2027-02-10", Decimal("10"), [(999999, Decimal("10"))]
                ),
            ),
            # duplicate allocation in one payment
            (
                f"duplicate allocation to claim {self.claim_id} in one payment; "
                "combine it into one allocation per claim; refused, nothing saved",
                lambda: self.store.record_payment(
                    self.cid,
                    "P1",
                    "2027-02-10",
                    Decimal("20"),
                    [(self.claim_id, Decimal("10")), (self.claim_id, Decimal("10"))],
                ),
            ),
            # contract not found
            (
                "contract not found; nothing saved",
                lambda: self.store.record_payment(999999, "P1", "2027-02-10", Decimal("10"), []),
            ),
            # reverse / correct without a reason, unknown payment
            ("reverse reason is required; nothing changed", lambda: self.store.reverse_payment(1, "")),
            ("payment not found; nothing changed", lambda: self.store.reverse_payment(999999, "سبب")),
            ("correction reason is required; nothing changed", lambda: self.store.correct_allocation(1, [], "")),
            (
                "payment not found or already reversed; nothing changed",
                lambda: self.store.correct_allocation(999999, [], "سبب"),
            ),
        ]
        for expected, case in cases:
            self.assertEqual(self.refusal(case), expected)
        # duplicate reference and already-reversed
        payment_id = self.store.record_payment(
            self.cid, "P-DUP", "2027-02-10", Decimal("100"), [(self.claim_id, Decimal("100"))]
        )
        self.assertEqual(
            self.refusal(
                lambda: self.store.record_payment(
                    self.cid, "p-dup", "2027-02-11", Decimal("10"), [(self.claim_id, Decimal("10"))]
                )
            ),
            "payment reference P-DUP already recorded on this contract (a reference differing only in "
            "letter case, spaces or zero-width characters is the same payment); "
            "duplicate refused, totals unchanged",
        )
        self.assertEqual(
            self.refusal(lambda: self.store.correct_allocation(payment_id, [(self.claim_id, Decimal("90"))], "سبب")),
            "allocations must sum exactly to the payment amount; nothing changed",
        )
        self.store.reverse_payment(payment_id, "غلطة", "2027-02-11")
        self.assertEqual(
            self.refusal(lambda: self.store.reverse_payment(payment_id, "تاني", "2027-02-11")),
            "payment already reversed; history is preserved",
        )

    def test_payment_screen_refusals_english(self):
        form = {
            "reference": ["PX"],
            "date_paid": ["2027-02-10"],
            "amount": ["10"],
            "alloc_999999": ["10"],
            "csrf_token": [self.app.csrf_token],
        }
        status, _, payload, _ = self.app.handle("POST", f"/contracts/{self.cid}/payments", form, None)
        self.assertEqual(status, 400)
        self.assertIn("allocation field alloc_999999=10 names claim 999999", payload.decode())
        form = {"reason": ["سبب"], "csrf_token": [self.app.csrf_token]}
        status, _, payload, _ = self.app.handle("POST", f"/contracts/{self.cid}/payments/999999/reverse", form, None)
        self.assertEqual(status, 404)
        self.assertIn("payment 999999 not found on contract", payload.decode())

    def test_backup_refusals_english(self):
        # A valid SQLite file that is not a Claimward database.
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            path = os.path.join(tmp, "other.sqlite3")
            conn = sqlite3.connect(path)
            conn.execute("CREATE TABLE unrelated (id INTEGER)")
            conn.commit()
            conn.close()
            with open(path, "rb") as handle:
                data = handle.read()
        form = {"csrf_token": [self.app.csrf_token]}
        status, _, payload, _ = self.app.handle("POST", "/restore", form, {"backup_file": ("other.sqlite3", data)})
        self.assertEqual(status, 400)
        self.assertIn("is not a Claimward database (schema does not match); nothing restored", payload.decode())
        # Truncated/corrupt backup.
        status, _, payload, _ = self.app.handle(
            "POST", "/restore", form, {"backup_file": ("bad.sqlite3", b"SQLite format 3\x00" + b"x" * 64)}
        )
        self.assertEqual(status, 400)
        self.assertIn("damaged or truncated", payload.decode())

    def test_restore_warning_labels_every_count(self):
        # Backup of an empty Claimward database vs current with work.
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as tmp:
            path = os.path.join(tmp, "empty.sqlite3")
            empty = Store(path)
            empty.close()
            with open(path, "rb") as handle:
                data = handle.read()
        form = {"csrf_token": [self.app.csrf_token]}
        status, _, payload, _ = self.app.handle("POST", "/restore", form, {"backup_file": ("empty.sqlite3", data)})
        self.assertEqual(status, 400)
        page = payload.decode()
        self.assertIn("stale backup rollback warning", page)
        self.assertNotRegex(page, r"\(\d+(?:, \d+){3,}\)")
        for label in (
            "contracts: backup",
            "certified claims: backup",
            "max claim number: backup",
            "deductions: backup",
            "audit trail: backup",
            "materials on site: backup",
            "site diary: backup",
            "temporary works: backup",
            "cost positions: backup",
            "purchase orders: backup",
            "subcontracts: backup",
            "sub-claims: backup",
            "sub-payments: backup",
            "sub-deductions: backup",
            "withholdings: backup",
            "advance instalments: backup",
            "certified sub-claims: backup",
        ):
            self.assertIn(label, page)
        self.assertRegex(page, r"contracts: backup 0 / current 1")

    def test_boq_header_line_english_exact(self):
        data = ("مشروع المدرسة — School project,,,,\ncode,description,unit,qty,rate\nA,حفر,m3,100,1000\n").encode()
        _, errors, _ = importing.parse_boq("boq.csv", data)
        header = [e for e in errors if e.get("decision") == "header_line"]
        self.assertEqual(len(header), 1, errors)
        self.assertEqual(
            header[0]["message"],
            "line 1 is not the expected header; the header appears to be line 2 and lines 1-1 look like titles. "
            "Confirm the header line before importing — 0 imported until you decide",
        )

    def test_date_refusals_english_exact(self):
        cases = [
            (
                "period_to: invalid date '31/02/2027' (accepted formats: YYYY-MM-DD or DD/MM/YYYY)",
                lambda: importing.parse_date("31/02/2027", "period_to"),
            ),
            ("period_to: missing date", lambda: importing.parse_date("", "period_to")),
            ("start_date date is required — refused, nothing stored", lambda: date_field({}, "start_date")),
            (
                "start_date '2027-13-01' is not a YYYY-MM-DD date — refused, nothing stored",
                lambda: date_field({"start_date": "2027-13-01"}, "start_date", parser="iso"),
            ),
            (
                "d 'x' must be a date YYYY-MM-DD — refused, nothing stored",
                lambda: recorded_date_field({"d": "x"}, "d", required=True),
            ),
            (
                "d is required — write it as recorded; refused, nothing stored",
                lambda: recorded_date_field({}, "d", required=True),
            ),
            ("'2027/01/01' is not a YYYY-MM-DD date", lambda: iso_or_compact_date("2027/01/01")),
        ]
        for expected, case in cases:
            self.assertEqual(self.refusal(case), expected)


if __name__ == "__main__":
    unittest.main()

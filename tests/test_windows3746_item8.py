"""Item 8: refusal messages read Arabic+English, never English only.

Payments refusals, a corrupt/non-Claimward backup, the BOQ
header-line decision, and date refusals each carry Arabic beside
the English.  The restore rollback warning labels every count
with its name in Arabic and English instead of a bare tuple.
"""

import os
import re
import sqlite3
import tempfile
import unittest
from decimal import Decimal

from claimward import importing
from claimward.store import Store
from claimward.store_fields import date_field, iso_or_compact_date, recorded_date_field
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

ARABIC = re.compile(r"[؀-ۿ]")


class BilingualRefusalsTest(unittest.TestCase):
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

    def assert_bilingual(self, message):
        self.assertRegex(message, ARABIC, message)
        self.assertRegex(message, r"[A-Za-z]{3}", message)

    def refusal(self, fn, *args):
        with self.assertRaises(ValueError) as caught:
            fn(*args)
        return str(caught.exception)

    def test_payment_refusals_bilingual(self):
        cases = [
            # amount not positive
            lambda: self.store.record_payment(self.cid, "P1", "2027-02-10", Decimal("0"), []),
            # bad payment date
            lambda: self.store.record_payment(self.cid, "P1", "10/02/2027", Decimal("10"), []),
            # allocations do not sum to the amount
            lambda: self.store.record_payment(
                self.cid, "P1", "2027-02-10", Decimal("10"), [(self.claim_id, Decimal("9"))]
            ),
            # allocation exceeds certified net
            lambda: self.store.record_payment(
                self.cid, "P1", "2027-02-10", Decimal("2000"), [(self.claim_id, Decimal("2000"))]
            ),
            # negative allocation
            lambda: self.store.record_payment(
                self.cid, "P1", "2027-02-10", Decimal("-5"), [(self.claim_id, Decimal("-5"))]
            ),
            # payment before certificate date
            lambda: self.store.record_payment(
                self.cid, "P1", "2027-02-01", Decimal("10"), [(self.claim_id, Decimal("10"))]
            ),
            # claim does not exist
            lambda: self.store.record_payment(self.cid, "P1", "2027-02-10", Decimal("10"), [(999999, Decimal("10"))]),
            # duplicate allocation in one payment
            lambda: self.store.record_payment(
                self.cid,
                "P1",
                "2027-02-10",
                Decimal("20"),
                [(self.claim_id, Decimal("10")), (self.claim_id, Decimal("10"))],
            ),
            # contract not found
            lambda: self.store.record_payment(999999, "P1", "2027-02-10", Decimal("10"), []),
            # reverse / correct without a reason, unknown payment
            lambda: self.store.reverse_payment(1, ""),
            lambda: self.store.reverse_payment(999999, "سبب"),
            lambda: self.store.correct_allocation(1, [], ""),
            lambda: self.store.correct_allocation(999999, [], "سبب"),
        ]
        for case in cases:
            self.assert_bilingual(self.refusal(case))
        # duplicate reference and already-reversed
        payment_id = self.store.record_payment(
            self.cid, "P-DUP", "2027-02-10", Decimal("100"), [(self.claim_id, Decimal("100"))]
        )
        self.assert_bilingual(
            self.refusal(
                lambda: self.store.record_payment(
                    self.cid, "p-dup", "2027-02-11", Decimal("10"), [(self.claim_id, Decimal("10"))]
                )
            )
        )
        self.assert_bilingual(
            self.refusal(lambda: self.store.correct_allocation(payment_id, [(self.claim_id, Decimal("90"))], "سبب"))
        )
        self.store.reverse_payment(payment_id, "غلطة")
        self.assert_bilingual(self.refusal(lambda: self.store.reverse_payment(payment_id, "تاني")))

    def test_payment_screen_refusals_bilingual(self):
        form = {
            "reference": ["PX"],
            "date_paid": ["2027-02-10"],
            "amount": ["10"],
            "alloc_999999": ["10"],
            "csrf_token": [self.app.csrf_token],
        }
        status, _, payload, _ = self.app.handle("POST", f"/contracts/{self.cid}/payments", form, None)
        self.assertEqual(status, 400)
        self.assertIn("خانة التوزيع", payload.decode())
        form = {"reason": ["سبب"], "csrf_token": [self.app.csrf_token]}
        status, _, payload, _ = self.app.handle("POST", f"/contracts/{self.cid}/payments/999999/reverse", form, None)
        self.assertEqual(status, 404)
        self.assertIn("مش موجودة على العقد", payload.decode())

    def test_backup_refusals_bilingual(self):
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
        self.assertIn("مش قاعدة بيانات Claimward", payload.decode())
        # Truncated/corrupt backup.
        status, _, payload, _ = self.app.handle(
            "POST", "/restore", form, {"backup_file": ("bad.sqlite3", b"SQLite format 3\x00" + b"x" * 64)}
        )
        self.assertEqual(status, 400)
        self.assertIn("تالف أو مقطوع", payload.decode())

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
        self.assert_bilingual(page)
        self.assertNotRegex(page, r"\(\d+(?:, \d+){3,}\)")
        for label in (
            "عقود contracts",
            "مستخلصات معتمدة certified claims",
            "أعلى رقم مستخلص max claim number",
            "خصومات deductions",
            "سجل تدقيق audit trail",
            "مواد بالموقع materials on site",
            "يومية موقع site diary",
            "أعمال مؤقتة temporary works",
            "مواقف تكلفة cost positions",
            "أوامر شراء purchase orders",
            "عقود باطن subcontracts",
            "مستخلصات باطن sub-claims",
            "دفعات باطن sub-payments",
            "خصومات باطن sub-deductions",
            "مبالغ محجوزة withholdings",
            "أقساط دفعة مقدمة advance instalments",
            "مستخلصات باطن معتمدة certified sub-claims",
        ):
            self.assertIn(label, page)
        self.assertRegex(page, r"عقود contracts: النسخة backup 0 / الحالية current 1")

    def test_boq_header_line_bilingual(self):
        data = ("مشروع المدرسة — School project,,,,\ncode,description,unit,qty,rate\nA,حفر,m3,100,1000\n").encode()
        _, errors, _ = importing.parse_boq("boq.csv", data)
        header = [e for e in errors if e.get("decision") == "header_line"]
        self.assertEqual(len(header), 1, errors)
        self.assert_bilingual(header[0]["message"])

    def test_date_refusals_bilingual(self):
        messages = [
            self.refusal(lambda: importing.parse_date("31/02/2027", "period_to")),
            self.refusal(lambda: importing.parse_date("", "period_to")),
            self.refusal(lambda: date_field({}, "start_date")),
            self.refusal(lambda: date_field({"start_date": "2027-13-01"}, "start_date", parser="iso")),
            self.refusal(lambda: recorded_date_field({"d": "x"}, "d", required=True)),
            self.refusal(lambda: recorded_date_field({}, "d", required=True)),
            self.refusal(lambda: iso_or_compact_date("2027/01/01")),
        ]
        for message in messages:
            self.assert_bilingual(message)


if __name__ == "__main__":
    unittest.main()

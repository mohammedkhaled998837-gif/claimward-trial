"""A date typed without dashes is refused, never saved as another kind of text."""

from __future__ import annotations

import re
from decimal import Decimal
from pathlib import Path

from claimward.web_security import _DAY_FIELD
from tests.test_aging2971 import AgingTest as AgingBase

PAGES = Path(__file__).resolve().parent.parent / "claimward" / "pages"


class TypedDayTest(AgingBase):
    def outstanding(self) -> Decimal:
        report = self.store.receivables_aging(self.cid, "2026-03-31", [30, 60])
        return Decimal(report["total_outstanding"])

    def payment(self, claim_id: int, day: str) -> tuple[int, str]:
        form = {"reference": ["P1"], "date_paid": [day], "amount": ["10000"], f"alloc_{claim_id}": ["10000"]}
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/payments", form)
        return status, payload.decode()

    def test_a_payment_dated_without_dashes_is_refused_and_the_dashed_one_counts(self) -> None:
        claim_id = self.certify_claim("2026-01-01", "2026-01-31", "A", "40", "2026-02-01")
        for typed in ("20260302", "2026-W10-1", "2026W101"):
            status, page = self.payment(claim_id, typed)
            self.assertNotEqual(status, 303)
            self.assertIn("type it as YYYY-MM-DD", page)
        self.assertEqual(self.store.list_payments(self.cid), [])
        self.assertEqual(self.outstanding(), Decimal("34000"))
        status, page = self.payment(claim_id, "2026-03-02")
        self.assertEqual(status, 303, page)
        self.assertEqual(self.outstanding(), Decimal("24000"))

    def test_the_payment_register_itself_refuses_it(self) -> None:
        with self.assertRaisesRegex(ValueError, "is not YYYY-MM-DD"):
            self.store.record_payment(self.cid, "P2", "20260302", Decimal("10"), [])

    def test_an_address_with_an_undashed_day_reads_the_same_day(self) -> None:
        self.certify_claim("2026-01-01", "2026-01-31", "A", "40", "2026-02-01")
        pages = [
            self.app.handle("GET", f"/contracts/{self.cid}/aging?as_of={day}&edges=30,60")
            for day in ("2026-03-31", "20260331")
        ]
        self.assertEqual([page[0] for page in pages], [200, 200])
        self.assertEqual(pages[0][2], pages[1][2])

    def test_a_reference_or_an_amount_of_eight_digits_is_left_alone(self) -> None:
        self.assertEqual(self.app._unreadable_day_errors({"reference": ["20260302"], "amount": ["20260302"]}), [])

    def test_every_date_box_on_the_pages_is_covered(self) -> None:
        box = re.compile(r"<input[^>]*?name='([a-z0-9_]+)'[^>]*")
        missed = {
            found.group(1)
            for page in PAGES.rglob("*.py")
            for found in box.finditer(page.read_text(encoding="utf-8"))
            if ("YYYY-MM-DD" in found.group(0) or "type='date'" in found.group(0))
            and not _DAY_FIELD.search(found.group(1))
        }
        self.assertEqual(missed, set())

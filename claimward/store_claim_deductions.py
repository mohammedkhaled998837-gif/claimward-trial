"""Consultant deductions and measurement sheets recorded on a claim.

Composed into ClaimsMixin (store_claims.py) with the draft-quantity
methods, so the Store surface is unchanged.  Decimals are stored as
TEXT so no binary floating point ever touches money or quantities.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from .store_archive_guard import archived_guard
from .store_contracts import identity_key, reason_too_long
from .store_host import StoreHost


class ClaimDeductionsMixin(StoreHost):
    # -- deductions & measurement sheets ---------------------------------------
    @archived_guard("claim", "add_deduction")
    def add_deduction(
        self, claim_id: int, item_id: int | None, qty_deducted: Decimal, amount_deducted: Decimal, reason: str
    ) -> int | None:
        too_long = reason_too_long("deduction reason", reason)
        if too_long:
            raise ValueError(too_long)
        # Reason identity ignores case, surrounding spaces, zero-width
        # characters and accent form: the same written
        # reason with a zero-width character inside is the same
        # deduction, never a second one deducting twice.  Stored text
        # may differ in trailing zeros; compare amounts as Decimal.
        duplicate: dict[str, Any] | None = None
        for row in self.list_deductions(claim_id):
            if (
                row["item_id"] == item_id
                and Decimal(row["qty_deducted"]) == Decimal(str(qty_deducted))
                and Decimal(row["amount_deducted"]) == Decimal(str(amount_deducted))
                and identity_key(row["reason"]) == identity_key(reason)
            ):
                duplicate = row
                break
        if duplicate:
            raise ValueError(
                "the same deduction (item, quantity, amount and reason) "
                "is already recorded on this claim; recording it again "
                "would deduct twice. Add a distinguishing reference to "
                "the reason if it is genuinely a second deduction"
            )
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO deductions (claim_id, item_id, qty_deducted, amount_deducted, reason) VALUES (?,?,?,?,?)",
                (claim_id, item_id, str(qty_deducted), str(amount_deducted), reason),
            )
        return cur.lastrowid

    def list_deductions(self, claim_id: int) -> list[dict[str, Any]]:
        return [
            dict(r)
            for r in self.conn.execute(
                "SELECT d.*, i.code AS item_code FROM deductions d"
                " LEFT JOIN items i ON i.id=d.item_id WHERE d.claim_id=?"
                " ORDER BY d.id",
                (claim_id,),
            )
        ]

    def get_deduction(self, deduction_id: int) -> dict[str, Any] | None:
        row = self.conn.execute("SELECT * FROM deductions WHERE id=?", (deduction_id,)).fetchone()
        return dict(row) if row else None

    def get_measurement_sheet(self, sheet_id: int) -> dict[str, Any] | None:
        row = self.conn.execute("SELECT * FROM measurement_sheets WHERE id=?", (sheet_id,)).fetchone()
        return dict(row) if row else None

    @archived_guard("claim", "add_measurement_sheet")
    def add_measurement_sheet(
        self,
        claim_id: int,
        item_id: int,
        location: str,
        dimensions: str,
        count: str,
        quantity: Decimal,
        measured_on: str,
        measured_by: str,
        notes: str = "",
    ) -> int | None:
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO measurement_sheets (claim_id, item_id, location,"
                " dimensions, count, quantity, measured_on, measured_by,"
                " notes) VALUES (?,?,?,?,?,?,?,?,?)",
                (claim_id, item_id, location, dimensions, count, str(quantity), measured_on, measured_by, notes),
            )
        return cur.lastrowid

    def list_measurement_sheets(self, claim_id: int) -> list[dict[str, Any]]:
        return [
            dict(r)
            for r in self.conn.execute(
                "SELECT m.*, i.code AS item_code, i.description AS item_description,"
                " i.unit AS item_unit FROM measurement_sheets m"
                " JOIN items i ON i.id=m.item_id WHERE m.claim_id=?"
                " ORDER BY i.code, m.id",
                (claim_id,),
            )
        ]

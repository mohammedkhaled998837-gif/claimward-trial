"""Undo and correction paths for claims and their records."""

from __future__ import annotations

import json
from collections.abc import Mapping
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .domain import to_jsonable
from .store_archive_guard import archived_guard
from .store_identity import reason_too_long

if TYPE_CHECKING:
    from .store import Store


@archived_guard("deduction", "delete_deduction")
def _delete_deduction(self: Store, deduction_id: int) -> None:
    with self.conn:
        self.conn.execute("DELETE FROM deductions WHERE id=?", (deduction_id,))


@archived_guard("sheet", "delete_measurement_sheet")
def _delete_measurement_sheet(self: Store, sheet_id: int) -> None:
    with self.conn:
        self.conn.execute("DELETE FROM measurement_sheets WHERE id=?", (sheet_id,))


@archived_guard("claim", "delete_claim")
def _delete_claim(self: Store, claim_id: int) -> bool:
    """Cancel a draft claim (never a submitted/certified one)."""
    claim = self.get_claim(claim_id)
    if not claim or claim["status"] != "draft":
        return False
    with self.conn:
        self.conn.execute("DELETE FROM imported_files WHERE claim_id=?", (claim_id,))
        self.conn.execute("DELETE FROM measurement_sheets WHERE claim_id=?", (claim_id,))
        self.conn.execute("DELETE FROM deductions WHERE claim_id=?", (claim_id,))
        # A draft reached by withdrawing a submission may carry a
        # withholding recorded on it (never deducted: the claim never
        # certified) or a release credited in it.  Cancelling the
        # draft removes the first and undoes the second back to held,
        # so held money is never deleted with a draft.
        self.conn.execute(
            "UPDATE withholdings SET status='held', released_claim_id=NULL,"
            " released_claim_number=NULL, release_note='', release_date=''"
            " WHERE released_claim_id=?",
            (claim_id,),
        )
        self.conn.execute("DELETE FROM withholdings WHERE claim_id=?", (claim_id,))
        self.conn.execute("DELETE FROM claim_lines WHERE claim_id=?", (claim_id,))
        self.conn.execute("DELETE FROM claims WHERE id=?", (claim_id,))
    return True


@archived_guard("claim_dict", "create_corrected_claim")
def _create_corrected_claim(self: Store, original: dict[str, Any], cum_quantities: Mapping[int, Decimal]) -> int | None:
    """Draft corrected version of a certified claim, original preserved."""
    with self.conn:
        cur = self.conn.execute(
            "INSERT INTO claims (contract_id, number, period_from,"
            " period_to, is_final, delay_days_cumulative,"
            " retention_release_manual, advance_recovery_manual,"
            " version, supersedes_id, completion_certificate_date,"
            " delay_days_reason, prepared_by, consultant_name,"
            " correction_reason, price_adjustment_manual,"
            " price_adjustment_reason, acceleration_days_paid)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                original["contract_id"],
                original["number"],
                original["period_from"],
                original["period_to"],
                original["is_final"],
                original["delay_days_cumulative"],
                original["retention_release_manual"],
                original["advance_recovery_manual"],
                original["version"] + 1,
                original["id"],
                original.get("completion_certificate_date", ""),
                original.get("delay_days_reason", ""),
                original.get("prepared_by", ""),
                original.get("consultant_name", ""),
                original.get("correction_reason", ""),
                original.get("price_adjustment_manual", "0"),
                original.get("price_adjustment_reason", ""),
                original.get("acceleration_days_paid"),
            ),
        )
        claim_id = cur.lastrowid
        for item_id, qty in cum_quantities.items():
            self.conn.execute(
                "INSERT INTO claim_lines (claim_id, item_id, cum_qty) VALUES (?,?,?)", (claim_id, item_id, str(qty))
            )
        # Measurement sheets carry into the corrected version so its
        # screen and printout keep the evidence behind the quantities;
        # the original keeps its own. Without this the corrected claim
        # showed 0 sheets and the same measurement file could not be
        # re-imported to restore them (exact-file duplicate guard).
        self.conn.execute(
            "INSERT INTO measurement_sheets (claim_id, item_id,"
            " location, dimensions, count, quantity, measured_on,"
            " measured_by, notes, source) SELECT ?, item_id, location,"
            " dimensions, count, quantity, measured_on, measured_by,"
            " notes, 'carried' FROM measurement_sheets WHERE claim_id=?",
            (claim_id, original["id"]),
        )
    return claim_id


@archived_guard("claim", "supersede_claim")
def _supersede_claim(
    self: Store, original_id: int, corrected_id: int, snapshot: dict[str, Any], certificate_date: str = ""
) -> None:
    """Certify the corrected version; the original stays on record.

    Atomic like set_claim_status: original must still be certified
    and corrected still submitted, else the loser of a race between
    two program copies changes nothing and is refused by name.
    """
    with self._write_lock, self.conn:
        cur = self.conn.execute(
            "UPDATE claims SET status='superseded' WHERE id=? AND status='certified'", (original_id,)
        )
        if cur.rowcount != 1:
            row = self.conn.execute("SELECT status FROM claims WHERE id=?", (original_id,)).fetchone()
            current = row["status"] if row else "not found"
            raise ValueError(
                f"original claim is currently {current}, not certified, so "
                "the corrected version cannot supersede it; another "
                "copy may have done it first. Nothing was changed"
            )
        cur = self.conn.execute(
            "UPDATE claims SET status='certified',"
            " certified_snapshot_json=?, certified_at=datetime('now'),"
            " certificate_date=? WHERE id=? AND status='submitted'",
            (json.dumps(to_jsonable(snapshot)), certificate_date, corrected_id),
        )
        if cur.rowcount != 1:
            row = self.conn.execute("SELECT status FROM claims WHERE id=?", (corrected_id,)).fetchone()
            current = row["status"] if row else "not found"
            raise ValueError(
                f"corrected claim is currently {current}, not submitted, so "
                "it cannot become certified; another copy may have "
                "done it first. Nothing was changed"
            )
        # Payments already made against the original follow the
        # corrected version in the same transaction:
        # left on the superseded claim they showed as paid 0 on the
        # corrected row, so its full net could be paid a second
        # time.  Reversed payments keep their allocation on the
        # original as history; they count nowhere.
        self.conn.execute(
            "UPDATE payment_allocations SET claim_id=?"
            " WHERE claim_id=? AND payment_id IN"
            " (SELECT id FROM payments WHERE reversed=0)",
            (corrected_id, original_id),
        )


@archived_guard("claim", "return_claim_to_draft")
def _return_claim_to_draft(self: Store, claim_id: int) -> None:
    with self.conn:
        self.conn.execute(
            "UPDATE claims SET status='draft', snapshot_json=NULL, submitted_date='' WHERE id=? AND status='submitted'",
            (claim_id,),
        )


@archived_guard("claim", "return_claim")
def _return_claim(self: Store, claim_id: int, return_date: str, return_reason: str) -> bool:
    """Mark a submitted claim returned; its frozen claimed snapshot
    stays exactly as submitted and readable."""
    too_long = reason_too_long("return reason", return_reason)
    if too_long:
        raise ValueError(too_long)
    claim = self.get_claim(claim_id)
    if not claim or claim["status"] != "submitted":
        return False
    with self.conn:
        self.conn.execute(
            "UPDATE claims SET status='returned', returned_date=?, return_reason=? WHERE id=?",
            (return_date, return_reason, claim_id),
        )
    return True


@archived_guard("claim", "undo_return_claim")
def _undo_return_claim(self: Store, claim_id: int) -> bool:
    """Undo a return (recorded by mistake): back to submitted, but
    only while no rework version stands on it."""
    claim = self.get_claim(claim_id)
    if not claim or claim["status"] != "returned":
        return False
    rework = self.conn.execute("SELECT COUNT(*) AS n FROM claims WHERE rework_of_id=?", (claim_id,)).fetchone()["n"]
    if rework:
        return False
    with self.conn:
        self.conn.execute(
            "UPDATE claims SET status='submitted', returned_date='', return_reason='' WHERE id=?", (claim_id,)
        )
    return True


@archived_guard("claim_dict", "create_rework_claim")
def _create_rework_claim(self: Store, original: dict[str, Any]) -> int | None:
    """Draft reworked version of a returned claim, same number and
    period; the returned version is preserved untouched."""
    quantities = self.claim_quantities(original["id"])
    with self.conn:
        cur = self.conn.execute(
            "INSERT INTO claims (contract_id, number, period_from,"
            " period_to, is_final, delay_days_cumulative,"
            " retention_release_manual, advance_recovery_manual,"
            " version, rework_of_id, completion_certificate_date,"
            " delay_days_reason, prepared_by, consultant_name,"
            " correction_reason, price_adjustment_manual,"
            " price_adjustment_reason, acceleration_days_paid)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                original["contract_id"],
                original["number"],
                original["period_from"],
                original["period_to"],
                original["is_final"],
                original["delay_days_cumulative"],
                original["retention_release_manual"],
                original["advance_recovery_manual"],
                original["version"] + 1,
                original["id"],
                original.get("completion_certificate_date", ""),
                original.get("delay_days_reason", ""),
                original.get("prepared_by", ""),
                original.get("consultant_name", ""),
                original.get("correction_reason", ""),
                original.get("price_adjustment_manual", "0"),
                original.get("price_adjustment_reason", ""),
                original.get("acceleration_days_paid"),
            ),
        )
        claim_id = cur.lastrowid
        for item_id, qty in quantities.items():
            self.conn.execute(
                "INSERT INTO claim_lines (claim_id, item_id, cum_qty) VALUES (?,?,?)", (claim_id, item_id, str(qty))
            )
        # Measurement sheets carry into the rework so the engineer
        # corrects them instead of retyping; the returned version
        # keeps its own.
        self.conn.execute(
            "INSERT INTO measurement_sheets (claim_id, item_id,"
            " location, dimensions, count, quantity, measured_on,"
            " measured_by, notes, source) SELECT ?, item_id, location,"
            " dimensions, count, quantity, measured_on, measured_by,"
            " notes, 'carried' FROM measurement_sheets WHERE claim_id=?",
            (claim_id, original["id"]),
        )
    return claim_id

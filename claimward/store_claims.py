"""SQLite storage: claim drafts and their quantities.

Status transitions and the certified previous position live in
store_claim_status.py, deductions and measurement sheets in
store_claim_deductions.py; ClaimsMixin composes all three, so the
Store surface is unchanged.  Decimals are stored as TEXT so no
binary floating point ever touches money or quantities in the
database either.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from decimal import Decimal
from typing import Any

from .store_archive_guard import archived_guard
from .store_claim_deductions import ClaimDeductionsMixin
from .store_claim_status import ClaimStatusMixin
from .store_contracts import name_too_long, reason_too_long
from .store_host import StoreHost
from .store_identity import present


class ClaimsMixin(ClaimStatusMixin, ClaimDeductionsMixin, StoreHost):
    @archived_guard("contract", "create_claim")
    def create_claim(
        self,
        contract_id: int,
        period_from: str,
        period_to: str,
        is_final: int,
        delay_days: Decimal,
        retention_release_manual: Decimal,
        advance_recovery_manual: Decimal,
        cum_quantities: Mapping[int, Decimal],
        completion_certificate_date: str = "",
        delay_days_reason: str = "",
        prepared_by: str = "",
        consultant_name: str = "",
        correction_reason: str = "",
        price_adjustment_manual: Decimal | int = 0,
        price_adjustment_reason: str = "",
        acceleration_days_paid: Decimal | None = None,
    ) -> int | None:
        # Written reasons past the text limit are a paste accident,
        # not a reason; every over-limit one is named at once.
        reason_errors = [
            e
            for e in (
                reason_too_long("delay-days reason", delay_days_reason),
                reason_too_long("correction reason", correction_reason),
                reason_too_long("price-adjustment reason", price_adjustment_reason),
            )
            if e
        ]
        if reason_errors:
            raise ValueError("; ".join(reason_errors))
        # Signatory names past the name limit are a paste accident,
        # not a person; both named at once.
        name_errors = [
            e
            for e in (name_too_long("prepared_by", prepared_by), name_too_long("consultant_name", consultant_name))
            if e
        ]
        if name_errors:
            raise ValueError("; ".join(name_errors))
        contract = self.get_contract(contract_id)
        if contract and contract.get("archived"):
            # Archived contracts are excluded from the portfolio, so a
            # new claim would land hidden.  Unarchive
            # from the contract page first; nothing is saved.
            raise ValueError(
                "contract is archived"
                f" ({contract.get('archive_reason') or ''}); unarchive "
                "it from the contract page first. Nothing was saved."
            )
        # BEGIN IMMEDIATE before reading the number: a second copy of
        # the program on the same file waits here, then reads the
        # number after this claim, never the same one.
        with self.immediate():
            row = self.conn.execute(
                "SELECT next_claim_number AS n FROM contracts WHERE id=?", (contract_id,)
            ).fetchone()
            row = present(row, "contract")
            self.conn.execute(
                "UPDATE contracts SET next_claim_number = next_claim_number + 1 WHERE id=?", (contract_id,)
            )
            cur = self.conn.execute(
                "INSERT INTO claims (contract_id, number, period_from, period_to,"
                " is_final, delay_days_cumulative, retention_release_manual,"
                " advance_recovery_manual, completion_certificate_date,"
                " delay_days_reason, prepared_by, consultant_name,"
                " correction_reason, price_adjustment_manual,"
                " price_adjustment_reason, acceleration_days_paid)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    contract_id,
                    row["n"],
                    period_from,
                    period_to,
                    (is_final if isinstance(is_final, int) else 1 if is_final else 0),
                    str(delay_days),
                    str(retention_release_manual),
                    str(advance_recovery_manual),
                    completion_certificate_date,
                    delay_days_reason,
                    prepared_by,
                    consultant_name,
                    correction_reason,
                    str(price_adjustment_manual),
                    price_adjustment_reason,
                    str(acceleration_days_paid) if acceleration_days_paid is not None else None,
                ),
            )
            claim_id = cur.lastrowid
            for item_id, qty in cum_quantities.items():
                self.conn.execute(
                    "INSERT INTO claim_lines (claim_id, item_id, cum_qty) VALUES (?,?,?)", (claim_id, item_id, str(qty))
                )
        return claim_id

    def get_claim(self, claim_id: int) -> dict[str, Any] | None:
        row = self.conn.execute("SELECT * FROM claims WHERE id=?", (claim_id,)).fetchone()
        return dict(row) if row else None

    def list_claims(self, contract_id: int) -> list[dict[str, Any]]:
        return [
            dict(r)
            for r in self.conn.execute(
                "SELECT * FROM claims WHERE contract_id=? ORDER BY number, version", (contract_id,)
            )
        ]

    def claim_quantities(self, claim_id: int) -> dict[int, Decimal]:
        return {
            r["item_id"]: Decimal(r["cum_qty"])
            for r in self.conn.execute("SELECT * FROM claim_lines WHERE claim_id=?", (claim_id,))
        }

    def _write_claim_quantities(
        self,
        claim_id: int,
        cum_quantities: Mapping[int, Decimal],
        delay_days: Decimal,
        retention_release_manual: Decimal,
        advance_recovery_manual: Decimal,
        is_final: int,
        completion_certificate_date: str | None = None,
        delay_days_reason: str | None = None,
        replace: bool = False,
        prepared_by: str | None = None,
        consultant_name: str | None = None,
        correction_reason: str | None = None,
        price_adjustment_manual: Decimal | int | str | None = None,
        price_adjustment_reason: str | None = None,
        acceleration_days_paid: Decimal | str | None = None,
    ) -> None:
        # Only names written in this edit are checked: an inherited
        # stored name is not re-judged, so a legacy row stays
        # correctable from the screen.
        name_errors = [
            e
            for e in (
                name_too_long("prepared_by", prepared_by) if prepared_by is not None else None,
                name_too_long("consultant_name", consultant_name) if consultant_name is not None else None,
            )
            if e
        ]
        if name_errors:
            raise ValueError("; ".join(name_errors))
        # Only reasons written in this edit are checked: an inherited
        # stored reason is not re-judged, so a legacy draft stays
        # correctable from the screen.
        reason_errors = [
            e
            for e in (
                reason_too_long("delay-days reason", delay_days_reason) if delay_days_reason is not None else None,
                reason_too_long("correction reason", correction_reason) if correction_reason is not None else None,
                reason_too_long("price-adjustment reason", price_adjustment_reason)
                if price_adjustment_reason is not None
                else None,
            )
            if e
        ]
        if reason_errors:
            raise ValueError("; ".join(reason_errors))
        claim = self.get_claim(claim_id) or {}
        if completion_certificate_date is None:
            completion_certificate_date = claim.get("completion_certificate_date", "")
        if delay_days_reason is None:
            delay_days_reason = claim.get("delay_days_reason", "")
        if prepared_by is None:
            prepared_by = claim.get("prepared_by", "")
        if consultant_name is None:
            consultant_name = claim.get("consultant_name", "")
        if correction_reason is None:
            correction_reason = claim.get("correction_reason", "")
        if price_adjustment_manual is None:
            price_adjustment_manual = claim.get("price_adjustment_manual", "0")
        if price_adjustment_reason is None:
            price_adjustment_reason = claim.get("price_adjustment_reason", "")
        if acceleration_days_paid is None:
            acceleration_days_paid = claim.get("acceleration_days_paid")
        self.conn.execute(
            "UPDATE claims SET delay_days_cumulative=?,"
            " retention_release_manual=?, advance_recovery_manual=?,"
            " is_final=?, completion_certificate_date=?,"
            " delay_days_reason=?, prepared_by=?, consultant_name=?,"
            " correction_reason=?, price_adjustment_manual=?,"
            " price_adjustment_reason=?, acceleration_days_paid=?"
            " WHERE id=? AND status='draft'",
            (
                str(delay_days),
                str(retention_release_manual),
                str(advance_recovery_manual),
                is_final if isinstance(is_final, int) else 1 if is_final else 0,
                completion_certificate_date,
                delay_days_reason,
                prepared_by,
                consultant_name,
                correction_reason,
                str(price_adjustment_manual),
                price_adjustment_reason,
                str(acceleration_days_paid) if acceleration_days_paid is not None else None,
                claim_id,
            ),
        )
        if replace:
            # Manual edit: a cleared quantity cell removes the line,
            # so blank stays visibly unentered instead of silently
            # keeping the old figure.
            self.conn.execute("DELETE FROM claim_lines WHERE claim_id=?", (claim_id,))
        for item_id, qty in cum_quantities.items():
            self.conn.execute(
                "INSERT INTO claim_lines (claim_id, item_id, cum_qty)"
                " VALUES (?,?,?) ON CONFLICT(claim_id, item_id)"
                " DO UPDATE SET cum_qty=excluded.cum_qty",
                (claim_id, item_id, str(qty)),
            )

    @archived_guard("claim", "update_claim_quantities")
    def update_claim_quantities(
        self,
        claim_id: int,
        cum_quantities: Mapping[int, Decimal],
        delay_days: Decimal,
        retention_release_manual: Decimal,
        advance_recovery_manual: Decimal,
        is_final: int,
        completion_certificate_date: str | None = None,
        delay_days_reason: str | None = None,
        replace: bool = False,
        prepared_by: str | None = None,
        consultant_name: str | None = None,
        correction_reason: str | None = None,
        price_adjustment_manual: Decimal | int | str | None = None,
        price_adjustment_reason: str | None = None,
        acceleration_days_paid: Decimal | str | None = None,
    ) -> None:
        with self.conn:
            self._write_claim_quantities(
                claim_id,
                cum_quantities,
                delay_days,
                retention_release_manual,
                advance_recovery_manual,
                is_final,
                completion_certificate_date=completion_certificate_date,
                delay_days_reason=delay_days_reason,
                replace=replace,
                prepared_by=prepared_by,
                consultant_name=consultant_name,
                correction_reason=correction_reason,
                price_adjustment_manual=price_adjustment_manual,
                price_adjustment_reason=price_adjustment_reason,
                acceleration_days_paid=acceleration_days_paid,
            )

    @archived_guard("claim", "apply_measurement_import")
    def apply_measurement_import(
        self,
        claim_id: int,
        quantities: Mapping[int, Decimal],
        delay_days: Decimal,
        retention_release_manual: Decimal,
        advance_recovery_manual: Decimal,
        is_final: int,
        sheets: Sequence[Sequence[Any]],
        contract_id: int,
        sha256: str,
        filename: str,
        audit_details: str,
        replace_item_ids: Sequence[int] = (),
    ) -> None:
        """Quantities + sheets + file record + audit in ONE transaction.

        A kill or failure anywhere leaves none of it behind, so the same
        file can be imported again without double-counting sheets. The
        file's quantities replace the current quantity of every item it
        names, so its sheets replace the imported or carried sheets of
        those items in the same transaction; sheets entered by hand on
        this draft stay.
        """
        with self.conn:
            self._write_claim_quantities(
                claim_id, quantities, delay_days, retention_release_manual, advance_recovery_manual, is_final
            )
            replaced = 0
            for item_id in dict.fromkeys(replace_item_ids):
                cur = self.conn.execute(
                    "DELETE FROM measurement_sheets WHERE claim_id=? AND item_id=? AND source IN ('import', 'carried')",
                    (claim_id, item_id),
                )
                replaced += cur.rowcount
            if replaced:
                audit_details += f"; replaced {replaced} earlier imported/carried sheet(s)"
            self.conn.executemany(
                "INSERT INTO measurement_sheets (claim_id, item_id,"
                " location, dimensions, count, quantity, measured_on,"
                " measured_by, notes, source) VALUES (?,?,?,?,?,?,?,?,?,'import')",
                [(claim_id, sh[0], sh[1], sh[2], sh[3], str(sh[4]), sh[5], sh[6], sh[7]) for sh in sheets],
            )
            self.conn.execute(
                "INSERT INTO imported_files (contract_id, kind, sha256, filename, claim_id) VALUES (?,?,?,?,?)",
                (contract_id, "measurements", sha256, filename, claim_id),
            )
            self.conn.execute(
                "INSERT INTO audit_trail (contract_id, action, details) VALUES (?,?,?)",
                (contract_id, "measurements_imported", audit_details),
            )

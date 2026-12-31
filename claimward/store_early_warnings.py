"""Early warning register (SPD GCC 35).

GCC 35.1: the Contractor warns the Project Manager at the earliest
opportunity of specific likely future events or circumstances that
may adversely affect the quality of the work, increase the Contract
Price, or delay the execution of the Works.  The Project Manager may
require an estimate of the expected effect on the Contract Price and
Completion Date, provided as soon as reasonably possible.  GCC 35.2:
the Contractor cooperates on proposals to avoid or reduce the effect
and carries out any resulting instruction of the Project Manager.

Each warning is recorded as given — reference, the effect chosen
explicitly (quality / price / delay / other named, never defaulted),
the date warned and a written description.  An estimate request and
the estimate itself (price effect in a named currency and delay in
whole days, both written explicitly, zero allowed) are recorded when
they happen; a warning awaiting a requested estimate is named with
how long it has waited at a date the user chooses.  The resulting
Project Manager instruction is recorded by reference and date.  Every
step can be corrected or withdrawn from the screen with a written
reason; history is kept, so nothing is silently lost.
"""

from __future__ import annotations

from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .money import parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import reason_field, required_field
from .store_identity import field_date, identity_key, name_too_long, present, reason_too_long
from .store_register import insert_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

EFFECT_KINDS = ("quality", "price", "delay", "other_named")


_required = partial(required_field, check_length=False)


_reason = reason_field


ENTRY_FIELDS = (
    "reference",
    "effect_kind",
    "warned_date",
    "description",
    "estimate_requested_date",
)


def _list_early_warnings(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM early_warnings WHERE contract_id=? ORDER BY warned_date, id",
            (contract_id,),
        )
    ]


def _get_early_warning(self: Store, warning_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM early_warnings WHERE id=?", (warning_id,)).fetchone()
    return dict(row) if row else None


@archived_guard("contract", "create_early_warning")
def _create_early_warning(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        if not self.get_contract(contract_id):
            raise ValueError("contract not found — refused, nothing stored")
        reference = _required(fields, "reference")
        description = _required(fields, "description")
        for label, value in (("early warning reference", reference),):
            too_long = name_too_long(label, value)
            if too_long:
                raise ValueError(too_long)
        too_long = reason_too_long("early warning description", description)
        if too_long:
            raise ValueError(too_long)
        effect_kind = _required(fields, "effect_kind")
        if effect_kind not in EFFECT_KINDS:
            raise ValueError(
                f"effect_kind {effect_kind!r} is not one of {', '.join(EFFECT_KINDS)}"
                " — choose the expected effect explicitly; refused, nothing stored"
            )
        warned = field_date(fields, "warned_date", required=True)
        requested = field_date(fields, "estimate_requested_date")
        warned = present(warned, "warned")
        if requested is not None and requested < warned:
            raise ValueError(
                f"estimate requested {requested.isoformat()} before the warning"
                f" {warned.isoformat()} — refused, nothing stored"
            )
        dup = next(
            (
                w
                for w in self.list_early_warnings(contract_id)
                if identity_key(w["reference"]) == identity_key(reference)
            ),
            None,
        )
        if dup:
            raise ValueError(
                f"early warning {reference} is the same warning as recorded"
                f" {dup['reference']} (case/space/invisible variants are one"
                " document) — same reference twice refused, nothing stored"
            )
        history = f"warned {warned.isoformat()} ({effect_kind}): {description}"
        if requested is not None:
            history += f"; estimate requested {requested.isoformat()}"
        return insert_entry(
            self.conn,
            "early_warnings",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                effect_kind,
                warned.isoformat(),
                description,
                requested.isoformat() if requested else None,
                history,
            ),
        )


@archived_guard("early_warning", "record_early_warning_estimate")
def _record_early_warning_estimate(self: Store, warning_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_early_warning(warning_id)
        if not row:
            raise ValueError("early warning not found — refused, nothing changed")
        if row["status"] != "standing":
            raise ValueError(
                f"early warning {row['reference']} is cancelled — restore it"
                " before recording an estimate; refused, nothing changed"
            )
        estimate_date = field_date(fields, "estimate_date", required=True)
        estimate_date = present(estimate_date, "estimate_date")
        if estimate_date.isoformat() < row["warned_date"]:
            raise ValueError(
                f"estimate dated {estimate_date.isoformat()} before the warning"
                f" {row['warned_date']} — refused, nothing changed"
            )
        price_raw = _required(fields, "estimate_price_effect")
        price = parse_decimal(price_raw, "estimate_price_effect")
        currency = _required(fields, "estimate_currency")
        too_long = name_too_long("estimate currency", currency)
        if too_long:
            raise ValueError(too_long)
        delay_raw = _required(fields, "estimate_delay_days")
        if not delay_raw.isascii() or not delay_raw.isdigit():
            raise ValueError(
                f"estimate_delay_days {delay_raw!r} is not a plain whole number"
                " of days (write 0 if no delay is expected) — refused,"
                " nothing changed"
            )
        delay_days = int(delay_raw)
        history = (
            f"{row['history']}; estimate {estimate_date.isoformat()}: price"
            f" effect {price} {currency}, delay {delay_days} day(s)"
        )
        update_entry(
            self.conn,
            "early_warnings",
            ("estimate_date", "estimate_price_effect", "estimate_currency", "estimate_delay_days", "history"),
            (estimate_date.isoformat(), str(price), currency, delay_days, history),
            warning_id,
        )


@archived_guard("early_warning", "withdraw_early_warning_estimate")
def _withdraw_early_warning_estimate(self: Store, warning_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_early_warning(warning_id)
        if not row:
            raise ValueError("early warning not found — refused, nothing changed")
        if not row["estimate_date"]:
            raise ValueError(f"early warning {row['reference']} has no estimate to withdraw — refused, nothing changed")
        reason = _reason(fields, "estimate withdrawal reason")
        history = (
            f"{row['history']}; estimate {row['estimate_date']} withdrawn"
            f" (was {row['estimate_price_effect']} {row['estimate_currency']},"
            f" delay {row['estimate_delay_days']} day(s)): {reason}"
        )
        self.conn.execute(
            "UPDATE early_warnings SET estimate_date=NULL,"
            " estimate_price_effect=NULL, estimate_currency='',"
            " estimate_delay_days=NULL, history=? WHERE id=?",
            (history, warning_id),
        )
        self.conn.commit()


@archived_guard("early_warning", "record_early_warning_instruction")
def _record_early_warning_instruction(self: Store, warning_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_early_warning(warning_id)
        if not row:
            raise ValueError("early warning not found — refused, nothing changed")
        if row["status"] != "standing":
            raise ValueError(
                f"early warning {row['reference']} is cancelled — restore it"
                " before recording an instruction; refused, nothing changed"
            )
        reference = _required(fields, "instruction_reference")
        too_long = name_too_long("instruction reference", reference)
        if too_long:
            raise ValueError(too_long)
        instruction_date = field_date(fields, "instruction_date", required=True)
        instruction_date = present(instruction_date, "instruction_date")
        if instruction_date.isoformat() < row["warned_date"]:
            raise ValueError(
                f"instruction dated {instruction_date.isoformat()} before the"
                f" warning {row['warned_date']} — refused, nothing changed"
            )
        history = f"{row['history']}; PM instruction {reference} {instruction_date.isoformat()}"
        update_entry(
            self.conn,
            "early_warnings",
            ("instruction_reference", "instruction_date", "history"),
            (reference, instruction_date.isoformat(), history),
            warning_id,
        )


@archived_guard("early_warning", "withdraw_early_warning_instruction")
def _withdraw_early_warning_instruction(self: Store, warning_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_early_warning(warning_id)
        if not row:
            raise ValueError("early warning not found — refused, nothing changed")
        if not row["instruction_reference"]:
            raise ValueError(
                f"early warning {row['reference']} has no instruction to withdraw — refused, nothing changed"
            )
        reason = _reason(fields, "instruction withdrawal reason")
        history = (
            f"{row['history']}; PM instruction {row['instruction_reference']}"
            f" {row['instruction_date']} withdrawn: {reason}"
        )
        self.conn.execute(
            "UPDATE early_warnings SET instruction_reference='', instruction_date=NULL, history=? WHERE id=?",
            (history, warning_id),
        )
        self.conn.commit()


@archived_guard("early_warning", "correct_early_warning")
def _correct_early_warning(self: Store, warning_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = self.get_early_warning(warning_id)
        if not row:
            raise ValueError("early warning not found — refused, nothing changed")
        description = _required(fields, "description")
        too_long = reason_too_long("early warning description", description)
        if too_long:
            raise ValueError(too_long)
        reason = _reason(fields, "early warning correction reason")
        history = f"{row['history']}; description corrected: {reason}"
        update_entry(self.conn, "early_warnings", ("description", "history"), (description, history), warning_id)


@archived_guard("early_warning", "set_early_warning_status")
def _set_early_warning_status(self: Store, warning_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = self.get_early_warning(warning_id)
        if not row:
            raise ValueError("early warning not found — refused, nothing changed")
        reason = str(reason or "").strip()
        if not reason:
            raise ValueError(
                "a written reason is required to cancel or restore an early warning — refused, nothing changed"
            )
        too_long = reason_too_long("early warning status reason", reason)
        if too_long:
            raise ValueError(too_long)
        if status == "cancelled" and row["status"] != "standing":
            raise ValueError(f"early warning {row['reference']} is already cancelled — refused, nothing changed")
        if status == "standing" and row["status"] != "cancelled":
            raise ValueError(f"early warning {row['reference']} already stands — refused, nothing changed")
        verb = "cancelled" if status == "cancelled" else "restored"
        history = f"{row['history']}; {verb}: {reason}"
        update_entry(self.conn, "early_warnings", ("status", "history"), (status, history), warning_id)


def _early_warning_exposure(self: Store, contract_id: int) -> dict[str, Decimal]:
    """Standing estimated price effect per currency, never mixed."""
    totals: dict[str, Decimal] = {}
    for w in self.list_early_warnings(contract_id):
        if w["status"] == "standing" and w["estimate_price_effect"] is not None:
            currency = str(w["estimate_currency"])
            totals[currency] = totals.get(currency, Decimal("0")) + Decimal(w["estimate_price_effect"])
    return totals

"""Dayworks register (SPD GCC 55.1-55.3).

Dayworks rates are used only when the Project Manager has given
written instructions in advance (55.1).  Work paid as Dayworks is
recorded on approved forms, each verified and signed by the
Project Manager within two days of the work being done (55.2),
and the Contractor is paid subject to obtaining signed forms
(55.3).  The register records instructions and forms exactly as
issued; a form is payable only when it and its instruction stand,
the work was instructed in advance, and the form is signed.
Signing late is a recorded fact named by days, not a refusal.
Totals are per currency and currencies are never converted.

Each form is a valued sheet: every line names its category
(labour, plant or material), quantity (hours for labour and plant)
and the user's rate; category subtotals sum to the sheet subtotal,
and the sheet total adds the percentage the user writes on the
form.  No percentage is assumed: a blank is refused by name and an
explicit 0 means no uplift.  Forms recorded before categories and
percentages existed keep their amount, with no percentage recorded.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .money import ZERO, parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
from .store_identity import identity_key
from .store_register import insert_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

DAYWORK_CATEGORIES = ("labour", "plant", "material")


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "instruction_date",
    "description",
    "currency",
)


def _parse_lines(raw: str) -> list[tuple[str, str, str, Decimal, Decimal]]:
    lines: list[tuple[str, str, str, Decimal, Decimal]] = []
    errors: list[str] = []
    for number, text in enumerate(raw.splitlines(), start=1):
        text = text.strip()
        if not text:
            continue
        parts = [part.strip() for part in text.split("|")]
        if len(parts) != 5 or not all(parts):
            errors.append(
                f"lines line {number}: {text!r} is not "
                "'category | resource | unit | quantity | rate' with "
                "every field filled — refused, nothing stored"
            )
            continue
        category, resource, unit, quantity_text, rate_text = parts
        if category not in DAYWORK_CATEGORIES:
            errors.append(
                f"lines line {number}: category {category!r} is not labour, plant or material — refused, nothing stored"
            )
            continue
        try:
            quantity = parse_decimal(quantity_text, f"lines line {number} quantity")
            rate = parse_decimal(rate_text, f"lines line {number} rate")
        except ValueError as exc:
            errors.append(str(exc))
            continue
        if quantity <= 0 or rate <= 0:
            errors.append(
                f"lines line {number}: quantity {quantity} and rate {rate} "
                "must both be above zero — refused, nothing stored"
            )
            continue
        lines.append((category, resource, unit, quantity, rate))
    if errors:
        raise ValueError("; ".join(errors))
    if not lines:
        raise ValueError(
            "lines is required: at least one 'category | resource | unit | "
            "quantity | rate' line — refused, nothing stored"
        )
    return lines


def daywork_sheet_valuation(
    form: dict[str, Any],
) -> tuple[dict[str, Decimal], Decimal, Decimal, Decimal]:
    """(category subtotals, subtotal, uplift, sheet total), Decimal."""
    subtotals: dict[str, Decimal] = {}
    for line in form["lines"]:
        value = Decimal(line["quantity"]) * Decimal(line["rate"])
        category = line.get("category") or ""
        subtotals[category] = subtotals.get(category, ZERO) + value
    subtotal = sum(subtotals.values(), ZERO)
    total = Decimal(form["amount"])
    return subtotals, subtotal, total - subtotal, total


def _list_daywork_instructions(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM daywork_instructions WHERE contract_id=? ORDER BY instruction_date, id",
            (contract_id,),
        )
    ]


def _get_daywork_instruction(self: Store, instruction_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM daywork_instructions WHERE id=?", (instruction_id,)).fetchone()
    return dict(row) if row else None


@archived_guard("contract", "create_daywork_instruction")
def _create_daywork_instruction(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        raw_date = str(fields.get("instruction_date") or "").strip()
        if not raw_date:
            raise ValueError("instruction_date is required — refused, nothing stored")
        instruction_date = parse_date(raw_date, "instruction_date")
        description = _required(fields, "description")
        currency = _required(fields, "currency")
        for row in _list_daywork_instructions(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"daywork instruction {reference} is the same instruction "
                    f"as recorded {row['reference']} (case/space/invisible "
                    "variants are one instruction) — same reference twice "
                    "refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "daywork_instructions",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                instruction_date,
                description,
                currency,
                f"recorded instruction {reference} {currency} on {instruction_date}",
            ),
        )


@archived_guard("daywork_instruction", "set_daywork_instruction_status")
def _set_daywork_instruction_status(self: Store, instruction_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_daywork_instruction(self, instruction_id)
        if not row:
            raise ValueError("daywork instruction not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"daywork instruction {row['reference']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "daywork_instructions", ("status", "history"), (status, history), instruction_id)


def _with_lines(self: Store, row: dict[str, Any]) -> dict[str, Any]:
    row["lines"] = [
        dict(r)
        for r in self.conn.execute(
            "SELECT category, resource, unit, quantity, rate FROM daywork_form_lines WHERE form_id=? ORDER BY id",
            (row["id"],),
        )
    ]
    return row


def _list_daywork_forms(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        _with_lines(self, dict(r))
        for r in self.conn.execute(
            "SELECT f.*, i.reference AS instruction_reference, "
            "i.instruction_date, i.currency, i.status AS instruction_status "
            "FROM daywork_forms f "
            "JOIN daywork_instructions i ON i.id=f.instruction_id "
            "WHERE i.contract_id=? ORDER BY f.work_date, f.id",
            (contract_id,),
        )
    ]


def _get_daywork_form(self: Store, form_id: int) -> dict[str, Any] | None:
    row = self.conn.execute(
        "SELECT f.*, i.reference AS instruction_reference, "
        "i.instruction_date, i.currency, i.status AS instruction_status, "
        "i.contract_id "
        "FROM daywork_forms f "
        "JOIN daywork_instructions i ON i.id=f.instruction_id "
        "WHERE f.id=?",
        (form_id,),
    ).fetchone()
    return _with_lines(self, dict(row)) if row else None


@archived_guard("daywork_instruction", "create_daywork_form")
def _create_daywork_form(self: Store, instruction_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        instruction = _get_daywork_instruction(self, instruction_id)
        if not instruction:
            raise ValueError("daywork instruction not found — nothing stored")
        if instruction["status"] != "standing":
            raise ValueError(
                f"daywork instruction {instruction['reference']} is "
                f"{instruction['status']}; a form cannot be recorded under "
                "it — nothing stored"
            )
        reference = _required(fields, "reference")
        raw_date = str(fields.get("work_date") or "").strip()
        if not raw_date:
            raise ValueError("work_date is required — refused, nothing stored")
        work_date = parse_date(raw_date, "work_date")
        lines = _parse_lines(str(fields.get("lines") or ""))
        raw_percentage = str(fields.get("percentage") or "").strip()
        if not raw_percentage:
            raise ValueError(
                "percentage is required: write the percentage from the "
                "contract, or 0 for no uplift — refused, nothing stored"
            )
        percentage = parse_decimal(raw_percentage, "percentage")
        if percentage < 0:
            raise ValueError(f"percentage {percentage} is below zero — refused, nothing stored")
        for row in _list_daywork_forms(self, instruction["contract_id"]):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"daywork form {reference} is the same form as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one form) — same reference twice refused, nothing stored"
                )
        subtotal = sum((quantity * rate for _, _, _, quantity, rate in lines), ZERO)
        amount = subtotal * (Decimal(1) + percentage / Decimal(100))
        cur = self.conn.execute(
            "INSERT INTO daywork_forms (instruction_id, reference, work_date, amount, percentage, history) "
            "VALUES (?,?,?,?,?,?)",
            (
                instruction_id,
                reference,
                work_date,
                str(amount),
                str(percentage),
                f"recorded form {reference} work {work_date} subtotal {subtotal} plus {percentage}% = {amount}",
            ),
        )
        form_id = cur.lastrowid
        self.conn.executemany(
            "INSERT INTO daywork_form_lines (form_id, category, resource, unit, quantity, rate) VALUES (?,?,?,?,?,?)",
            [
                (form_id, category, resource, unit, str(quantity), str(rate))
                for category, resource, unit, quantity, rate in lines
            ],
        )
        self.conn.commit()
        return form_id


@archived_guard("daywork_form", "sign_daywork_form")
def _sign_daywork_form(self: Store, form_id: int, signed_date_raw: str, signer: str) -> None:
    with self.immediate():
        row = _get_daywork_form(self, form_id)
        if not row:
            raise ValueError("daywork form not found — nothing changed")
        if row["signed_date"]:
            raise ValueError(
                f"daywork form {row['reference']} is already signed on "
                f"{row['signed_date']} by {row['signer']}; withdraw the "
                "signature with a reason before signing again — nothing changed"
            )
        if not str(signed_date_raw or "").strip():
            raise ValueError("signed_date is required — refused, nothing changed")
        signed_date = parse_date(str(signed_date_raw).strip(), "signed_date")
        signer = _required({"signer": signer}, "signer")
        if signed_date < row["work_date"]:
            raise ValueError(
                f"signed_date {signed_date} is before the work date "
                f"{row['work_date']} of form {row['reference']} — refused, "
                "nothing changed"
            )
        history = (row["history"] + f"\nsigned {signed_date} by {signer}").strip()
        update_entry(
            self.conn, "daywork_forms", ("signed_date", "signer", "history"), (signed_date, signer, history), form_id
        )


@archived_guard("daywork_form", "unsign_daywork_form")
def _unsign_daywork_form(self: Store, form_id: int, reason: str) -> None:
    with self.immediate():
        row = _get_daywork_form(self, form_id)
        if not row:
            raise ValueError("daywork form not found — nothing changed")
        reason = _reason(reason)
        if not row["signed_date"]:
            raise ValueError(
                f"daywork form {row['reference']} is not signed; there is no signature to withdraw — nothing changed"
            )
        history = (
            row["history"] + f"\nsignature withdrawn (was {row['signed_date']} by {row['signer']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE daywork_forms SET signed_date=NULL, signer='', history=? WHERE id=?",
            (history, form_id),
        )
        self.conn.commit()


@archived_guard("daywork_form", "set_daywork_form_status")
def _set_daywork_form_status(self: Store, form_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_daywork_form(self, form_id)
        if not row:
            raise ValueError("daywork form not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"daywork form {row['reference']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "daywork_forms", ("status", "history"), (status, history), form_id)


def daywork_form_standing(row: dict[str, Any]) -> tuple[bool, bool, str]:
    """(payable, signed_late, named reason when not payable)."""
    if row["status"] != "standing":
        return False, False, f"form {row['status']} — not payable"
    if row["instruction_status"] != "standing":
        return (
            False,
            False,
            f"instruction {row['instruction_reference']} {row['instruction_status']} — not payable",
        )
    if row["work_date"] < row["instruction_date"]:
        return (
            False,
            False,
            f"work {row['work_date']} before instruction "
            f"{row['instruction_date']}: not instructed in advance "
            "(GCC 55.1) — not payable",
        )
    if not row["signed_date"]:
        return (
            False,
            False,
            "unsigned: payment is subject to a signed form (GCC 55.3) — not payable",
        )
    late_days = (date.fromisoformat(row["signed_date"]) - date.fromisoformat(row["work_date"])).days - 2
    return True, late_days > 0, ""


def _daywork_totals(self: Store, contract_id: int) -> dict[str, dict[str, Decimal]]:
    totals: dict[str, dict[str, Decimal]] = {}
    for row in _list_daywork_forms(self, contract_id):
        bucket = totals.setdefault(
            row["currency"],
            {"payable": ZERO, "signed_late": ZERO, "not_payable": ZERO},
        )
        amount = Decimal(row["amount"])
        payable, signed_late, _ = daywork_form_standing(row)
        if payable:
            bucket["payable"] += amount
            if signed_late:
                bucket["signed_late"] += amount
        elif row["status"] == "standing" and row["instruction_status"] == "standing":
            bucket["not_payable"] += amount
    return totals

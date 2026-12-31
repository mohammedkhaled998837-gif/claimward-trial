"""Program and progress reports register (SPD GCC 30.1-30.3).

Within the PCC time after the Letter of Acceptance the Contractor
submits a Program for the Project Manager's approval and may revise
it at any time (GCC 30.1); an update shows actual progress and its
effect on the remaining work (GCC 30.2).  Progress reports with an
updated Program are submitted at intervals no longer than the PCC
period; if an updated Program is not submitted within that period
the PM may withhold the PCC amount from the next payment certificate
until the next payment after the overdue Program is submitted
(GCC 30.3).  Each submission is recorded exactly as made: kind
chosen explicitly, submitted and data dates, planned and actual
percent complete written explicitly (write 0, never blank), forecast
completion, the next due date from the PCC interval, and the PCC
withholding amount and currency.  The latest standing submission is
current; lateness and withholding exposure are judged only at an
as-of date the engineer chooses, and the exposure is the current
submission's PCC amount once, never summed over history.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .money import ZERO, parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field, withholding_field
from .store_identity import identity_key
from .store_register import insert_entry

if TYPE_CHECKING:
    from .store import Store

KINDS = {
    "initial_program": "initial program",
    "revised_program": "revised program",
    "progress_report": "progress report with updated program",
}


_required = partial(required_field, label_in_message=True)


ENTRY_FIELDS = (
    "reference",
    "kind",
    "submitted_date",
    "data_date",
    "planned_percent",
    "actual_percent",
    "forecast_completion_date",
    "next_due_date",
    "withholding_amount",
    "currency",
)


def _date(fields: dict[str, Any], key: str) -> str:
    raw = str(fields.get(key) or "").strip()
    if not raw:
        raise ValueError(f"{key} is required — refused, nothing stored")
    try:
        return parse_date(raw, key)
    except ValueError as exc:
        raise ValueError(f"{exc} — refused, nothing stored") from exc


def _percent(fields: dict[str, Any], key: str) -> Decimal:
    raw = str(fields.get(key) or "").strip()
    if not raw:
        raise ValueError(f"{key} is required: write the percent explicitly, 0 if none — refused, nothing stored")
    value = parse_decimal(raw, key)
    if value < 0 or value > 100:
        raise ValueError(f"{key} {value} is outside 0-100 percent — refused, nothing stored")
    return value


_reason = reason_text


def _list_program_reports(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM program_reports WHERE contract_id=? ORDER BY submitted_date, id",
            (contract_id,),
        )
    ]


def _get_program_report(self: Store, report_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM program_reports WHERE id=?", (report_id,)).fetchone()
    return dict(row) if row else None


@archived_guard("contract", "create_program_report")
def _create_program_report(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference", "reference")
        kind = str(fields.get("kind") or "").strip()
        if kind not in KINDS:
            raise ValueError(
                "kind is required: choose initial program, revised program, "
                "or progress report explicitly — refused, nothing stored"
            )
        submitted = _date(fields, "submitted_date")
        data_date = _date(fields, "data_date")
        if data_date > submitted:
            raise ValueError(f"data_date {data_date} is after submitted_date {submitted} — refused, nothing stored")
        planned = _percent(fields, "planned_percent")
        actual = _percent(fields, "actual_percent")
        forecast = _date(fields, "forecast_completion_date")
        if forecast < data_date:
            raise ValueError(
                f"forecast_completion_date {forecast} is before data_date {data_date} — refused, nothing stored"
            )
        next_due = _date(fields, "next_due_date")
        if next_due <= submitted:
            raise ValueError(
                f"next_due_date {next_due} is not after submitted_date {submitted}: "
                "the PCC interval must run forward — refused, nothing stored"
            )
        amount, currency = withholding_field(fields)
        for row in _list_program_reports(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"program report {reference} is the same submission as "
                    f"recorded {row['reference']} (case/space/invisible "
                    "variants are one submission) — same reference twice "
                    "refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "program_reports",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                kind,
                submitted,
                data_date,
                str(planned),
                str(actual),
                forecast,
                next_due,
                str(amount),
                currency,
                f"recorded {reference} submitted {submitted}, planned {planned}%, "
                f"actual {actual}%, next due {next_due}, PCC withholding {amount} {currency}",
            ),
        )


def _update(self: Store, row: dict[str, Any], assignments: str, values: tuple[Any, ...], note: str) -> None:
    history = (row["history"] + f"\n{note}").strip()
    self.conn.execute(
        f"UPDATE program_reports SET {assignments}, history=? WHERE id=?",
        (*values, history, row["id"]),
    )
    self.conn.commit()


def _standing(self: Store, report_id: int) -> dict[str, Any]:
    row = _get_program_report(self, report_id)
    if not row:
        raise ValueError("program report not found — nothing changed")
    if row["status"] != "standing":
        raise ValueError(f"program report {row['reference']} is {row['status']} — nothing changed")
    return row


@archived_guard("program_report", "approve_program_report")
def _approve_program_report(self: Store, report_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing(self, report_id)
        approved = _date(fields, "approved_date")
        if approved < row["submitted_date"]:
            raise ValueError(
                f"approved_date {approved} is before submitted_date {row['submitted_date']} — refused, nothing stored"
            )
        note = f"PM approved {approved}"
        if row["approved_date"]:
            note += f" (corrected from {row['approved_date']}: {_reason(fields.get('reason'))})"
        _update(self, row, "approved_date=?", (approved,), note)


@archived_guard("program_report", "withdraw_program_approval")
def _withdraw_program_approval(self: Store, report_id: int, reason: str) -> None:
    with self.immediate():
        row = _standing(self, report_id)
        if not row["approved_date"]:
            raise ValueError(f"{row['reference']} has no approval to withdraw — nothing changed")
        _update(
            self,
            row,
            "approved_date=NULL",
            (),
            f"approval withdrawn (was {row['approved_date']}): {_reason(reason)}",
        )


@archived_guard("program_report", "set_program_report_status")
def _set_program_report_status(self: Store, report_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_program_report(self, report_id)
        if not row:
            raise ValueError("program report not found — nothing changed")
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"program report {row['reference']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        _update(self, row, "status=?", (status,), f"{status}: {_reason(reason)}")


def current_program_report(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    standing = [r for r in rows if r["status"] == "standing"]
    return standing[-1] if standing else None


def program_variance(row: dict[str, Any]) -> Decimal:
    """Actual minus planned percent complete, in percentage points."""
    return Decimal(row["actual_percent"]) - Decimal(row["planned_percent"])


def program_standing(rows: list[dict[str, Any]], as_of: date | None) -> tuple[str, dict[str, Decimal]]:
    """(named standing of the current submission, GCC 30.3 exposure)."""
    current = current_program_report(rows)
    if current is None:
        return "no standing program or progress report recorded", {}
    variance = program_variance(current)
    if variance < 0:
        pace = f"{variance} points behind plan"
    elif variance > 0:
        pace = f"+{variance} points ahead of plan"
    else:
        pace = "on plan"
    text = (
        f"current {current['reference']}: planned {current['planned_percent']}%, "
        f"actual {current['actual_percent']}% ({pace}), "
        f"forecast completion {current['forecast_completion_date']}, "
        f"next submission due {current['next_due_date']}"
    )
    if current["approved_date"]:
        text += f", PM approved {current['approved_date']} —"
    if as_of is not None and as_of > date.fromisoformat(current["next_due_date"]):
        overdue = (as_of - date.fromisoformat(current["next_due_date"])).days
        text += f", next submission overdue by {overdue} days at {as_of.isoformat()}"
        amount = Decimal(current["withholding_amount"])
        if amount > ZERO:
            currency = " ".join(str(current["currency"]).split())
            return text, {currency: amount}
    return text, {}

"""Extension of the intended completion date (SPD GCC 31/32).

GCC 31.1: the Project Manager extends the Intended Completion Date
when a Compensation Event or a Variation makes completion by that
date impossible without acceleration at extra cost. GCC 31.2: the
PM decides whether and by how much within 21 days of the contractor
asking with full supporting information. GCC 32.1: an accepted
acceleration proposal adjusts the date earlier, confirmed by both
parties.

The register records each decision as its own document: reference,
decision date, cause kind chosen explicitly (never defaulted), the
new intended date and the written reason. The contract's original
completion date is never overwritten; the revised date is the last
standing decision, and delay/early derivation reads it. Cancelling
or restoring a decision needs a written reason and keeps history,
so every step is reversible from the screen.
"""

from __future__ import annotations

from datetime import date
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import required_field
from .store_identity import field_date, identity_key, name_too_long, present, reason_too_long
from .store_register import get_entry, insert_entry, list_entries, update_entry

if TYPE_CHECKING:
    from .store import Store

CAUSE_KINDS = ("compensation_event", "variation", "acceleration", "other_named")
DAY_FIELDS = ("days_claimed", "days_assessed", "days_granted")


def _days(fields: dict[str, Any], name: str) -> int | None:
    text = str(fields.get(name) or "").strip()
    if not text:
        return None
    if not text.isdigit():
        raise ValueError(f"{name} {text!r} is not a whole number of days entered by the user — refused, nothing stored")
    if len(text.lstrip("0")) > 18:
        raise ValueError(f"{name} {text!r} is too large to record — refused, nothing stored")
    return int(text)


def _eot_totals(self: Store, contract_id: int) -> dict[str, Any]:
    standing = [e for e in self.list_completion_extensions(contract_id) if e["status"] == "standing"]
    totals: dict[str, Any] = {
        name: sum(int(e[name]) for e in standing if e.get(name) is not None) for name in DAY_FIELDS
    }
    totals["decisions"] = len(standing)
    totals["revised_completion_date"] = self.revised_completion_date(contract_id)
    return totals


_required = partial(required_field, check_length=False)


def _list_completion_extensions(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "completion_extensions", contract_id, "decision_date")


def _get_completion_extension(self: Store, extension_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "completion_extensions", extension_id)


def _revised_completion_date(self: Store, contract_id: int) -> str:
    contract = self.get_contract(contract_id)
    if not contract:
        return ""
    standing = [e for e in self.list_completion_extensions(contract_id) if e["status"] == "standing"]
    if standing:
        return str(standing[-1]["new_intended_date"])
    return str(contract.get("completion_date") or "")


@archived_guard("contract", "create_completion_extension")
def _create_completion_extension(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        contract = self.get_contract(contract_id)
        if not contract:
            raise ValueError("contract not found — refused, nothing stored")
        original = str(contract.get("completion_date") or "")
        if not original:
            raise ValueError(
                "contract completion date is not recorded in the settings;"
                " record the original intended completion date before an"
                " extension decision — refused, nothing stored"
            )
        reference = _required(fields, "reference")
        too_long = name_too_long("extension reference", reference)
        if too_long:
            raise ValueError(too_long)
        reason = _required(fields, "reason")
        too_long = reason_too_long("extension reason", reason)
        if too_long:
            raise ValueError(too_long)
        cause = _required(fields, "cause_kind")
        if cause not in CAUSE_KINDS:
            raise ValueError(
                f"cause_kind {cause!r} is not one of {', '.join(CAUSE_KINDS)}"
                " — choose the decision cause explicitly; refused, nothing stored"
            )
        decision = field_date(fields, "decision_date", required=True)
        new_date = field_date(fields, "new_intended_date", required=True)
        decision = present(decision, "decision")
        new_date = present(new_date, "new_date")
        existing = self.list_completion_extensions(contract_id)
        dup = next(
            (e for e in existing if identity_key(e["reference"]) == identity_key(reference)),
            None,
        )
        if dup:
            raise ValueError(
                f"extension decision {reference} is the same decision as"
                f" recorded {dup['reference']} (case/space/invisible variants"
                " are one document) — same reference twice refused,"
                " nothing stored"
            )
        current_raw = self.revised_completion_date(contract_id)
        current = date.fromisoformat(current_raw)
        if cause == "acceleration":
            if new_date >= current:
                raise ValueError(
                    f"acceleration decision {reference} sets {new_date.isoformat()},"
                    f" which is not before the current intended completion date"
                    f" {current_raw} (GCC 32 adjusts it earlier) — refused,"
                    " nothing stored"
                )
        elif new_date <= current:
            raise ValueError(
                f"extension decision {reference} sets {new_date.isoformat()},"
                f" which is not after the current intended completion date"
                f" {current_raw} (GCC 31 extends it) — refused, nothing stored"
            )
        days = {name: _days(fields, name) for name in DAY_FIELDS}
        delay_event = str(fields.get("delay_event_number") or "").strip()
        if delay_event:
            known = [
                r[0] for r in self.conn.execute("SELECT number FROM claim_events WHERE contract_id=?", (contract_id,))
            ]
            match = next((n for n in known if identity_key(n) == identity_key(delay_event)), None)
            if match is None:
                raise ValueError(
                    f"delay event {delay_event} is not a recorded claim/delay"
                    " event on this contract — refused, nothing stored"
                )
            delay_event = match
        move = abs((new_date - current).days)
        if days["days_granted"] is not None and days["days_granted"] != move:
            raise ValueError(
                f"days_granted {days['days_granted']} does not match the"
                f" {move} days from {current_raw} to {new_date.isoformat()}"
                " — the granted days and the revised date must agree;"
                " refused, nothing stored"
            )
        history = (
            f"recorded decision {decision.isoformat()} cause {cause} {current_raw} -> {new_date.isoformat()}: {reason}"
        )
        return insert_entry(
            self.conn,
            "completion_extensions",
            (
                "contract_id",
                "reference",
                "decision_date",
                "cause_kind",
                "previous_intended_date",
                "new_intended_date",
                "reason",
                "history",
                "delay_event_number",
                "days_claimed",
                "days_assessed",
                "days_granted",
            ),
            (
                contract_id,
                reference,
                decision.isoformat(),
                cause,
                current_raw,
                new_date.isoformat(),
                reason,
                history,
                delay_event,
                days["days_claimed"],
                days["days_assessed"],
                days["days_granted"],
            ),
        )


@archived_guard("extension", "set_completion_extension_status")
def _set_completion_extension_status(self: Store, extension_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = self.get_completion_extension(extension_id)
        if not row:
            raise ValueError("extension decision not found — refused, nothing changed")
        reason = str(reason or "").strip()
        if not reason:
            raise ValueError(
                "a written reason is required to cancel or restore an extension decision — refused, nothing changed"
            )
        too_long = reason_too_long("extension status reason", reason)
        if too_long:
            raise ValueError(too_long)
        if status == "cancelled" and row["status"] != "standing":
            raise ValueError(f"extension decision {row['reference']} is already cancelled — refused, nothing changed")
        if status == "standing" and row["status"] != "cancelled":
            raise ValueError(f"extension decision {row['reference']} already stands — refused, nothing changed")
        verb = "cancelled" if status == "cancelled" else "restored"
        history = f"{row['history']}; {verb}: {reason}"
        update_entry(self.conn, "completion_extensions", ("status", "history"), (status, history), extension_id)

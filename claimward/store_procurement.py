"""Long-lead procurement tracker: required-on-site vs order + lead.

Equipment and materials with a long manufacturing or shipping lead
have to be ordered weeks before they are needed on site.  For every
item the engineer writes the required-on-site date and the lead time
in weeks from the supplier's quotation: the program invents no lead
time and preselects nothing, and a blank lead is refused by name.
The latest order date is the required date minus the lead; once an
order date is recorded the expected arrival is the order date plus
the lead, and the float is the required date minus that arrival, so
a negative float is a late arrival named as such.  An item not yet
ordered is overdue to order only judged at an as-of date the user
enters.  Delivery is recorded as it happens; a blank delivery means
not delivered yet, never a guessed date.
"""

from __future__ import annotations

import re
from datetime import date, timedelta
from functools import partial
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import reason_text, recorded_date_field, text_field
from .store_identity import identity_key, present
from .store_register import get_entry, insert_entry, list_entries

if TYPE_CHECKING:
    from .store import Store

_WEEKS = re.compile(r"^\d{1,18}$")
_MAX_LEAD_WEEKS = 520


_text = partial(text_field, recorded=True, length="name")


_date = recorded_date_field


ENTRY_FIELDS = (
    "reference",
    "item",
    "supplier",
    "required_on_site",
    "lead_weeks",
    "order_date",
    "delivered_on",
)


def _lead_weeks(fields: dict[str, Any]) -> int:
    raw = str(fields.get("lead_weeks") or "").strip()
    if not raw:
        raise ValueError(
            "lead_weeks is required — write the lead time in weeks from the "
            "supplier's quotation; refused, nothing stored"
        )
    if not _WEEKS.match(raw):
        raise ValueError(f"lead_weeks {raw!r} must be a whole number of weeks — refused, nothing stored")
    value = int(raw)
    if value > _MAX_LEAD_WEEKS:
        raise ValueError(f"lead_weeks {value} is more than {_MAX_LEAD_WEEKS} weeks — refused, nothing stored")
    return value


_reason = reason_text


def _validated(fields: dict[str, Any]) -> dict[str, Any]:
    required = _date(fields, "required_on_site", required=True)
    required = present(required, "required")
    lead_weeks = _lead_weeks(fields)
    lead_days = lead_weeks * 7
    if required.toordinal() - lead_days < 1:
        raise ValueError(
            f"required_on_site {required} minus {lead_weeks} weeks runs before "
            "0001-01-01, the first date that can be shown — refused, nothing stored"
        )
    order = _date(fields, "order_date", required=False)
    delivered = _date(fields, "delivered_on", required=False)
    if order is not None and order.toordinal() + lead_days > date.max.toordinal():
        raise ValueError(
            f"order_date {order} plus {lead_weeks} weeks runs past 9999-12-31, "
            "the last date that can be shown — refused, nothing stored"
        )
    if delivered is not None and order is None:
        raise ValueError(
            f"delivered_on {delivered} is recorded with no order_date — record the order first; refused, nothing stored"
        )
    if delivered is not None and order is not None and delivered < order:
        raise ValueError(f"delivered_on {delivered} is before order_date {order} — refused, nothing stored")
    return {
        "item": _text(fields, "item"),
        "supplier": _text(fields, "supplier"),
        "required_on_site": required.isoformat(),
        "lead_weeks": lead_weeks,
        "order_date": order.isoformat() if order else None,
        "delivered_on": delivered.isoformat() if delivered else None,
    }


def _decorate(row: dict[str, Any]) -> dict[str, Any]:
    required = date.fromisoformat(row["required_on_site"])
    lead = timedelta(weeks=row["lead_weeks"])
    row["latest_order_date"] = (required - lead).isoformat()
    if row["order_date"]:
        arrival = date.fromisoformat(row["order_date"]) + lead
        row["expected_arrival"] = arrival.isoformat()
        row["float_days"] = (required - arrival).days
    else:
        row["expected_arrival"] = None
        row["float_days"] = None
    row["delivered_late_days"] = (
        (date.fromisoformat(row["delivered_on"]) - required).days if row["delivered_on"] else None
    )
    return row


def _list_procurement(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [_decorate(r) for r in list_entries(self.conn, "procurement_items", contract_id, "required_on_site")]


def _get_procurement(self: Store, record_id: int) -> dict[str, Any] | None:
    row = get_entry(self.conn, "procurement_items", record_id)
    return _decorate(row) if row else None


def _standing_reference(self: Store, contract_id: int, reference: str, exclude_id: int = 0) -> bool:
    key = identity_key(reference)
    return any(
        identity_key(r["reference"]) == key and r["status"] == "standing" and r["id"] != exclude_id
        for r in _list_procurement(self, contract_id)
    )


@archived_guard("contract", "create_procurement")
def _create_procurement(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _text(fields, "reference")
        values = _validated(fields)
        if _standing_reference(self, contract_id, reference):
            raise ValueError(
                f"procurement item {reference} is already recorded standing — "
                "same reference twice refused, nothing stored; correct it instead"
            )
        return insert_entry(
            self.conn,
            "procurement_items",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                values["item"],
                values["supplier"],
                values["required_on_site"],
                values["lead_weeks"],
                values["order_date"],
                values["delivered_on"],
                f"recorded {reference} required on site {values['required_on_site']},"
                f" lead {values['lead_weeks']} weeks, order {values['order_date'] or 'not yet'}",
            ),
        )


@archived_guard("procurement", "correct_procurement")
def _correct_procurement(self: Store, record_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_procurement(self, record_id)
        if not row:
            raise ValueError("procurement item not found — nothing changed")
        reason = _reason(str(fields.get("reason") or ""))
        if row["status"] != "standing":
            raise ValueError(f"procurement item {row['reference']} is {row['status']}; it cannot be corrected")
        values = _validated(fields)
        history = (
            row["history"] + f"\ncorrected required {row['required_on_site']} -> {values['required_on_site']},"
            f" lead {row['lead_weeks']} -> {values['lead_weeks']} weeks,"
            f" order {row['order_date']} -> {values['order_date']},"
            f" delivered {row['delivered_on']} -> {values['delivered_on']}: {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE procurement_items SET item=?, supplier=?, required_on_site=?,"
            " lead_weeks=?, order_date=?, delivered_on=?, history=? WHERE id=?",
            (
                values["item"],
                values["supplier"],
                values["required_on_site"],
                values["lead_weeks"],
                values["order_date"],
                values["delivered_on"],
                history,
                record_id,
            ),
        )
        self.conn.commit()


@archived_guard("procurement", "set_procurement_status")
def _set_procurement_status(self: Store, record_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_procurement(self, record_id)
        if not row:
            raise ValueError("procurement item not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"procurement item {row['reference']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        if status == "standing" and _standing_reference(
            self, row["contract_id"], row["reference"], exclude_id=record_id
        ):
            raise ValueError(
                f"procurement item {row['reference']} is already recorded standing — "
                "restoring would count it twice; nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        self.conn.execute(
            "UPDATE procurement_items SET status=?, history=? WHERE id=?",
            (status, history, record_id),
        )
        self.conn.commit()


def _procurement_totals(self: Store, contract_id: int, as_of: str | None = None) -> dict[str, Any]:
    totals: dict[str, Any] = {
        "standing": 0,
        "cancelled": 0,
        "ordered": 0,
        "not_ordered": 0,
        "delivered": 0,
        "late_arrival": [],
        "overdue_to_order": [],
        "next_latest_order": None,
    }
    as_of_date = date.fromisoformat(as_of) if as_of else None
    for row in _list_procurement(self, contract_id):
        if row["status"] != "standing":
            totals["cancelled"] += 1
            continue
        totals["standing"] += 1
        if row["delivered_on"]:
            totals["delivered"] += 1
            totals["ordered"] += 1
            continue
        if row["order_date"]:
            totals["ordered"] += 1
            if row["float_days"] is not None and row["float_days"] < 0:
                totals["late_arrival"].append(row["reference"])
            continue
        totals["not_ordered"] += 1
        latest = row["latest_order_date"]
        if totals["next_latest_order"] is None or latest < totals["next_latest_order"][1]:
            totals["next_latest_order"] = (row["reference"], latest)
        if as_of_date is not None and date.fromisoformat(latest) < as_of_date:
            totals["overdue_to_order"].append((row["reference"], (as_of_date - date.fromisoformat(latest)).days))
    return totals

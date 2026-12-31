"""Site data register (SPD GCC 14.1).

The Contractor shall be deemed to have examined any Site
Data referred to in the PCC, supplemented by any information
available to the Contractor (GCC 14.1); the PCC lists the
Site Data.

Each entry records one item of site data: its source chosen
explicitly (listed in the PCC, information available to the
contractor, or another source that must be named), its
title, the date it was received or became available, and a
description.  Examination is a recorded fact (date and who
examined it), never before the received date and never
twice over a recorded one.  A PCC-listed entry still
unexamined is named as such, because the contractor is
deemed to have examined it; awaiting days are judged only
at a chosen as-of date.
"""

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any

from .store_archive_guard import archived_guard
from .store_fields import date_field, reason_text, required_field
from .store_identity import identity_key
from .store_register import (
    correct_title_description,
    get_entry,
    insert_entry,
    list_entries,
    set_entry_status,
    standing_entry,
    update_entry,
)

if TYPE_CHECKING:
    from .store import Store

SOURCES = {
    "pcc_listed": "Site Data referred to in the PCC",
    "contractor_available": "information available to the Contractor",
    "other": "other named source",
}


_required = required_field


_reason = reason_text


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "source",
    "source_name",
    "title",
    "received_date",
    "description",
)


def _list_site_data(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return list_entries(self.conn, "site_data", contract_id, "received_date")


def _get_site_data(self: Store, entry_id: int) -> dict[str, Any] | None:
    return get_entry(self.conn, "site_data", entry_id)


@archived_guard("contract", "create_site_data")
def _create_site_data(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        source = str(fields.get("source") or "").strip()
        if source not in SOURCES:
            raise ValueError(
                f"source must be chosen explicitly as one of {sorted(SOURCES)} "
                f"(got {source!r}) — refused, nothing stored"
            )
        source_name = str(fields.get("source_name") or "").strip()
        if source == "other":
            source_name = _required(fields, "source_name")
        elif source_name:
            raise ValueError(
                "source_name names an other source; this entry's source is "
                f"{source}, so leave source_name empty — refused, nothing stored"
            )
        title = _required(fields, "title")
        received = _date(fields, "received_date")
        description = _required(fields, "description")
        for row in _list_site_data(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "site_data",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                source,
                source_name or None,
                title,
                received,
                description,
                f"{source} site data {title}, received {received}: {description}",
            ),
        )


@archived_guard("site_data", "examine_site_data")
def _examine_site_data(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = standing_entry(_get_site_data(self, entry_id), "site data")
        if row["examined_date"]:
            raise ValueError(
                f"entry {row['reference']} is already examined on "
                f"{row['examined_date']} by {row['examined_by']}; withdraw "
                "it with a reason before recording another — nothing changed"
            )
        examined = _date(fields, "examined_date")
        examined_by = _required(fields, "examined_by")
        if examined < row["received_date"]:
            raise ValueError(
                f"examined_date {examined} is before the received date "
                f"{row['received_date']} of entry {row['reference']} — "
                "refused, nothing changed"
            )
        history = (row["history"] + f"\nexamined {examined} by {examined_by}").strip()
        update_entry(
            self.conn,
            "site_data",
            ("examined_date", "examined_by", "history"),
            (examined, examined_by, history),
            entry_id,
        )


@archived_guard("site_data", "withdraw_site_data_examination")
def _withdraw_site_data_examination(self: Store, entry_id: int, reason: str) -> None:
    with self.immediate():
        row = _get_site_data(self, entry_id)
        if not row:
            raise ValueError("site data entry not found — nothing changed")
        reason = _reason(reason)
        if not row["examined_date"]:
            raise ValueError(
                f"entry {row['reference']} has no examination recorded; there is nothing to withdraw — nothing changed"
            )
        history = (
            row["history"] + f"\nexamination withdrawn (was {row['examined_date']} by {row['examined_by']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE site_data SET examined_date=NULL, examined_by=NULL, history=? WHERE id=?",
            (history, entry_id),
        )
        self.conn.commit()


@archived_guard("site_data", "correct_site_data")
def _correct_site_data(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        correct_title_description(
            self.conn, "site_data", standing_entry(_get_site_data(self, entry_id), "site data"), fields, entry_id
        )


@archived_guard("site_data", "set_site_data_status")
def _set_site_data_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(self.conn, "site_data", _get_site_data(self, entry_id), status, reason, "site data")


def site_data_standing(row: dict[str, Any], as_of: date | None) -> str:
    """Named standing of one entry at the chosen as-of date."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    if row["examined_date"]:
        return f"examined {row['examined_date']} by {row['examined_by']} (GCC 14.1)"
    pcc_note = (
        "; PCC-listed and not yet examined — the Contractor is deemed to have examined it (GCC 14.1)"
        if row["source"] == "pcc_listed"
        else ""
    )
    if as_of is None:
        return f"awaiting examination since {row['received_date']}{pcc_note}; choose an as_of date to count the days"
    days = (as_of - date.fromisoformat(row["received_date"])).days
    return f"awaiting examination, {days} days at {as_of.isoformat()}{pcc_note}"


def _site_data_totals(self: Store, contract_id: int, as_of: str | None = None) -> dict[str, int]:
    totals = {
        "standing": 0,
        "pcc_listed": 0,
        "contractor_available": 0,
        "other": 0,
        "examined": 0,
        "awaiting_examination": 0,
        "pcc_unexamined": 0,
    }
    for row in _list_site_data(self, contract_id):
        if row["status"] != "standing":
            continue
        totals["standing"] += 1
        totals[row["source"]] += 1
        if row["examined_date"]:
            totals["examined"] += 1
        else:
            totals["awaiting_examination"] += 1
            if row["source"] == "pcc_listed":
                totals["pcc_unexamined"] += 1
    return totals

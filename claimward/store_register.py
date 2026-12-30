"""Shared register-entry mechanics for the store modules.

Each register entry is created once under its reference (case, space
and invisible variants are one entry), corrected with a written
reason, and cancelled or restored with a written reason; history is
preserved.  The mechanics are the same in every register, so they
live here once; each register keeps its own fields, wording and
history text.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from .store_fields import compliance_entry, reason_text, required_field
from .store_identity import identity_key


def _schema_columns(conn: sqlite3.Connection, table: str) -> frozenset[str]:
    """The closed column list of a real table; any other name refused."""
    known = {str(r[0]) for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if table not in known:
        raise ValueError(f"register table {table} is not a table in the schema — refused, nothing changed")
    return frozenset(str(r[1]) for r in conn.execute(f"PRAGMA table_info({table})"))


def _checked_columns(conn: sqlite3.Connection, table: str, columns: Sequence[str]) -> tuple[str, ...]:
    allowed = _schema_columns(conn, table)
    unknown = [c for c in columns if c not in allowed]
    if unknown:
        raise ValueError(f"register column {unknown[0]} is not a column of {table} — refused, nothing changed")
    return tuple(columns)


def _checked_order(conn: sqlite3.Connection, table: str, order_by: str) -> str:
    parts = [part.strip() for part in order_by.split(",")]
    _checked_columns(conn, table, parts)
    return ", ".join(parts)


def standing_entry(row: dict[str, Any] | None, label: str) -> dict[str, Any]:
    """The entry if it exists and is standing; refused by name otherwise."""
    if not row:
        raise ValueError(f"{label} entry not found — nothing changed")
    if row["status"] != "standing":
        raise ValueError(f"entry {row['reference']} is {row['status']} — nothing changed")
    return row


def list_entries(conn: sqlite3.Connection, table: str, contract_id: int, order_by: str) -> list[dict[str, Any]]:
    """Every entry of one register for a contract, in its own order."""
    order_by = _checked_order(conn, table, order_by)
    return [
        dict(r)
        for r in conn.execute(
            f"SELECT * FROM {table} WHERE contract_id=? ORDER BY {order_by}, id",
            (contract_id,),
        )
    ]


def get_entry(conn: sqlite3.Connection, table: str, entry_id: int) -> dict[str, Any] | None:
    """One register entry by id, or None when there is no such entry."""
    _schema_columns(conn, table)
    row = conn.execute(f"SELECT * FROM {table} WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def refuse_duplicate_reference(rows: Iterable[Mapping[str, Any]], reference: str) -> None:
    """The same reference twice is refused; variants are one entry."""
    for row in rows:
        if identity_key(str(row["reference"])) == identity_key(reference):
            raise ValueError(
                f"entry {reference} is the same entry as recorded "
                f"{row['reference']} (case/space/invisible variants "
                "are one entry) — same reference twice refused, "
                "nothing stored"
            )


def insert_metric_entry(
    conn: sqlite3.Connection,
    table: str,
    contract_id: int,
    reference: str,
    reporting_period: str,
    columns: Sequence[str],
    metric: Mapping[str, Any],
    history: str,
) -> int | None:
    """Insert one register entry and return its id."""
    columns = _checked_columns(conn, table, columns)
    cur = conn.execute(
        f"INSERT INTO {table} (contract_id, reference, "
        "reporting_period, " + ", ".join(columns) + ", history) "
        "VALUES (?, ?, ?, " + ", ".join("?" for _ in columns) + ", ?)",
        (
            contract_id,
            reference,
            reporting_period,
            *(metric[c] for c in columns),
            history,
        ),
    )
    conn.commit()
    return cur.lastrowid


def update_metric_entry(
    conn: sqlite3.Connection,
    table: str,
    columns: Sequence[str],
    metric: Mapping[str, Any],
    history: str,
    entry_id: int,
) -> None:
    """Rewrite one register entry's fields and history."""
    columns = _checked_columns(conn, table, columns)
    conn.execute(
        f"UPDATE {table} SET " + ", ".join(f"{c}=?" for c in columns) + ", history=? WHERE id=?",
        (*(metric[c] for c in columns), history, entry_id),
    )
    conn.commit()


def set_entry_status(
    conn: sqlite3.Connection,
    table: str,
    row: dict[str, Any] | None,
    status: str,
    reason: str,
    label: str,
    subject: str = "entry",
) -> None:
    """Cancel or restore one entry with a written reason; history kept."""
    _checked_columns(conn, table, ("status", "history"))
    if not row:
        raise ValueError(f"{label} entry not found — nothing changed")
    reason = reason_text(reason)
    allowed = {"cancelled": "standing", "standing": "cancelled"}
    if row["status"] != allowed.get(status):
        raise ValueError(
            f"{subject} {row['reference']} is {row['status']}; it cannot move to {status} from there — nothing changed"
        )
    history = (row["history"] + f"\n{status}: {reason}").strip()
    conn.execute(
        f"UPDATE {table} SET status=?, history=? WHERE id=?",
        (status, history, row["id"]),
    )
    conn.commit()


def insert_entry(
    conn: sqlite3.Connection,
    table: str,
    columns: Sequence[str],
    values: Sequence[Any],
) -> int | None:
    """Insert one register entry from its column values; return its id."""
    columns = _checked_columns(conn, table, columns)
    cur = conn.execute(
        f"INSERT INTO {table} (" + ", ".join(columns) + ") VALUES (" + ", ".join("?" for _ in columns) + ")",
        tuple(values),
    )
    conn.commit()
    return cur.lastrowid


def correct_title_description(
    conn: sqlite3.Connection,
    table: str,
    row: Mapping[str, Any],
    fields: Mapping[str, Any],
    entry_id: int,
) -> None:
    """Correct an entry's title and description with a written reason."""
    _checked_columns(conn, table, ("title", "description", "history"))
    title = required_field(dict(fields), "title")
    description = required_field(dict(fields), "description")
    reason = reason_text(str(fields.get("reason") or ""))
    history = (
        row["history"] + f"\ncorrected title/description (was {row['title']}: {row['description']}): {reason}"
    ).strip()
    conn.execute(
        f"UPDATE {table} SET title=?, description=?, history=? WHERE id=?",
        (title, description, history, entry_id),
    )
    conn.commit()


def update_entry(
    conn: sqlite3.Connection,
    table: str,
    columns: Sequence[str],
    values: Sequence[Any],
    entry_id: int,
) -> None:
    """Rewrite one register entry's columns by id."""
    columns = _checked_columns(conn, table, columns)
    conn.execute(
        f"UPDATE {table} SET " + ", ".join(f"{c}=?" for c in columns) + " WHERE id=?",
        (*values, entry_id),
    )
    conn.commit()


def create_incident_entry(
    conn: sqlite3.Connection,
    table: str,
    entry_fields: Sequence[str],
    contract_id: int,
    reference: str,
    reporting_period: str,
    incident: Sequence[Any],
    history: str,
) -> int | None:
    """Insert one vehicle-incident register entry; return its id."""
    return insert_entry(
        conn,
        table,
        ("contract_id", *entry_fields, "history"),
        (contract_id, reference, reporting_period, *incident, history),
    )


def correct_incident_entry(
    conn: sqlite3.Connection,
    table: str,
    entry_fields: Sequence[str],
    row: Mapping[str, Any],
    incident: Sequence[Any],
    fields: Mapping[str, Any],
    entry_id: int,
) -> None:
    """Correct one vehicle-incident entry with a written reason."""
    reason = reason_text(str(fields.get("reason") or ""))
    history = (row["history"] + f"\ncorrected incident (was follow-up {row['follow_up_state']}): {reason}").strip()
    update_entry(conn, table, (*entry_fields[2:], "history"), (*incident, history), entry_id)


def correct_compliance_entry(
    conn: sqlite3.Connection,
    table: str,
    row: Mapping[str, Any],
    fields: Mapping[str, Any],
    entry_id: int,
    clause: str,
) -> None:
    """Correct one compliance entry with a written reason."""
    requirement, status, statement, issues, actions = compliance_entry(dict(fields), clause)
    reason = reason_text(str(fields.get("reason") or ""))
    history = (
        row["history"] + f"\ncorrected compliance (was compliance_status {row['compliance_status']}): {reason}"
    ).strip()
    update_entry(
        conn,
        table,
        ("requirement", "compliance_status", "compliance_statement", "issues", "actions", "history"),
        (requirement, status, statement, issues, actions, history),
        entry_id,
    )


def create_vehicle_incident(
    conn: sqlite3.Connection,
    table: str,
    entry_fields: Sequence[str],
    contract_id: int,
    reference: str,
    reporting_period: str,
    incident: Sequence[Any],
    existing_rows: Iterable[Mapping[str, Any]],
) -> int | None:
    """Create one vehicle-incident entry; same reference twice refused."""
    refuse_duplicate_reference(existing_rows, reference)
    history = f"period {reporting_period}; date {incident[0]}; follow-up {incident[5]}"
    return create_incident_entry(conn, table, entry_fields, contract_id, reference, reporting_period, incident, history)

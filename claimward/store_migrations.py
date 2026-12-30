"""Stepwise migrations for existing database files.

``PRAGMA user_version`` records how far a database file has been
migrated; each step is idempotent (a column is added only when
missing), so a file created before versioning, or part-way through
a step, upgrades cleanly and re-opening an up-to-date file changes
nothing.
"""

from __future__ import annotations

import json
import sqlite3
from decimal import Decimal

from .store_identity import present
from .store_migrations_001_045 import MIGRATIONS_001_045
from .store_migrations_046_090 import MIGRATIONS_046_090
from .store_migrations_091_135 import MIGRATIONS_091_135
from .store_migrations_136_180 import MIGRATIONS_136_180

MIGRATIONS = (
    *MIGRATIONS_001_045,
    *MIGRATIONS_046_090,
    *MIGRATIONS_091_135,
    *MIGRATIONS_136_180,
)

SCHEMA_VERSION = MIGRATIONS[-1][0]


def apply_migrations(conn: sqlite3.Connection) -> int:
    """Bring ``conn`` to SCHEMA_VERSION, one numbered step at a time.

    A database from a newer release is refused by name instead of being
    opened and silently misread.  Each step runs in its own transaction
    and only then records its version, so an interrupted upgrade resumes
    at the last completed step.
    """
    row = conn.execute("PRAGMA user_version").fetchone()
    row = present(row, "migration row")
    current: int = row[0]
    if current > SCHEMA_VERSION:
        raise ValueError(
            f"database schema version {current} is newer than this "
            f"program supports ({SCHEMA_VERSION}); nothing was changed"
        )
    for version, _description, columns in MIGRATIONS:
        if current >= version:
            continue
        try:
            conn.execute("BEGIN IMMEDIATE")
            for table, column, ddl in columns:
                existing = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
                if existing and column not in existing:
                    conn.execute(ddl)
            if version == 183:
                # Old drafts carried the subcontract's fixed penalty in
                # every month. Keep that amount only as a warning: the
                # claim itself starts at zero until the owner writes
                # the penalty on this claim or leaves zero. Certified
                # claims keep their frozen snapshot untouched.  A file
                # from before versioning may lack the base columns this
                # backfill reads (status above all): without them a
                # draft cannot be told from a certified claim, so
                # nothing is guessed and the backfill is skipped.
                sub_claim_cols = {row[1] for row in conn.execute("PRAGMA table_info(sub_claims)")}
                subcontract_cols = {row[1] for row in conn.execute("PRAGMA table_info(subcontracts)")}
                if {"status", "subcontract_id", "legacy_delay_damages_amount"} <= sub_claim_cols and {
                    "id",
                    "delay_damages_amount",
                } <= subcontract_cols:
                    conn.execute(
                        "UPDATE sub_claims SET legacy_delay_damages_amount ="
                        " (SELECT delay_damages_amount FROM subcontracts"
                        "  WHERE subcontracts.id = sub_claims.subcontract_id)"
                        " WHERE status IN ('draft', 'submitted')"
                        " AND CAST((SELECT delay_damages_amount FROM subcontracts"
                        "  WHERE subcontracts.id = sub_claims.subcontract_id) AS REAL) != 0"
                    )
            conn.execute(f"PRAGMA user_version = {version}")
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        current = version
    _repair_imported_and_forward_values(conn)
    return current


def _snapshot_decimal(value: object) -> Decimal:
    if isinstance(value, dict):
        return Decimal(str(value["__decimal__"]))
    return Decimal(str(value))


def _certified_before_from_snapshot(
    conn: sqlite3.Connection,
    line_id: int,
    contract_id: int,
    code: str,
    prev_rate: str,
) -> Decimal | None:
    """Quantity certified before a legacy forward rate change.

    Read from the latest certified snapshot (never the claimed
    figures, so a consultant quantity deduction counts certified,
    not claimed).  A rate part was certified while its rate was in
    effect, so with rate parts everything certified before this
    change is the parts priced at rates in effect before it — the
    previous rates of this and earlier forward changes on the item,
    including parts from before an earlier change, and excluding
    parts certified after a later change.  Without parts, a snapshot
    line still at one of those earlier rates predates the change, so
    its cumulative quantity is the answer.  Returns None when the
    record cannot tell (no guessing): a certified claim with no
    certified snapshot, the item missing from it, a partless line
    already at the new rate, a part at a rate no change explains, or
    a repeated rate that makes a part's side of the change unclear.
    No certified claim at all means nothing was certified before the
    change: zero.
    """
    snapshot_row = conn.execute(
        "SELECT certified_snapshot_json FROM claims WHERE contract_id = ? AND status = 'certified'"
        " ORDER BY number DESC LIMIT 1",
        (contract_id,),
    ).fetchone()
    if snapshot_row is None:
        return Decimal("0")
    if not snapshot_row[0]:
        return None
    timeline = conn.execute(
        "SELECT l.id, l.prev_rate, l.rate FROM variation_lines l"
        " JOIN variations v ON v.id = l.variation_id"
        " WHERE v.contract_id = ? AND l.code = ? AND l.rate_change_scope = 'from_now'"
        " AND v.applied = 1 AND v.withdrawn = 0 AND l.prev_boq_qty IS NOT NULL"
        " ORDER BY v.id, l.id",
        (contract_id, code),
    ).fetchall()
    earlier_rates: set[Decimal] = set()
    later_rates: set[Decimal] = set()
    seen_self = False
    for other_id, other_prev, other_new in timeline:
        if other_id == line_id:
            seen_self = True
            earlier_rates.add(Decimal(other_prev))
            if other_new is not None:
                later_rates.add(Decimal(other_new))
        elif not seen_self:
            earlier_rates.add(Decimal(other_prev))
            if other_new is not None:
                earlier_rates.add(Decimal(other_new))
        elif other_new is not None:
            later_rates.add(Decimal(other_new))
    if not earlier_rates:
        earlier_rates = {Decimal(prev_rate)}
    for snap_line in json.loads(snapshot_row[0]).get("lines", []):
        if snap_line.get("code") != code:
            continue
        parts = snap_line.get("rate_parts") or []
        if parts:
            certified = Decimal("0")
            for part in parts:
                part_rate = _snapshot_decimal(part["rate"])
                if part_rate in earlier_rates and part_rate not in later_rates:
                    certified += _snapshot_decimal(part["qty"])
                elif part_rate in later_rates and part_rate not in earlier_rates:
                    continue
                else:
                    return None
            return certified
        if _snapshot_decimal(snap_line.get("rate", prev_rate)) in earlier_rates - later_rates:
            return _snapshot_decimal(snap_line.get("cum_qty", "0"))
        return None
    return None


def _repair_imported_and_forward_values(conn: sqlite3.Connection) -> None:
    """Backfill figures older files never stored (idempotent).

    An item's imported quantity/rate is the position before the first
    variation line that touched it, or its current figures when no VO
    ever did; variation orders must never move the imported total.
    A forward («from now») rate change applied before the certified
    quantity was recorded gets it from the latest certified snapshot
    (``certified_snapshot_json``, never the claimed figures): all of
    the quantity certified before the change, which is the rate
    parts priced at rates in effect before it — after a second rate
    change that includes parts certified at rates before the
    previous one, not only the direct old rate, and excludes parts
    certified after a later change.  The VO's stored value is then
    recomputed so certified quantities stay at the old rate in the
    revised contract value too.  When the certified record cannot
    split certified-before from certified-after (no rate parts and
    the snapshot line already at the new rate, or no certified
    snapshot at all), nothing is guessed: the line stays unrecorded,
    the stored VO value stays, and the contract page warns naming
    the VO.
    """
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not {"items", "variations", "variation_lines", "claims"} <= tables:
        return
    # A file from before versioning may hold these tables without the
    # base columns the repair reads; without them the record cannot
    # tell what to backfill, so nothing is guessed.
    required_cols = {
        "items": {"id", "contract_id", "code", "boq_qty", "rate", "orig_boq_qty", "orig_rate"},
        "variations": {"id", "contract_id", "applied", "withdrawn", "value"},
        "variation_lines": {
            "id",
            "variation_id",
            "code",
            "qty_delta",
            "rate",
            "prev_boq_qty",
            "prev_rate",
            "rate_change_scope",
            "certified_qty_before",
        },
        "claims": {"contract_id", "status", "number", "certified_snapshot_json"},
    }
    for table, cols in required_cols.items():
        existing = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
        if not cols <= existing:
            return
    with conn:
        for item_id, contract_id, code, qty, rate in conn.execute(
            "SELECT id, contract_id, code, boq_qty, rate FROM items WHERE orig_boq_qty IS NULL"
        ).fetchall():
            first = conn.execute(
                "SELECT l.prev_boq_qty, l.prev_rate FROM variation_lines l"
                " JOIN variations v ON v.id = l.variation_id"
                " WHERE v.contract_id = ? AND l.code = ? AND l.prev_boq_qty IS NOT NULL"
                " ORDER BY v.id, l.id LIMIT 1",
                (contract_id, code),
            ).fetchone()
            orig_qty, orig_rate = first if first else (qty, rate)
            conn.execute(
                "UPDATE items SET orig_boq_qty = ?, orig_rate = ? WHERE id = ?",
                (orig_qty, orig_rate, item_id),
            )
        legacy = conn.execute(
            "SELECT l.id, l.variation_id, v.contract_id, l.code, l.prev_rate, l.rate"
            " FROM variation_lines l"
            " JOIN variations v ON v.id = l.variation_id"
            " WHERE l.rate_change_scope = 'from_now' AND l.certified_qty_before IS NULL"
            " AND v.applied = 1 AND v.withdrawn = 0 AND l.prev_boq_qty IS NOT NULL"
        ).fetchall()
        resolved_vo_ids: set[int] = set()
        unresolved_vo_ids: set[int] = set()
        for line_id, vo_id, contract_id, code, prev_rate, _new_rate in legacy:
            certified = _certified_before_from_snapshot(conn, line_id, contract_id, code, prev_rate)
            if certified is None:
                unresolved_vo_ids.add(vo_id)
                continue
            resolved_vo_ids.add(vo_id)
            conn.execute(
                "UPDATE variation_lines SET certified_qty_before = ? WHERE id = ?",
                (str(certified), line_id),
            )
        if resolved_vo_ids - unresolved_vo_ids:
            vo_ids = resolved_vo_ids - unresolved_vo_ids
            for vo_id in vo_ids:
                vo = conn.execute("SELECT applied, withdrawn FROM variations WHERE id = ?", (vo_id,)).fetchone()
                if not vo or not vo[0] or vo[1]:
                    continue
                value = Decimal("0")
                for qty_delta, rate, prev_qty, prev_rate, scope, certified_before in conn.execute(
                    "SELECT qty_delta, rate, prev_boq_qty, prev_rate, rate_change_scope,"
                    " certified_qty_before FROM variation_lines WHERE variation_id = ?",
                    (vo_id,),
                ):
                    delta = Decimal(qty_delta)
                    if prev_qty is None:
                        value += delta * Decimal(rate)
                        continue
                    before_qty, before_rate = Decimal(prev_qty), Decimal(prev_rate)
                    eff_rate = Decimal(rate) if rate is not None else before_rate
                    if scope == "from_now" and eff_rate != before_rate:
                        certified = Decimal(certified_before or "0")
                        value += (
                            certified * before_rate
                            + (before_qty + delta - certified) * eff_rate
                            - before_qty * before_rate
                        )
                    else:
                        value += (before_qty + delta) * eff_rate - before_qty * before_rate
                conn.execute("UPDATE variations SET value = ? WHERE id = ?", (str(value), vo_id))

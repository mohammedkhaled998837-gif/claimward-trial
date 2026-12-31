"""Bond register: one alert view over the guarantee registers.

The bonds themselves already live in their own registers — advance
guarantee (GCC 53.1), performance/ES security (GCC 54.1) and the
retention-substitution guarantee (GCC 50.2). This module completes
them in place: it reads all three, and stores the claim deadline the
user copies from each bond's wording on the existing row. No alert
horizon or deadline is invented here; the user enters the as-of date
and the horizon, and amounts stay Decimal per currency.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .money import ZERO
from .store_archive_guard import archived_guard
from .store_identity import reason_too_long

if TYPE_CHECKING:
    from .store import Store

# kind -> (table, standing statuses)
_TABLES = {
    "performance": ("securities", ("standing",)),
    "advance": ("advance_guarantees", ("recorded",)),
    "retention": ("retention_substitutions", ("standing",)),
}


def _bond_row(kind: str, row: dict[str, Any], contract_currency: str) -> dict[str, Any]:
    if kind == "performance":
        return {
            "kind": kind,
            "id": row["id"],
            "reference": row["reference"],
            "issuer": row["issuer"],
            "amount": Decimal(str(row["amount"])),
            "currency": row["currency"],
            "expiry_date": row["expiry_date"],
            "claim_deadline": row.get("claim_deadline") or "",
            "status": row["status"],
        }
    if kind == "advance":
        return {
            "kind": kind,
            "id": row["id"],
            "reference": row["reference"],
            "issuer": row["bank"],
            "amount": Decimal(str(row["amount"])),
            "currency": contract_currency,
            "expiry_date": row["expiry_date"],
            "claim_deadline": row.get("claim_deadline") or "",
            "status": row["status"],
        }
    return {
        "kind": kind,
        "id": row["id"],
        "reference": row["guarantee_reference"] or row["reference"],
        "issuer": row["bank"],
        "amount": Decimal(str(row["guarantee_amount"] or "0")),
        "currency": row["currency"],
        "expiry_date": row.get("guarantee_expiry") or "",
        "claim_deadline": row.get("claim_deadline") or "",
        "status": row["status"],
    }


def _list_bonds(self: Store, contract_id: int) -> list[dict[str, Any]]:
    contract = self.get_contract(contract_id)
    currency = str(contract["currency"]) if contract else ""
    bonds: list[dict[str, Any]] = []
    for row in self.list_securities(contract_id):
        bonds.append(_bond_row("performance", row, currency))
    for row in self.list_advance_guarantees(contract_id):
        bonds.append(_bond_row("advance", row, currency))
    for row in self.list_retention_substitutions(contract_id):
        if row["substitution_state"] == "substituted":
            bonds.append(_bond_row("retention", row, currency))
    return bonds


def bond_alerts(
    bonds: list[dict[str, Any]], as_of: date, within_days: int
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Decimal]]]:
    """Days left and alert state per bond; totals per currency.

    Standing bonds only count in totals. Expired means expiry before
    as_of; due means expiry or claim deadline within the horizon the
    user entered. A bond with no expiry or no claim deadline recorded
    is named as such, never silently treated as safe.
    """
    totals: dict[str, dict[str, Decimal]] = {}
    out: list[dict[str, Any]] = []
    for bond in bonds:
        entry = dict(bond)
        expiry = date.fromisoformat(bond["expiry_date"]) if bond["expiry_date"] else None
        claim = date.fromisoformat(bond["claim_deadline"]) if bond["claim_deadline"] else None
        entry["days_to_expiry"] = (expiry - as_of).days if expiry else None
        entry["days_to_claim"] = (claim - as_of).days if claim else None
        standing = bond["status"] in _TABLES[bond["kind"]][1]
        notes: list[str] = []
        if not standing:
            notes.append("cancelled — not counted")
        if expiry is None:
            notes.append("no expiry date recorded")
        elif expiry < as_of:
            notes.append("expired")
        elif (expiry - as_of).days <= within_days:
            notes.append("expiry due within horizon")
        if claim is None:
            notes.append("no claim deadline recorded")
        elif claim < as_of:
            notes.append("claim deadline passed")
        elif (claim - as_of).days <= within_days:
            notes.append("claim deadline due within horizon")
        entry["alert"] = "; ".join(notes)
        entry["standing"] = standing
        if standing:
            bucket = totals.setdefault(bond["currency"], {"standing": ZERO, "expired": ZERO, "due": ZERO})
            bucket["standing"] += bond["amount"]
            if expiry is not None and expiry < as_of:
                bucket["expired"] += bond["amount"]
            elif (expiry is not None and (expiry - as_of).days <= within_days) or (
                claim is not None and as_of <= claim and (claim - as_of).days <= within_days
            ):
                bucket["due"] += bond["amount"]
        out.append(entry)
    return out, totals


@archived_guard("contract", "set_bond_deadline")
def _set_bond_deadline(self: Store, contract_id: int, fields: dict[str, Any]) -> None:
    kind = str(fields.get("kind") or "").strip()
    if kind not in _TABLES:
        raise ValueError(f"kind {kind!r} is not a bond register — refused, nothing stored")
    table = _TABLES[kind][0]
    raw_id = str(fields.get("bond_id") or "").strip()
    if not raw_id.isdigit() or len(raw_id.lstrip("0")) > 19 or int(raw_id) > 2**63 - 1:
        raise ValueError("bond_id is required and must name a bond — refused, nothing stored")
    reason = str(fields.get("reason") or "").strip()
    if not reason:
        raise ValueError("reason is required — write why; refused, nothing stored")
    too_long = reason_too_long("reason", reason)
    if too_long:
        raise ValueError(too_long)
    claim_deadline = parse_date(str(fields.get("claim_deadline") or "").strip(), "claim_deadline")
    expiry_raw = str(fields.get("expiry_date") or "").strip()
    row = self.conn.execute(
        f"SELECT * FROM {table} WHERE id=? AND contract_id=?", (int(raw_id), contract_id)
    ).fetchone()
    if row is None:
        raise ValueError(f"{kind} bond {raw_id} is not in this contract — refused, nothing stored")
    history = f"{row['history']}; claim deadline set to {claim_deadline}: {reason}"
    if kind == "retention" and expiry_raw:
        expiry = parse_date(expiry_raw, "expiry_date")
        history += f"; guarantee expiry set to {expiry}"
        self.conn.execute(
            f"UPDATE {table} SET claim_deadline=?, guarantee_expiry=?, history=? WHERE id=?",
            (claim_deadline, expiry, history, int(raw_id)),
        )
    else:
        self.conn.execute(
            f"UPDATE {table} SET claim_deadline=?, history=? WHERE id=?",
            (claim_deadline, history, int(raw_id)),
        )
    self.conn.commit()

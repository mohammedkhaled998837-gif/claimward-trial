"""Measurement book: dimensional lines behind claim quantities.

Each line is length x width x depth x count for one BOQ item,
with the sketch reference it was measured from. All four factors
are written by the engineer — write 1 where a dimension does not
apply; nothing is assumed. A line is an addition or a deduction,
chosen explicitly. The per-item book total (standing lines) is
checked against the BOQ quantity and the latest claim cumulative
quantity, so a claim quantity with no dimensional backup, or a
book ahead of the claim, is named by the difference. Decimal
throughout; quantities are stored as TEXT.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .money import ZERO, parse_decimal
from .store_fields import required_field
from .store_identity import identity_key, reason_too_long
from .store_register import update_entry

if TYPE_CHECKING:
    from .store import Store

_KINDS = ("add", "deduct")
_FACTORS = ("length", "width", "depth", "count")


_required = required_field


def _entry(self: Store, contract_id: int, fields: dict[str, Any]) -> tuple[Any, ...]:
    item_code = _required(fields, "item_code")
    items = {identity_key(i["code"]): i for i in self.list_items(contract_id)}
    item = items.get(identity_key(item_code))
    if item is None:
        raise ValueError(
            f"رفض — دفتر الحصر: item_code {item_code} مش بند مقايسة في العقد ده ومفيش حاجة اتحفظت. item_code {item_code} is not a BOQ item on this contract — refused, nothing stored"
        )
    kind = _required(fields, "kind")
    if kind not in _KINDS:
        raise ValueError(
            f"رفض — دفتر الحصر: kind {kind} مش add أو deduct ومفيش حاجة اتحفظت. kind {kind} is not add or deduct — refused, nothing stored"
        )
    location = _required(fields, "location")
    sketch_ref = _required(fields, "sketch_ref")
    measured_on_raw = _required(fields, "measured_on")
    try:
        measured_on = date.fromisoformat(measured_on_raw).isoformat()
    except ValueError:
        raise ValueError(
            f"رفض — دفتر الحصر: measured_on {measured_on_raw} مش تاريخ YYYY-MM-DD ومفيش حاجة اتحفظت. measured_on {measured_on_raw} is not a YYYY-MM-DD date — refused, nothing stored"
        ) from None
    measured_by = _required(fields, "measured_by")
    factors = []
    for name in _FACTORS:
        raw = str(fields.get(name) or "").strip()
        if not raw:
            raise ValueError(
                f"رفض — دفتر الحصر: {name} مطلوب — اكتب 1 لو البعد مش منطبق ومفيش حاجة اتحفظت. {name} is required — write 1 where the dimension does not apply; refused, nothing stored"
            )
        value = parse_decimal(raw, name)
        if value <= ZERO:
            raise ValueError(
                f"رفض — دفتر الحصر: {name} {value} لازم يكون موجب ومفيش حاجة اتحفظت. {name} {value} must be positive — refused, nothing stored"
            )
        factors.append(value)
    quantity = factors[0] * factors[1] * factors[2] * factors[3]
    if kind == "deduct":
        quantity = -quantity
    return (
        item["code"],
        kind,
        location,
        sketch_ref,
        measured_on,
        measured_by,
        *(str(f) for f in factors),
        str(quantity),
    )


def _list_measure_book(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM measure_book WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_measure_book(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM measure_book WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _create_measure_book(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        entry = _entry(self, contract_id, fields)
        for row in _list_measure_book(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"رفض — دفتر الحصر: سطر دفتر الحصر {reference} هو نفس سجل {row['reference']} — نفس المرجع مرتين مرفوض ومفيش حاجة اتحفظت. measurement book line {reference} is the same record as {row['reference']} — "
                    "same reference twice refused, nothing stored"
                )
        cur = self.conn.execute(
            "INSERT INTO measure_book (contract_id, reference, item_code, kind, location, "
            "sketch_ref, measured_on, measured_by, length, width, depth, count, quantity, history) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (contract_id, reference, *entry, "recorded"),
        )
        self.conn.commit()
        return cur.lastrowid


def _correct_measure_book(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_measure_book(self, entry_id)
        if not row:
            raise ValueError(
                "رفض — دفتر الحصر: سطر دفتر الحصر مش موجود ومفيش حاجة اتغيرت. measurement book line not found — nothing changed"
            )
        if row["status"] != "standing":
            raise ValueError(
                f"رفض — دفتر الحصر: سطر دفتر الحصر {row['reference']} حالته {row['status']} ومفيش حاجة اتغيرت. measurement book line {row['reference']} is {row['status']} — nothing changed"
            )
        entry = _entry(self, row["contract_id"], fields)
        reason = str(fields.get("reason") or "").strip()
        if not reason:
            raise ValueError("reason is required — السبب مطلوب، nothing changed")
        too_long = reason_too_long("reason", reason)
        if too_long:
            raise ValueError(too_long)
        history = (row["history"] + f"\ncorrected (was quantity {row['quantity']}): {reason}").strip()
        self.conn.execute(
            "UPDATE measure_book SET item_code=?, kind=?, location=?, sketch_ref=?, "
            "measured_on=?, measured_by=?, length=?, width=?, depth=?, count=?, "
            "quantity=?, history=? WHERE id=?",
            (*entry, history, entry_id),
        )
        self.conn.commit()


def _set_measure_book_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_measure_book(self, entry_id)
        if not row:
            raise ValueError(
                "رفض — دفتر الحصر: سطر دفتر الحصر مش موجود ومفيش حاجة اتغيرت. measurement book line not found — nothing changed"
            )
        reason = str(reason or "").strip()
        if not reason:
            raise ValueError("reason is required — السبب مطلوب، nothing changed")
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"رفض — دفتر الحصر: سطر دفتر الحصر {row['reference']} حالته {row['status']} ومش هيتنقل لـ{status} ومفيش حاجة اتغيرت. measurement book line {row['reference']} is {row['status']}; "
                f"it cannot move to {status} — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "measure_book", ("status", "history"), (status, history), entry_id)


def _measure_book_check(self: Store, contract_id: int) -> list[dict[str, Any]]:
    """Per BOQ item: book total vs BOQ qty vs latest claim cumulative."""
    book: dict[str, Decimal] = {}
    lines: dict[str, int] = {}
    for row in _list_measure_book(self, contract_id):
        if row["status"] != "standing":
            continue
        key = identity_key(row["item_code"])
        book[key] = book.get(key, ZERO) + Decimal(row["quantity"])
        lines[key] = lines.get(key, 0) + 1
    latest: dict[int, tuple[int, int, Decimal]] = {}
    for r in self.conn.execute(
        "SELECT cl.item_id, c.number, c.version, cl.cum_qty FROM claim_lines cl "
        "JOIN claims c ON c.id = cl.claim_id WHERE c.contract_id=?",
        (contract_id,),
    ):
        candidate = (r["number"], r["version"], Decimal(r["cum_qty"]))
        if r["item_id"] not in latest or candidate[:2] > latest[r["item_id"]][:2]:
            latest[r["item_id"]] = candidate
    check = []
    for item in self.list_items(contract_id):
        key = identity_key(item["code"])
        book_qty = book.get(key, ZERO)
        claim = latest.get(item["id"])
        claim_qty = claim[2] if claim else None
        check.append(
            {
                "code": item["code"],
                "description": item["description"],
                "unit": item["unit"],
                "boq_qty": Decimal(item["boq_qty"]),
                "book_qty": book_qty,
                "book_lines": lines.get(key, 0),
                "claim_qty": claim_qty,
                "claim_number": claim[0] if claim else None,
                "difference": book_qty - (claim_qty if claim_qty is not None else ZERO),
                "over_boq": book_qty > Decimal(item["boq_qty"]),
            }
        )
    return check

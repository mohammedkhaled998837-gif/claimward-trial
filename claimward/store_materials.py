"""Materials on site and their consumption against the BOQ.

A material delivered to site but not yet installed may enter
the claim at the percentage the contract states — written by
the user on each record, never defaulted here. The claim
position is cumulative: on-site quantity (delivered minus
installed) x unit value x contract percentage. When material
is installed, its value leaves the materials position and the
measured BOQ work carries it, so it is never counted twice.
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .money import ZERO, Rounding, parse_decimal
from .store_fields import required_field
from .store_identity import identity_key, reason_too_long
from .store_register import update_entry

if TYPE_CHECKING:
    from .store import Store


_required = required_field


def _number(fields: dict[str, Any], name: str) -> Decimal:
    raw = str(fields.get(name) or "").strip()
    if not raw:
        raise ValueError(
            f"رفض — مواد الموقع: {name} مطلوب — اكتبه زي ما العقد بيقوله ومفيش حاجة اتحفظت. {name} is required — write it as the contract states; refused, nothing stored"
        )
    return parse_decimal(raw, name)


def _entry(self: Store, contract_id: int, fields: dict[str, Any]) -> tuple[Any, ...]:
    name = _required(fields, "name")
    boq_code = _required(fields, "boq_code")
    unit = _required(fields, "unit")
    recorded_on = parse_date(_required(fields, "recorded_on"), "recorded_on")
    codes = {str(item["code"]) for item in self.list_items(contract_id)}
    if boq_code not in codes:
        raise ValueError(
            f"رفض — مواد الموقع: بند المقايسة {boq_code} مش في مقايسة العقد ده ومفيش حاجة اتحفظت. BOQ item {boq_code} is not in this contract's bill of quantities — refused, nothing stored"
        )
    delivered = _number(fields, "delivered_qty")
    installed = _number(fields, "installed_qty")
    unit_value = _number(fields, "unit_value")
    pct = _number(fields, "contract_pct")
    if delivered < ZERO or installed < ZERO:
        raise ValueError(
            "رفض — مواد الموقع: delivered_qty وinstalled_qty ما يكونوش سالب ومفيش حاجة اتحفظت. delivered_qty and installed_qty cannot be negative — refused, nothing stored"
        )
    if installed > delivered:
        raise ValueError(
            f"رفض — مواد الموقع: installed_qty {installed} أكتر من delivered_qty {delivered} — المادة ما تتركبش قبل ما تتسلم ومفيش حاجة اتحفظت. installed_qty {installed} is more than delivered_qty {delivered} — "
            "material cannot be installed before it is delivered; refused, nothing stored"
        )
    if unit_value < ZERO:
        raise ValueError(
            "رفض — مواد الموقع: unit_value ما يكونش سالب ومفيش حاجة اتحفظت. unit_value cannot be negative — refused, nothing stored"
        )
    if pct <= ZERO or pct > Decimal("100"):
        raise ValueError(
            f"رفض — مواد الموقع: contract_pct {pct} لازم تكون النسبة اللي العقد بيقولها، فوق 0 ولحد 100 بالكتير ومفيش حاجة اتحفظت. contract_pct {pct} must be the percentage the contract states, above 0 and at most 100 — "
            "refused, nothing stored"
        )
    return (
        name,
        boq_code,
        unit,
        str(delivered),
        str(installed),
        str(unit_value),
        str(pct),
        recorded_on,
    )


def material_position(row: dict[str, Any], rounding: Rounding | None = None) -> dict[str, Decimal]:
    delivered = Decimal(row["delivered_qty"])
    installed = Decimal(row["installed_qty"])
    on_site = delivered - installed
    raw = on_site * Decimal(row["unit_value"]) * Decimal(row["contract_pct"]) / Decimal("100")
    # The contract's chosen rounding rule decides, never the Decimal
    # context default: per-line rules round this record, total rules
    # keep the line unrounded and round the total in materials_totals.
    claim_cum = rounding.money(raw) if rounding is not None and rounding.per_line else raw
    if row.get("status") == "cancelled":
        # A cancelled record carries no claim money anywhere it is
        # shown — screen, print or CSV — so its line never
        # contradicts the standing total it is excluded from.
        claim_cum = ZERO
    return {
        "delivered_qty": delivered,
        "installed_qty": installed,
        "on_site_qty": on_site,
        "claim_cum": claim_cum,
    }


def _list_materials(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM materials_on_site WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]


def _get_material(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM materials_on_site WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _create_material(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        entry = _entry(self, contract_id, fields)
        for row in _list_materials(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"رفض — مواد الموقع: المادة {reference} هي نفس سجل {row['reference']} — نفس المرجع مرتين مرفوض ومفيش حاجة اتحفظت. material {reference} is the same record as {row['reference']} — "
                    "same reference twice refused, nothing stored"
                )
        cur = self.conn.execute(
            "INSERT INTO materials_on_site (contract_id, reference, name, boq_code, unit, "
            "delivered_qty, installed_qty, unit_value, contract_pct, recorded_on, history) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (contract_id, reference, *entry, "recorded"),
        )
        self.conn.commit()
        return cur.lastrowid


def _correct_material(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_material(self, entry_id)
        if not row:
            raise ValueError(
                "رفض — مواد الموقع: سجل المادة مش موجود ومفيش حاجة اتغيرت. material record not found — nothing changed"
            )
        if row["status"] != "standing":
            raise ValueError(
                f"رفض — مواد الموقع: المادة {row['reference']} حالتها {row['status']} ومفيش حاجة اتغيرت. material {row['reference']} is {row['status']} — nothing changed"
            )
        entry = _entry(self, int(row["contract_id"]), fields)
        current = (
            row["name"],
            row["boq_code"],
            row["unit"],
            Decimal(row["delivered_qty"]),
            Decimal(row["installed_qty"]),
            Decimal(row["unit_value"]),
            Decimal(row["contract_pct"]),
            row["recorded_on"],
        )
        submitted = (*entry[:3], *(Decimal(v) for v in entry[3:7]), entry[7])
        if submitted == current:
            raise ValueError(
                f"رفض — مواد الموقع: المادة {row['reference']} واقفة بالضبط زي ما التصحيح ده بيقول — نفس التصحيح مرتين مرفوض ومفيش حاجة اتغيرت. material {row['reference']} already stands exactly as this correction "
                "states — same correction twice refused, nothing changed"
            )
        reason = str(fields.get("reason") or "").strip()
        if not reason:
            raise ValueError("reason is required — السبب مطلوب، nothing changed")
        too_long = reason_too_long("reason", reason)
        if too_long:
            raise ValueError(too_long)
        history = (
            row["history"]
            + f"\ncorrected (was delivered {row['delivered_qty']}, installed {row['installed_qty']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE materials_on_site SET name=?, boq_code=?, unit=?, delivered_qty=?, "
            "installed_qty=?, unit_value=?, contract_pct=?, recorded_on=?, history=? WHERE id=?",
            (*entry, history, entry_id),
        )
        self.conn.commit()


def _set_material_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_material(self, entry_id)
        if not row:
            raise ValueError(
                "رفض — مواد الموقع: سجل المادة مش موجود ومفيش حاجة اتغيرت. material record not found — nothing changed"
            )
        reason = str(reason or "").strip()
        if not reason:
            raise ValueError("reason is required — السبب مطلوب، nothing changed")
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"رفض — مواد الموقع: المادة {row['reference']} حالتها {row['status']} ومش هتتنقل لـ{status} ومفيش حاجة اتغيرت. material {row['reference']} is {row['status']}; it cannot move to {status} — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "materials_on_site", ("status", "history"), (status, history), entry_id)


def _materials_totals(self: Store, contract_id: int, as_of: str | None = None) -> dict[str, Any]:
    rows = [r for r in _list_materials(self, contract_id) if r["status"] == "standing"]
    if as_of is not None:
        # A claim carries the position at its period end: material
        # recorded after that date belongs to a later claim, never
        # to this one, however late this claim is certified.
        rows = [r for r in rows if parse_date(r["recorded_on"], "recorded_on") <= as_of]
    totals: dict[str, Any] = {
        "standing": len(rows),
        "delivered_qty": ZERO,
        "installed_qty": ZERO,
        "on_site_qty": ZERO,
        "claim_cum": ZERO,
    }
    contract = self.get_contract(contract_id)
    rounding = Rounding(contract["rounding_rule"]) if contract else None
    for row in rows:
        pos = material_position(row, rounding)
        for key in ("delivered_qty", "installed_qty", "on_site_qty", "claim_cum"):
            totals[key] += pos[key]
    if rounding is not None:
        # Per-line: total is the sum of rounded lines. Total rules:
        # round the summed total once, by the chosen mode/quantum.
        totals["claim_cum"] = rounding.total([totals["claim_cum"]]) if not rounding.per_line else totals["claim_cum"]
        if rounding.per_line:
            totals["claim_cum"] = rounding.money(totals["claim_cum"])
    return totals


def _import_materials(self: Store, contract_id: int, rows: list[dict[str, Any]]) -> int:
    """All-or-nothing import; every bad row named by line."""
    errors: list[str] = []
    seen = {identity_key(r["reference"]) for r in _list_materials(self, contract_id)}
    prepared: list[tuple[str, tuple[Any, ...], str]] = []
    for index, fields in enumerate(rows, start=2):
        try:
            reference = _required(fields, "reference")
            entry = _entry(self, contract_id, fields)
            if identity_key(reference) in seen:
                raise ValueError(
                    f"رفض — مواد الموقع: المادة {reference} مسجلة قبل كده — نفس المرجع مرتين. material {reference} is already recorded — same reference twice"
                )
            seen.add(identity_key(reference))
            status = str(fields.get("status") or "standing").strip() or "standing"
            if status not in ("standing", "cancelled"):
                raise ValueError(
                    f"رفض — مواد الموقع: status {status!r} لازم تكون standing أو cancelled زي ما اتصدّرت ومفيش حاجة اتحفظت. status {status!r} must be standing or cancelled as exported — refused, nothing stored"
                )
            prepared.append((reference, entry, status))
        except ValueError as exc:
            errors.append(
                f"رفض — مواد الموقع: سطر {fields.get('_line', index)}: {exc}. line {fields.get('_line', index)}: {exc}"
            )
    if errors:
        raise ValueError("رفض — مواد الموقع: 0 اتستورد. 0 imported. " + " ".join(errors))
    with self.immediate():
        for reference, entry, status in prepared:
            history = "imported" if status == "standing" else "imported as cancelled from CSV export"
            self.conn.execute(
                "INSERT INTO materials_on_site (contract_id, reference, name, boq_code, unit, "
                "delivered_qty, installed_qty, unit_value, contract_pct, recorded_on, status, history) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (contract_id, reference, *entry, status, history),
            )
        self.conn.commit()
    return len(prepared)

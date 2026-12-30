"""Price adjustment: GCC 49 index formula and FAR EPA limits.

Coefficients, indices and amounts are user-entered contract facts;
nothing here invents them.  A stale index month, coefficients that do
not sum to 1, or a magnitude that cannot be right is refused with a
named message instead of being applied silently.
"""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal
from typing import Any

from .money import ZERO, Rounding, parse_decimal

PRICE_ADJUSTMENT_BASES = {
    "off": "مفيش فروق أسعار في العقد — no price adjustment in this contract",
    "spd-gcc49-formula": (
        "معادلة GCC 49: Pc = A + Σ B·Im/Io (World Bank SPD) — SPD GCC 49 formula Pc = A + sum B*Im/Io"
    ),
    "far-negotiated": (
        "مبلغ متفاوض عليه ببند FAR 52.216-2/-4 يدخله المستخدم بسبب — "
        "FAR 52.216-2/-4 negotiated amount entered by the user"
    ),
}


def _price_value(value: object, label: str) -> Decimal:
    if value is None or (isinstance(value, str) and not value.strip()):
        raise ValueError(f"{label}: missing — empty cell is an error, the program does not fill it")
    return parse_decimal(value, label)


def price_factor(fixed_a: object, inputs: Iterable[dict[str, Any]] | None) -> Decimal:
    """Pc = A + Σ B·Im/Io (SPD GCC 49), Decimal, unrounded.

    Coefficients must sum to exactly 1; every value is user-entered.
    """
    a = _price_value(fixed_a, "fixed coefficient A")
    if a < 0:
        raise ValueError("fixed coefficient A: negative")
    total_b = ZERO
    pc = a
    for row in inputs or []:
        name = str(row.get("name") or row.get("name_en") or "?")
        b = _price_value(row.get("coefficient_b"), f"{name} coefficient B")
        io = _price_value(row.get("base_index_io"), f"{name} base index Io")
        im = _price_value(row.get("current_index_im"), f"{name} current index Im")
        if b < 0:
            raise ValueError(f"{name}: negative coefficient B")
        if io <= 0:
            raise ValueError(f"{name}: base index Io must be above zero")
        if im < 0:
            raise ValueError(f"{name}: current index Im is negative")
        # Magnitude guard both ways: a near-zero Io (1e-999) otherwise
        # makes Pc astronomical and the claim crashes later, raw.
        if io < Decimal("0.000000001"):
            raise ValueError(
                f"{name}: base index Io magnitude too small ({io}); check the index value — nothing was adjusted"
            )
        term = b * im / io
        if term > Decimal("1000000"):
            raise ValueError(
                f"{name}: index ratio Im/Io magnitude too large "
                f"({im}/{io}); check the index values — "
                "nothing was adjusted"
            )
        total_b += b
        pc += term
    if a + total_b != Decimal("1"):
        raise ValueError(
            f"coefficients A + sum B = {a + total_b}, not 1 — correct the contract coefficients; nothing was adjusted"
        )
    return pc


def price_adjustment(
    contract: dict[str, Any],
    gross_before: Decimal | int | str,
    fixed_a: object,
    inputs: Iterable[dict[str, Any]] | None,
) -> dict[str, Any]:
    """Adjustment on the named base (this claim's gross before adjustment)."""
    basis = (contract or {}).get("price_adjustment_basis") or ""
    rnd = Rounding(contract["rounding_rule"])
    gross_before = Decimal(gross_before)
    if basis == "off":
        return {
            "pc": None,
            "adjusted": rnd.money(gross_before),
            "adjustment": Decimal("0.00"),
            "label": PRICE_ADJUSTMENT_BASES["off"],
        }
    if basis == "spd-gcc49-formula":
        pc = price_factor(fixed_a, inputs)
        try:
            adjusted = rnd.money(gross_before * pc)
        except Exception:
            raise ValueError(
                f"price factor Pc={pc} on gross {gross_before} is out "
                "of range; check the index values — nothing was "
                "adjusted"
            ) from None
        return {
            "pc": pc,
            "adjusted": adjusted,
            "adjustment": adjusted - rnd.money(gross_before),
            "label": PRICE_ADJUSTMENT_BASES[basis],
        }
    if basis == "far-negotiated":
        return {
            "pc": None,
            "adjusted": rnd.money(gross_before),
            "adjustment": Decimal("0.00"),
            "label": PRICE_ADJUSTMENT_BASES[basis],
        }
    if basis == "":
        return {
            "pc": None,
            "adjusted": rnd.money(gross_before),
            "adjustment": Decimal("0.00"),
            "label": "أساس فروق الأسعار مش مسجل في إعدادات العقد — "
            "price adjustment basis not recorded; correct "
            "the contract settings, nothing was adjusted",
        }
    raise ValueError(f"unknown price adjustment basis: {basis!r}")


def price_inputs_of(
    contract: dict[str, Any] | list[dict[str, Any]] | tuple[dict[str, Any], ...] | None,
) -> list[dict[str, str]]:
    """Indexed inputs as entered, normalised to audit-trail fields.

    Accepts a contract dict (``price_inputs`` list or
    ``price_inputs_json`` string) or a bare list of input rows.
    Values stay exactly as entered (strings), never reformatted.
    """
    import json as _json

    if isinstance(contract, (list, tuple)):
        rows = list(contract)
    else:
        rows = (contract or {}).get("price_inputs") or (contract or {}).get("price_inputs_json") or []
        if isinstance(rows, str):
            try:
                rows = _json.loads(rows or "[]")
            except ValueError:
                rows = []
    out = []
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        out.append(
            {
                "name_ar": str(row.get("name_ar") or ""),
                "name": str(row.get("name") or row.get("name_en") or ""),
                "coefficient_b": str(row.get("coefficient_b") or ""),
                "base_index_io": str(row.get("base_index_io") or ""),
                "current_index_im": str(row.get("current_index_im") or ""),
                "index_source": str(row.get("index_source") or ""),
                "index_reference": str(row.get("index_reference") or ""),
                "period": str(row.get("period") or ""),
            }
        )
    return out


def index_month(raw: object) -> str | None:
    """YYYY-MM from a YYYY-MM or YYYY-MM-DD index period, else None."""
    text = str(raw or "").strip()
    parts = text.split("-")
    if len(parts) not in (2, 3):
        return None
    year, month = parts[0], parts[1]
    if len(year) != 4 or not year.isdigit() or len(month) != 2 or not month.isdigit() or not 1 <= int(month) <= 12:
        return None
    if len(parts) == 3 and (len(parts[2]) != 2 or not parts[2].isdigit() or not 1 <= int(parts[2]) <= 31):
        return None
    return f"{year}-{month}"


def stale_price_index_errors(contract: dict[str, Any] | None, period_from: object, period_to: object) -> list[str]:
    """Refusals for applying an index outside the claim period.

    Only the GCC 49 formula applies an index.  Each input's period
    (YYYY-MM) must fall inside the claim period's months; a stale or
    future index month, or a period that cannot be read as YYYY-MM,
    is named with both periods so the user corrects the settings
    instead of the claim silently using another month's index.
    """
    if (contract or {}).get("price_adjustment_basis") != "spd-gcc49-formula":
        return []
    from_month = str(period_from or "")[:7]
    to_month = str(period_to or "")[:7]
    errors = []
    for row in price_inputs_of(contract):
        name = row["name"] or row["name_ar"] or "?"
        month = index_month(row["period"])
        if month is None:
            errors.append(
                f"فترة مؤشر {name} مكتوبة «{row['period']}» ومش مفهومة "
                f"كشهر — اكتبها YYYY-MM (مثل {to_month}) في إعدادات "
                f"العقد؛ فترة المستخلص {period_from} ← {period_to}. "
                f"Index period for {name} is {row['period']!r}, not a "
                f"YYYY-MM month; claim period is {period_from} to "
                f"{period_to}. Nothing was applied."
            )
        elif not from_month <= month <= to_month:
            errors.append(
                f"مؤشر {name} فترته {month} مش فترة المستخلص "
                f"{from_month} ← {to_month} ({period_from} ← "
                f"{period_to}) — مؤشر شهر تاني (stale index month) "
                f"مش هيتطبّق في السر؛ حدّث المؤشرات لفترة المستخلص "
                f"في إعدادات العقد. Index {name} period {month} is "
                f"outside the claim period {from_month} to {to_month} "
                f"({period_from} to {period_to}); update the index "
                f"inputs for the claim month. Nothing was applied."
            )
    return errors


def index_correction_delta(
    base_amount: Decimal | int | str,
    old_pc: Decimal | int | str,
    corrected_pc: Decimal | int | str,
    rounding: Rounding,
) -> Decimal:
    """Correcting line for the NEXT certificate; certified claim untouched."""
    return rounding.money(Decimal(base_amount) * (Decimal(corrected_pc) - Decimal(old_pc)))


def far_epa_check(
    clause: str,
    *,
    total_contract_price: Decimal | int | str,
    original_unit_price: Decimal | int | str,
    aggregate_increase: Decimal | int | str,
    net_change: Decimal | int | str,
) -> dict[str, Any]:
    """FAR 52.216-2/-4 limits named when they bite (docs G8).

    52.216-2: aggregate increases capped at 10% of original unit price.
    52.216-4: same cap, plus no adjustment below 3% net change of the
    total contract price. Amounts are user-entered facts.
    """
    if clause not in ("far-52.216-2", "far-52.216-4"):
        raise ValueError(f"unknown FAR EPA clause: {clause!r}")
    total = Decimal(total_contract_price)
    unit = Decimal(original_unit_price)
    agg = Decimal(aggregate_increase)
    net = Decimal(net_change)
    messages, ok = [], True
    cap = unit * Decimal("0.10")
    if agg > cap:
        ok = False
        messages.append(
            f"{clause}: aggregate increases {agg} exceed the 10% cap "
            f"{cap} of original unit price {unit} by {agg - cap} — "
            "الزيادة المجمعة عدّت حد 10% من سعر الوحدة الأصلي"
        )
    else:
        messages.append(f"{clause}: aggregate increases {agg} within the 10% cap {cap} of original unit price {unit}")
    if clause == "far-52.216-4":
        floor = total * Decimal("0.03")
        if abs(net) < floor:
            ok = False
            messages.append(
                f"far-52.216-4: net change {net} is below the 3% floor "
                f"{floor} of total contract price {total} — no adjustment; "
                "صافي التغيير أقل من حد 3% من إجمالي قيمة العقد"
            )
        else:
            messages.append(
                f"far-52.216-4: net change {net} reaches the 3% floor {floor} of total contract price {total}"
            )
    return {"ok": ok, "messages": messages}

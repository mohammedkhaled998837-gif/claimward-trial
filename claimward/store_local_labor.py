"""Local labor allocation register (SPD GCC 9.4.1).

As stated in the PCC, the Contractor shall allocate not less
than 30% of the total labor cost under the contract to the
employment of local Contractor's Personnel (local labor) with
appropriate skills and experience (GCC 9.4.1).

Each entry is one period: total labor cost and local labor
cost as Decimal money in a named currency, the PCC required
percent typed from the PCC (never defaulted, and below 30
refused because the clause says not less than 30%), and the
local skill mix stated explicitly (skilled, semi-skilled,
unskilled headcounts, write 0 when none).  The local share,
whether it meets the PCC percent, and the shortfall amount
are derived, never typed.  Cumulative totals are per currency
and never mixed.  An overlapping standing period in the same
currency is refused so the same labor cost is never counted
twice.  Correction and cancel/restore need a written reason
and history is preserved.
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .money import parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
from .store_identity import identity_key
from .store_register import insert_entry, refuse_duplicate_reference

if TYPE_CHECKING:
    from .store import Store

MINIMUM_PERCENT = Decimal("30")


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "period_start",
    "period_end",
    "currency",
    "total_labor_cost",
    "local_labor_cost",
    "pcc_percent",
    "skilled",
    "semi_skilled",
    "unskilled",
)


def _money(fields: dict[str, Any], name: str) -> Decimal:
    raw = str(fields.get(name) or "").strip()
    if not raw:
        raise ValueError(f"{name} is required: write it explicitly — refused, nothing stored")
    return parse_decimal(raw, name)


def _headcount(fields: dict[str, Any], name: str) -> int:
    raw = str(fields.get(name) or "").strip()
    if not raw:
        raise ValueError(
            f"{name} is required: state the local headcount explicitly, write 0 when none — refused, nothing stored"
        )
    if not raw.isdigit():
        raise ValueError(
            f"{name} {raw!r} must be a whole headcount, never negative or fractional — refused, nothing stored"
        )
    return int(raw)


def _figures(fields: dict[str, Any]) -> tuple[Decimal, Decimal, Decimal, int, int, int]:
    total = _money(fields, "total_labor_cost")
    if total <= 0:
        raise ValueError(
            f"total_labor_cost {format(total, 'f')} must be above zero; "
            "the local share of GCC 9.4.1 is of the total labor "
            "cost — refused, nothing stored"
        )
    local = _money(fields, "local_labor_cost")
    if local < 0:
        raise ValueError(f"local_labor_cost {format(local, 'f')} must not be negative — refused, nothing stored")
    if local > total:
        raise ValueError(
            f"local_labor_cost {format(local, 'f')} is above "
            f"total_labor_cost {format(total, 'f')}; local labor is "
            "part of the total labor cost (GCC 9.4.1) — refused, "
            "nothing stored"
        )
    pcc = _money(fields, "pcc_percent")
    if pcc < MINIMUM_PERCENT:
        raise ValueError(
            f"pcc_percent {format(pcc, 'f')} is below 30; GCC 9.4.1 "
            "requires not less than 30% of the total labor cost to "
            "local labor as stated in the PCC — refused, nothing "
            "stored"
        )
    if pcc > 100:
        raise ValueError(
            f"pcc_percent {format(pcc, 'f')} is above 100; a share of "
            "the total labor cost cannot pass the whole — refused, "
            "nothing stored"
        )
    return (
        total,
        local,
        pcc,
        _headcount(fields, "skilled"),
        _headcount(fields, "semi_skilled"),
        _headcount(fields, "unskilled"),
    )


def local_share(row: dict[str, Any]) -> Decimal:
    """Local share percent of one entry, derived exactly."""
    return Decimal(row["local_labor_cost"]) / Decimal(row["total_labor_cost"]) * 100


def local_shortfall(row: dict[str, Any]) -> Decimal:
    """Extra local amount that would have met the PCC percent."""
    required = Decimal(row["total_labor_cost"]) * Decimal(row["pcc_percent"]) / 100
    shortfall = required - Decimal(row["local_labor_cost"])
    return shortfall if shortfall > 0 else Decimal("0")


def local_labor_standing(row: dict[str, Any]) -> str:
    """Named standing of one entry."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    share = format(local_share(row).normalize(), "f")
    label = (
        f"{row['reference']}: local {row['local_labor_cost']} of "
        f"total labor cost {row['total_labor_cost']} {row['currency']} "
        f"= {share}% local, PCC requires {row['pcc_percent']}%"
    )
    shortfall = local_shortfall(row)
    if shortfall > 0:
        return (
            f"{label}; below the PCC percent — shortfall "
            f"{format(shortfall.normalize(), 'f')} {row['currency']} "
            "more local labor cost would have met it (GCC 9.4.1)"
        )
    return f"{label}; meets the PCC percent (GCC 9.4.1)"


def _list_local_labor(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM local_labor WHERE contract_id=? ORDER BY period_start, reference, id",
            (contract_id,),
        )
    ]


def _get_local_labor(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM local_labor WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _check_overlap(
    self: Store,
    contract_id: int,
    currency: str,
    period_start: str,
    period_end: str,
    exclude_id: int | None,
) -> None:
    for row in _list_local_labor(self, contract_id):
        if row["status"] != "standing" or row["id"] == exclude_id:
            continue
        if identity_key(row["currency"]) != identity_key(currency):
            continue
        if period_start <= row["period_end"] and row["period_start"] <= period_end:
            raise ValueError(
                f"period {period_start} to {period_end} overlaps "
                f"standing entry {row['reference']} "
                f"({row['period_start']} to {row['period_end']}) in "
                f"{currency}; the same labor cost must not be "
                "counted twice (GCC 9.4.1) — refused, nothing stored"
            )


@archived_guard("contract", "create_local_labor")
def _create_local_labor(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        period_start = parse_date(_required(fields, "period_start"), "period_start")
        period_end = parse_date(_required(fields, "period_end"), "period_end")
        if period_end < period_start:
            raise ValueError(f"period_end {period_end} is before period_start {period_start} — refused, nothing stored")
        currency = _required(fields, "currency")
        total, local, pcc, skilled, semi_skilled, unskilled = _figures(fields)
        refuse_duplicate_reference(_list_local_labor(self, contract_id), reference)
        _check_overlap(self, contract_id, currency, period_start, period_end, None)
        return insert_entry(
            self.conn,
            "local_labor",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                period_start,
                period_end,
                currency,
                format(total, "f"),
                format(local, "f"),
                format(pcc, "f"),
                skilled,
                semi_skilled,
                unskilled,
                (
                    f"{period_start} to {period_end}: local "
                    f"{format(local, 'f')} of total "
                    f"{format(total, 'f')} {currency}, PCC "
                    f"{format(pcc, 'f')}%, local headcounts "
                    f"skilled {skilled} semi-skilled {semi_skilled} "
                    f"unskilled {unskilled}"
                ),
            ),
        )


@archived_guard("local_labor", "correct_local_labor")
def _correct_local_labor(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_local_labor(self, entry_id)
        if not row:
            raise ValueError("local labor entry not found — nothing changed")
        if row["status"] != "standing":
            raise ValueError(f"entry {row['reference']} is {row['status']} — nothing changed")
        total, local, pcc, skilled, semi_skilled, unskilled = _figures(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"] + f"\ncorrected figures (was local {row['local_labor_cost']} "
            f"of total {row['total_labor_cost']} {row['currency']}, "
            f"PCC {row['pcc_percent']}%, headcounts {row['skilled']}/"
            f"{row['semi_skilled']}/{row['unskilled']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE local_labor SET total_labor_cost=?,"
            " local_labor_cost=?, pcc_percent=?, skilled=?,"
            " semi_skilled=?, unskilled=?, history=? WHERE id=?",
            (
                format(total, "f"),
                format(local, "f"),
                format(pcc, "f"),
                skilled,
                semi_skilled,
                unskilled,
                history,
                entry_id,
            ),
        )
        self.conn.commit()


@archived_guard("local_labor", "set_local_labor_status")
def _set_local_labor_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_local_labor(self, entry_id)
        if not row:
            raise ValueError("local labor entry not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"entry {row['reference']} is {row['status']}; it cannot move to {status} from there — nothing changed"
            )
        if status == "standing":
            _check_overlap(
                self,
                row["contract_id"],
                row["currency"],
                row["period_start"],
                row["period_end"],
                entry_id,
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        self.conn.execute(
            "UPDATE local_labor SET status=?, history=? WHERE id=?",
            (status, history, entry_id),
        )
        self.conn.commit()


def _local_labor_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_local_labor(self, contract_id) if r["status"] == "standing"]
    by_currency: dict[str, dict[str, Decimal]] = {}
    for row in rows:
        bucket = by_currency.setdefault(
            row["currency"],
            {"total": Decimal("0"), "local": Decimal("0"), "share": Decimal("0")},
        )
        bucket["total"] += Decimal(row["total_labor_cost"])
        bucket["local"] += Decimal(row["local_labor_cost"])
    for bucket in by_currency.values():
        bucket["share"] = bucket["local"] / bucket["total"] * 100
    return {
        "standing": len(rows),
        "meeting": sum(1 for r in rows if local_shortfall(r) == 0),
        "below": sum(1 for r in rows if local_shortfall(r) > 0),
        "skilled": sum(r["skilled"] for r in rows),
        "semi_skilled": sum(r["semi_skilled"] for r in rows),
        "unskilled": sum(r["unskilled"] for r in rows),
        "by_currency": by_currency,
    }

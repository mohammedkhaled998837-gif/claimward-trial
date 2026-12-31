"""Undo and amendment paths for variation orders."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .money import ZERO
from .store_archive_guard import archived_guard
from .store_contracts import variation_line_value
from .store_identity import name_too_long, present, reason_too_long

if TYPE_CHECKING:
    from .store import Store


def _later_applied_vo_codes(self: Store, vo: dict[str, Any]) -> list[str]:
    """Codes a later applied VO also touched: amending/withdrawing this
    one underneath it would clobber that VO's figures, so refuse and let
    the user correct the later VO first."""
    rows = self.conn.execute(
        "SELECT v.number AS number, l.code AS code FROM variations v"
        " JOIN variation_lines l ON l.variation_id = v.id"
        " WHERE v.contract_id = ? AND v.id > ? AND v.applied = 1"
        " AND v.withdrawn = 0",
        (vo["contract_id"], vo["id"]),
    ).fetchall()
    own = {r["code"] for r in self.conn.execute("SELECT code FROM variation_lines WHERE variation_id = ?", (vo["id"],))}
    return sorted({f"{r['number']} ({r['code']})" for r in rows if r["code"] in own})


def _claims_standing_on_vo(self: Store, vo: dict[str, Any], lines: Sequence[dict[str, Any]]) -> list[str]:
    """Submitted/certified claims whose money already stands on this
    VO's lines: a cumulative quantity on an item the VO introduced, on
    an item the VO repriced (the whole quantity moved rate), or beyond
    the quantity the item had before the VO (claimed into its delta).
    Amending the VO's qty/rate underneath such a claim would rewrite
    the revised sum while the claim's cumulative gross stays frozen,
    so the difference is never clawed back.  Returns one named string
    per standing claim line."""
    standing = []
    for line in lines:
        rows = self.conn.execute(
            "SELECT c.number AS number, c.status AS status, cl.cum_qty AS cum_qty"
            " FROM claim_lines cl JOIN claims c ON c.id = cl.claim_id"
            " JOIN items i ON i.id = cl.item_id"
            " WHERE c.contract_id = ? AND c.status IN ('submitted','certified')"
            " AND i.code = ? ORDER BY c.number",
            (vo["contract_id"], line["code"]),
        ).fetchall()
        for row in rows:
            cum_qty = Decimal(row["cum_qty"])
            if cum_qty == 0:
                continue
            if line["prev_boq_qty"] is None:
                stands = True  # item this VO introduced
            elif line["rate"] is not None and Decimal(line["rate"]) != Decimal(line["prev_rate"]):
                stands = True  # VO repriced the item's whole quantity
            else:
                stands = cum_qty > Decimal(line["prev_boq_qty"])
            if stands:
                standing.append(
                    f"claim {row['number']} is {row['status']} with cumulative qty {row['cum_qty']} on {line['code']}"
                )
    return standing


@archived_guard("variation", "withdraw_variation")
def _withdraw_variation(self: Store, vo_id: int, reason: str = "") -> bool:
    """Withdraw a VO, reversing its effect on the item list but keeping
    the record visible as superseded with its lines, value and reason.

    Refuses when a submitted/certified claim already stands on it, or a
    later applied VO touched the same items.  A written reason is
    required; it is never invented.
    """
    vo = self.get_variation(vo_id)
    if not vo or vo.get("withdrawn"):
        return False
    if not str(reason or "").strip():
        raise ValueError("withdrawing a variation order needs a written reason")
    too_long = reason_too_long("variation order withdrawal reason", str(reason).strip())
    if too_long:
        raise ValueError(too_long)
    # A never-applied VO never entered the money, so no claim can
    # stand on it: it stays withdrawable (and out of the money)
    # even after other claims certify.
    blocking = self.conn.execute(
        "SELECT COUNT(*) AS n FROM claims WHERE contract_id=? AND status IN ('submitted','certified')",
        (vo["contract_id"],),
    ).fetchone()["n"]
    if blocking and vo["applied"]:
        return False
    later = _later_applied_vo_codes(self, vo) if vo["applied"] else []
    if later:
        raise ValueError(
            "a later variation order stands on the same items (" + ", ".join(later) + "); correct or withdraw it first"
        )
    lines = [dict(r) for r in self.conn.execute("SELECT * FROM variation_lines WHERE variation_id=?", (vo_id,))]
    value = Decimal(vo["value"])
    if not vo["applied"]:
        # Never entered the money: record what it would have been worth
        # against the items as they stand, so the superseded record
        # still shows its value.
        value = ZERO
        for line in lines:
            item = self.conn.execute(
                "SELECT * FROM items WHERE contract_id=? AND code=?", (vo["contract_id"], line["code"])
            ).fetchone()
            qty_delta = Decimal(line["qty_delta"])
            if item:
                scope = line.get("rate_change_scope") or ""
                certified = (
                    Decimal(str(line["certified_qty_before"]))
                    if line.get("certified_qty_before") is not None
                    else self._certified_qty(vo["contract_id"], item["code"])
                    if scope == "from_now"
                    else ZERO
                )
                value += variation_line_value(
                    Decimal(item["boq_qty"]),
                    Decimal(item["rate"]),
                    qty_delta,
                    Decimal(line["rate"]) if line["rate"] is not None else None,
                    scope,
                    certified,
                )
            elif line["rate"] is not None:
                value += qty_delta * Decimal(line["rate"])
    with self.conn:
        if vo["applied"]:
            for line in lines:
                item = self.conn.execute(
                    "SELECT * FROM items WHERE contract_id=? AND code=?", (vo["contract_id"], line["code"])
                ).fetchone()
                if not item:
                    continue
                if item["source"] == "variation" and item["variation_id"] == vo_id:
                    self.conn.execute("DELETE FROM claim_lines WHERE item_id=?", (item["id"],))
                    self.conn.execute("DELETE FROM measurement_sheets WHERE item_id=?", (item["id"],))
                    self.conn.execute("DELETE FROM items WHERE id=?", (item["id"],))
                elif line["prev_boq_qty"] is not None:
                    self.conn.execute(
                        "UPDATE items SET boq_qty=?, rate=? WHERE id=?",
                        (line["prev_boq_qty"], line["prev_rate"], item["id"]),
                    )
        self.conn.execute(
            "UPDATE variations SET withdrawn=1, applied=0, value=?, withdrawn_reason=? WHERE id=?",
            (str(value), str(reason).strip(), vo_id),
        )
    return True


@archived_guard("variation", "update_variation")
def _update_variation(self: Store, vo_id: int, title: str, approval_date: str, approval_ref: str) -> None:
    text_errors = [
        e
        for e in (
            reason_too_long("variation order title", title),
            name_too_long("approval_ref", approval_ref),
        )
        if e
    ]
    if text_errors:
        raise ValueError("; ".join(text_errors))
    vo = self.get_variation(vo_id)
    if vo and vo.get("withdrawn"):
        raise ValueError(
            "a withdrawn (superseded) variation order cannot be amended; record a new variation order instead"
        )
    if vo and vo["approved"] and (not str(approval_date or "").strip() or not str(approval_ref or "").strip()):
        raise ValueError("an approved variation order keeps its approval date and reference; they cannot be blanked")
    with self.conn:
        self.conn.execute(
            "UPDATE variations SET title=?, approval_date=?, approval_ref=? WHERE id=?",
            (title, approval_date, approval_ref, vo_id),
        )


@archived_guard("variation", "amend_variation")
def _amend_variation(
    self: Store,
    vo_id: int,
    title: str,
    approval_date: str,
    approval_ref: str,
    line_edits: Mapping[int, tuple[Decimal, Decimal | None]],
    confirm_sanity: bool = False,
) -> list[str]:
    """Amend a VO on screen: title/approval plus each line's qty_delta
    and rate.  ``line_edits`` maps line id -> (qty_delta Decimal,
    rate Decimal or None for 'rate unchanged' where the line never
    carried one).  An applied VO's items and value are recomputed from
    the position before it (prev_boq_qty/prev_rate), so the revised
    contract sum moves by exactly the correction.  Every error is
    collected and nothing changes when any line is wrong.  A qty/rate
    change is refused by name while a submitted/certified claim stands
    on the VO's lines (like withdrawing it); title/approval corrections
    with unchanged figures stay possible.  Returns the old -> new
    change strings for the audit trail.
    """
    vo = self.get_variation(vo_id)
    if not vo:
        raise ValueError("variation order not found")
    if vo.get("withdrawn"):
        raise ValueError(
            "a withdrawn (superseded) variation order cannot be amended; record a new variation order instead"
        )
    errors = []
    errors += [
        e
        for e in (
            reason_too_long("variation order title", title),
            name_too_long("approval_ref", approval_ref),
        )
        if e
    ]
    if vo["approved"] and (not str(approval_date or "").strip() or not str(approval_ref or "").strip()):
        errors.append("an approved variation order keeps its approval date and reference; they cannot be blanked")
    lines = [
        dict(r) for r in self.conn.execute("SELECT * FROM variation_lines WHERE variation_id=? ORDER BY id", (vo_id,))
    ]
    codes = [line["code"] for line in lines]
    if len(set(codes)) != len(codes):
        errors.append(
            "this variation order repeats an item code; withdraw it and record it again with one line per item"
        )
    later = _later_applied_vo_codes(self, vo) if vo["applied"] else []
    if later:
        errors.append("a later variation order stands on the same items (" + ", ".join(later) + "); correct it first")
    if vo["applied"]:
        figures_change = any(
            line["id"] in line_edits
            and (
                Decimal(line["qty_delta"]) != line_edits[line["id"]][0]
                or (line["rate"] is None) != (line_edits[line["id"]][1] is None)
                or (
                    line["rate"] is not None
                    and line_edits[line["id"]][1] is not None
                    and Decimal(line["rate"]) != line_edits[line["id"]][1]
                )
            )
            for line in lines
        )
        if figures_change:
            standing = _claims_standing_on_vo(self, vo, lines)
            if standing:
                errors.append(
                    f"{vo['number']}: " + "; ".join(standing) + " standing on this variation order; its quantity/rate"
                    " cannot be amended — nothing was changed; record a new"
                    " variation order for the correction instead"
                )
    # (line, new_qty_delta, new_rate, item_update)
    plan: list[tuple[dict[str, Any], Decimal, Decimal | None, tuple[Any, Decimal, Decimal] | None]] = []
    total_value = ZERO
    for line in lines:
        if line["id"] not in line_edits:
            errors.append(f"line {line['code']}: quantity is missing")
            continue
        new_delta, new_rate = line_edits[line["id"]]
        if new_rate is not None and new_rate < 0:
            errors.append(f"line {line['code']}: negative rate {new_rate}")
            continue
        if line["rate"] is not None and new_rate is None:
            errors.append(
                f"line {line['code']}: rate was {line['rate']} and cannot be blanked; write the corrected rate"
            )
            continue
        item = self.conn.execute(
            "SELECT * FROM items WHERE contract_id=? AND code=?", (vo["contract_id"], line["code"])
        ).fetchone()
        item_update: tuple[Any, Decimal, Decimal] | None = None
        line_value = ZERO
        if vo["applied"] and line["prev_boq_qty"] is not None:
            prev_qty = Decimal(line["prev_boq_qty"])
            prev_rate = Decimal(line["prev_rate"])
            eff_rate = new_rate if new_rate is not None else prev_rate
            if prev_qty + new_delta < 0:
                errors.append(
                    f"line {line['code']}: quantity after the variation would be negative ({prev_qty} + {new_delta})"
                )
                continue
            if item:
                new_item_qty = Decimal(item["boq_qty"]) + new_delta - Decimal(line["qty_delta"])
                item_update = (item["id"], new_item_qty, eff_rate)
            certified = (
                Decimal(str(line["certified_qty_before"])) if line.get("certified_qty_before") is not None else ZERO
            )
            line_value = variation_line_value(
                prev_qty, prev_rate, new_delta, new_rate, line.get("rate_change_scope") or "", certified
            )
        elif vo["applied"]:
            # Item this VO itself introduced.
            if new_delta <= 0:
                errors.append(f"line {line['code']}: a new item's quantity must stay positive")
                continue
            if new_rate is None:
                errors.append(f"line {line['code']}: a new item needs its rate")
                continue
            if item:
                item_update = (item["id"], new_delta, new_rate)
            line_value = new_delta * new_rate
        else:
            # Not in the money yet: validate as at recording time.
            if item:
                if Decimal(item["boq_qty"]) + new_delta < 0:
                    errors.append(f"line {line['code']}: quantity after the variation would be negative")
                    continue
            else:
                if new_delta <= 0:
                    errors.append(f"line {line['code']}: a new item's quantity must stay positive")
                    continue
                if new_rate is None:
                    errors.append(f"line {line['code']}: a new item needs its rate")
                    continue
        plan.append((line, new_delta, new_rate, item_update))
        total_value += line_value
    if vo["applied"] and not confirm_sanity:
        # Amending an approved VO re-enters the money at the new
        # value: same 10x sanity confirm as recording/approving
        # same confirm.
        contract = self.get_contract(vo["contract_id"])
        contract = present(contract, "contract")
        revised_after = self.revised_contract_value(contract) - Decimal(vo["value"]) + total_value
        sanity = self.vo_sanity_error(contract, total_value, revised_after)
        if sanity:
            errors.append(sanity)
    if errors:
        raise ValueError("; ".join(errors))
    changes = []
    if vo["title"] != title:
        changes.append(f"title {vo['title']} -> {title}")
    if (vo["approval_date"], vo["approval_ref"]) != (approval_date, approval_ref):
        changes.append(f"approval {vo['approval_date']}/{vo['approval_ref']} -> {approval_date}/{approval_ref}")
    for line, new_delta, new_rate, _ in plan:
        if Decimal(line["qty_delta"]) != new_delta:
            changes.append(f"{line['code']} qty_delta {line['qty_delta']} -> {new_delta}")
        old_rate = line["rate"] if line["rate"] is not None else "—"
        shown_new = str(new_rate) if new_rate is not None else "—"
        if old_rate != shown_new:
            changes.append(f"{line['code']} rate {old_rate} -> {shown_new}")
    if vo["applied"] and Decimal(vo["value"]) != total_value:
        changes.append(f"value {vo['value']} -> {total_value}")
    with self.conn:
        for line, new_delta, new_rate, item_update in plan:
            self.conn.execute(
                "UPDATE variation_lines SET qty_delta=?, rate=? WHERE id=?",
                (str(new_delta), str(new_rate) if new_rate is not None else None, line["id"]),
            )
            if item_update:
                item_id, new_qty, eff_rate = item_update
                self.conn.execute(
                    "UPDATE items SET boq_qty=?, rate=? WHERE id=?", (str(new_qty), str(eff_rate), item_id)
                )
        self.conn.execute(
            "UPDATE variations SET title=?, approval_date=?, approval_ref=?, value=? WHERE id=?",
            (title, approval_date, approval_ref, str(total_value) if vo["applied"] else vo["value"], vo_id),
        )
    return changes

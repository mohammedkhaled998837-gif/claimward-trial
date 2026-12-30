"""SQLite storage: variation orders on a contract.

Split out of :mod:`claimward.store_contracts` by job;
``ContractsMixin`` inherits this mixin and ``store_contracts``
re-exports the module-level names, so existing imports are unchanged.
Decimals are stored as TEXT so no binary floating point ever touches
money or quantities in the database either.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from typing import Any

from .money import ZERO, fmt
from .store_host import StoreHost
from .store_identity import identity_key, name_too_long, reason_too_long

# Approved rate-change scopes stored on the VO line (the existing
# amendment decision record): certified quantities stay at the old
# rate, or the amendment explicitly includes them.
RATE_CHANGE_SCOPES = {
    "rate_change": "from_now",
    "rate_change_includes_certified": "includes_certified",
}


def variation_line_value(
    prev_qty: Decimal,
    prev_rate: Decimal,
    qty_delta: Decimal,
    rate: Decimal | None,
    scope: str,
    certified_qty: Decimal,
) -> Decimal:
    """Value one VO line adds to the revised contract sum.

    A forward («from now») rate change keeps the quantity certified
    before it at the old rate and prices only the rest at the new
    rate; every other line is the new position minus the old.
    """
    eff_rate = rate if rate is not None else prev_rate
    if scope == "from_now" and eff_rate != prev_rate:
        return certified_qty * prev_rate + (prev_qty + qty_delta - certified_qty) * eff_rate - prev_qty * prev_rate
    return (prev_qty + qty_delta) * eff_rate - prev_qty * prev_rate


class ContractsVariationsMixin(StoreHost):
    def _certified_qty(self, contract_id: int, code: str) -> Decimal:
        _, per_item = self.previous_position(contract_id)
        entry = per_item.get(code)
        return entry["cum_qty"] if entry else ZERO

    # -- variations ------------------------------------------------------------
    def _variation_lines_value(self, contract_id: int, lines: Sequence[dict[str, Any]], scope: str = "") -> Decimal:
        """Value applying these lines would add, computed the same way
        apply_variation computes it, without touching anything.  A
        forward rate change (``scope`` from the decision being
        recorded, or the scope stored on the line) keeps certified
        quantities at the old rate."""
        items = {identity_key(i["code"]): i for i in self.list_items(contract_id)}
        value = ZERO
        for line in lines:
            qty_delta = Decimal(str(line["qty_delta"]))
            existing = items.get(identity_key(line["code"]))
            if existing:
                line_scope = line.get("rate_change_scope") or scope
                certified = (
                    Decimal(str(line["certified_qty_before"]))
                    if line.get("certified_qty_before") is not None
                    else self._certified_qty(contract_id, existing["code"])
                    if line_scope == "from_now"
                    else ZERO
                )
                value += variation_line_value(
                    Decimal(existing["boq_qty"]),
                    Decimal(existing["rate"]),
                    qty_delta,
                    Decimal(str(line["rate"])) if line.get("rate") is not None else None,
                    line_scope,
                    certified,
                )
            elif line.get("rate") is not None:
                value += qty_delta * Decimal(str(line["rate"]))
        return value

    def vo_sanity_error(self, contract: dict[str, Any], value: Decimal, revised_after: Decimal) -> str | None:
        """Named refusal when a VO entering the money is over 10x the
        original contract amount, or takes the revised contract sum
        past 10x it (one unchecked VO could inflate the
        revised value so the claim gross 10x guard never fired).
        Same sanity class as claim gross / prolongation / sub-claim;
        the engineer confirms explicitly with confirm_sanity."""
        base = Decimal(str(contract["contract_amount"] or "0"))
        if base <= 0:
            return None
        if abs(value) <= base * 10 and abs(revised_after) <= base * 10:
            return None
        return (
            f"قيمة أمر التغيير {fmt(value)} والقيمة المعدّلة للعقد "
            f"بعده {fmt(revised_after)} — واحدة منهم أكبر من 10 أضعاف "
            f"قيمة العقد الأصلية {fmt(base)}؛ راجع الأصفار، ولو "
            "صحيحة أكّد صراحة confirm_sanity. Variation order value "
            f"{fmt(value)} / revised contract sum {fmt(revised_after)} "
            f"exceeds 10x the original contract amount {fmt(base)}; "
            "check extra zeros or confirm_sanity explicitly — "
            "nothing was recorded"
        )

    def _vo_rate_conflicts(
        self, contract_id: int, lines: Sequence[dict[str, Any]]
    ) -> list[tuple[dict[str, Any], dict[str, Any]]]:
        """Lines naming an existing item at a different rate: applying
        one reprices the item's whole quantity, not just the delta
        (+1 at rate 1 would turn a 50x2000 item into rate 1
        and the next claim priced current qty at 1)."""
        items: dict[str, dict[str, Any]] = {}
        for item in self.list_items(contract_id):
            items.setdefault(identity_key(item["code"]), item)
        conflicts: list[tuple[dict[str, Any], dict[str, Any]]] = []
        for line in lines:
            existing_item = items.get(identity_key(line["code"]))
            if (
                existing_item
                and line.get("rate") is not None
                and Decimal(str(line["rate"])) != Decimal(existing_item["rate"])
            ):
                conflicts.append((existing_item, line))
        return conflicts

    def _vo_rate_decision_error(self, conflicts: Sequence[tuple[dict[str, Any], dict[str, Any]]]) -> str:
        named = "; ".join(
            f"{item['code']} {fmt(item['rate'])} -> {fmt(Decimal(str(line['rate'])))}" for item, line in conflicts
        )
        return (
            f"أمر التغيير بيغيّر فئة بند موجود ({named}) — تطبيق "
            "الفئة الجديدة بيعيد تسعير كمية البند كلها مش الكمية "
            "الإضافية بس، فقرار مسمّى مطلوب vo_resolution: كمية "
            "إضافية بفئة المقايسة additional_qty_boq_rate، أو تغيير "
            "فئة معتمد من دلوقتي والكميات المعتمدة قبل كده بفئتها "
            "القديمة rate_change، أو تغيير فئة معتمد يشمل الكميات "
            "المعتمدة قبل كده rate_change_includes_certified. Variation order "
            f"reprices an existing item ({named}); the new rate "
            "applies to the item's whole quantity, not only the "
            "delta, so a named vo_resolution decision is required: "
            "additional_qty_boq_rate, rate_change (certified quantities "
            "stay at the old rate) or rate_change_includes_certified "
            "(the amendment includes them; the difference is a named "
            "line in the next claim) — nothing was recorded"
        )

    def create_variation(
        self,
        contract_id: int,
        number: str,
        title: str,
        approved: bool,
        approval_date: str,
        approval_ref: str,
        lines: list[dict[str, Any]],
        confirm_sanity: bool = False,
        vo_resolution: str | None = None,
        instruction_date: str = "",
    ) -> int | None:
        """Record a VO; apply it to the item list only when approved."""
        if approved and (not str(approval_date or "").strip() or not str(approval_ref or "").strip()):
            raise ValueError("an approved variation order needs its approval date and approval reference")
        instructed = str(instruction_date or "").strip()
        approved_on = str(approval_date or "").strip()
        if instructed and approved_on:
            instructed_day: date | None
            approved_day: date | None
            try:
                instructed_day = date.fromisoformat(instructed)
                approved_day = date.fromisoformat(approved_on)
            except ValueError:
                instructed_day = approved_day = None
            if instructed_day and approved_day and instructed_day > approved_day:
                raise ValueError(
                    f"instruction date {instructed} is after approval date {approved_on} — "
                    "a variation order is instructed before it is approved; nothing was recorded"
                )
        # Number and approval reference are names, the title and each
        # line's description are written text, and a line's code/unit
        # are names: a paste accident past the limit in any of them is
        # refused naming the field and actual length, all at once,
        # instead of landing in the money record.
        text_errors = [
            e
            for e in (
                name_too_long("variation order number", number),
                name_too_long("approval_ref", approval_ref),
                reason_too_long("variation order title", title),
            )
            if e
        ]
        for line in lines:
            text_errors += [
                e
                for e in (
                    name_too_long("variation line item code", line.get("code")),
                    name_too_long("variation line unit", line.get("unit")),
                    reason_too_long("variation line description", line.get("description")),
                )
                if e
            ]
        if text_errors:
            raise ValueError("; ".join(text_errors))
        number_key = identity_key(number)
        duplicate = next(
            (v for v in self.list_variations(contract_id) if identity_key(v["number"]) == number_key), None
        )
        if duplicate:
            raise ValueError(
                f"variation order {duplicate['number']} already exists "
                "on this contract (a withdrawn VO keeps its number "
                "reserved); amend it or record the correction under a "
                "new number instead of recording the same number twice"
            )
        # A line naming an existing item under a case/zero-width
        # variant lands on that item's own spelling; it never splits
        # the item into two rows.
        items_by_key: dict[str, set[Any]] = {}
        for item in self.list_items(contract_id):
            items_by_key.setdefault(identity_key(item["code"]), set()).add(item["code"])
        seen_line_keys: dict[str, Any] = {}
        for line in lines:
            key = identity_key(line["code"])
            if key in seen_line_keys:
                raise ValueError(
                    f"item {line['code']} is repeated in this variation "
                    f"order (first as {seen_line_keys[key]}); combine "
                    "them into one line"
                )
            seen_line_keys[key] = line["code"]
            spellings = items_by_key.get(key)
            if spellings and len(spellings) > 1:
                raise ValueError(
                    f"item code {line['code']} is ambiguous: this "
                    f"contract already has {sorted(spellings)}; correct "
                    "the split items first, nothing was recorded"
                )
            if spellings:
                line["code"] = next(iter(spellings))
        conflicts = self._vo_rate_conflicts(contract_id, lines)
        if conflicts and vo_resolution == "additional_qty_boq_rate":
            for _item, line in conflicts:
                line["rate"] = None  # additional qty at the BOQ rate
            conflicts = []
        if approved and conflicts and vo_resolution not in RATE_CHANGE_SCOPES:
            raise ValueError(self._vo_rate_decision_error(conflicts))
        if approved and not confirm_sanity:
            contract = self.get_contract(contract_id)
            assert contract is not None
            value = self._variation_lines_value(contract_id, lines, RATE_CHANGE_SCOPES.get(vo_resolution or "", ""))
            sanity = self.vo_sanity_error(contract, value, self.revised_contract_value(contract) + value)
            if sanity:
                raise ValueError(sanity)
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO variations (contract_id, number, title, approved,"
                " approval_date, approval_ref, instruction_date) VALUES (?,?,?,?,?,?,?)",
                (contract_id, number, title, 1 if approved else 0, approval_date, approval_ref, instruction_date),
            )
            vo_id = cur.lastrowid
            conflict_codes = {item["code"] for item, _line in conflicts}
            for line in lines:
                scope = RATE_CHANGE_SCOPES.get(vo_resolution or "", "") if line["code"] in conflict_codes else ""
                self.conn.execute(
                    "INSERT INTO variation_lines (variation_id, code,"
                    " description, unit, qty_delta, rate, rate_change_scope)"
                    " VALUES (?,?,?,?,?,?,?)",
                    (
                        vo_id,
                        line["code"],
                        line.get("description", ""),
                        line.get("unit", ""),
                        str(line["qty_delta"]),
                        str(line["rate"]) if line.get("rate") is not None else None,
                        scope,
                    ),
                )
        if approved:
            self.apply_variation(vo_id)
        return vo_id

    def list_variations(self, contract_id: int) -> list[dict[str, Any]]:
        vos = [
            dict(r)
            for r in self.conn.execute("SELECT * FROM variations WHERE contract_id=? ORDER BY id", (contract_id,))
        ]
        for vo in vos:
            vo["lines"] = [
                dict(r)
                for r in self.conn.execute(
                    "SELECT * FROM variation_lines WHERE variation_id=? ORDER BY id", (vo["id"],)
                )
            ]
        return vos

    def get_variation(self, vo_id: int | None) -> dict[str, Any] | None:
        row = self.conn.execute("SELECT * FROM variations WHERE id=?", (vo_id,)).fetchone()
        return dict(row) if row else None

    def apply_variation(self, vo_id: int | None) -> None:
        """Apply an approved VO: new items appear, existing quantities and
        rates change.  Already-certified claims keep their frozen snapshot,
        so history is never recomputed."""
        vo = self.get_variation(vo_id)
        if not vo or vo["applied"] or vo.get("withdrawn"):
            return
        lines = [
            dict(r)
            for r in self.conn.execute("SELECT * FROM variation_lines WHERE variation_id=? ORDER BY id", (vo_id,))
        ]
        value = ZERO
        with self.conn:
            for line in lines:
                qty_delta = Decimal(line["qty_delta"])
                existing = next(
                    (
                        i
                        for i in self.list_items(vo["contract_id"])
                        if identity_key(i["code"]) == identity_key(line["code"])
                    ),
                    None,
                )
                if existing:
                    rate = Decimal(line["rate"]) if line["rate"] is not None else Decimal(existing["rate"])
                    new_qty = Decimal(existing["boq_qty"]) + qty_delta
                    # Revised-value change is new position minus old
                    # position, except a forward rate change keeps the
                    # quantity certified before it at the old rate.
                    certified = (
                        self._certified_qty(vo["contract_id"], existing["code"])
                        if line.get("rate_change_scope") == "from_now"
                        else ZERO
                    )
                    value += variation_line_value(
                        Decimal(existing["boq_qty"]),
                        Decimal(existing["rate"]),
                        qty_delta,
                        Decimal(line["rate"]) if line["rate"] is not None else None,
                        line.get("rate_change_scope") or "",
                        certified,
                    )
                    self.conn.execute(
                        "UPDATE items SET boq_qty=?, rate=? WHERE id=?", (str(new_qty), str(rate), existing["id"])
                    )
                    self.conn.execute(
                        "UPDATE variation_lines SET prev_boq_qty=?, prev_rate=?, certified_qty_before=? WHERE id=?",
                        (existing["boq_qty"], existing["rate"], str(certified), line["id"]),
                    )
                else:
                    rate = Decimal(line["rate"])
                    value += qty_delta * rate
                    self.conn.execute(
                        "INSERT INTO items (contract_id, code, description,"
                        " unit, boq_qty, rate, source, variation_id, orig_boq_qty, orig_rate)"
                        " VALUES (?,?,?,?,?,?,'variation',?,?,?)",
                        (
                            vo["contract_id"],
                            line["code"],
                            line["description"],
                            line["unit"],
                            str(qty_delta),
                            str(rate),
                            vo_id,
                            str(qty_delta),
                            str(rate),
                        ),
                    )
            self.conn.execute("UPDATE variations SET approved=1, applied=1, value=? WHERE id=?", (str(value), vo_id))

    def approve_variation(
        self,
        vo_id: int,
        approval_date: str,
        approval_ref: str,
        confirm_sanity: bool = False,
        vo_resolution: str | None = None,
    ) -> None:
        vo = self.get_variation(vo_id)
        if not vo:
            raise ValueError(f"variation order {vo_id} not found")
        if vo["approved"]:
            raise ValueError(
                f"variation order {vo['number']} is already approved "
                f"({vo['approval_date']}, ref {vo['approval_ref']}); "
                "approving again would overwrite that approval "
                "history — correct the date/reference through amend "
                "instead, which records old -> new in the audit"
            )
        if vo.get("withdrawn"):
            raise ValueError(
                "a withdrawn (superseded) variation order stays out of the money; record a new variation order instead"
            )
        if not str(approval_date or "").strip() or not str(approval_ref or "").strip():
            raise ValueError("recording approval needs the approval date and the approval reference")
        too_long = name_too_long("approval_ref", approval_ref)
        if too_long:
            raise ValueError(too_long)
        lines = [
            dict(r)
            for r in self.conn.execute("SELECT * FROM variation_lines WHERE variation_id=? ORDER BY id", (vo_id,))
        ]
        conflicts = self._vo_rate_conflicts(vo["contract_id"], lines)
        if conflicts and vo_resolution == "additional_qty_boq_rate":
            with self.conn:
                for _item, line in conflicts:
                    self.conn.execute("UPDATE variation_lines SET rate=NULL WHERE id=?", (line["id"],))
            lines = [
                dict(r)
                for r in self.conn.execute("SELECT * FROM variation_lines WHERE variation_id=? ORDER BY id", (vo_id,))
            ]
            conflicts = []
        if conflicts and vo_resolution not in RATE_CHANGE_SCOPES:
            stored = {line.get("rate_change_scope") for _item, line in conflicts}
            if stored and stored <= set(RATE_CHANGE_SCOPES.values()):
                vo_resolution = next(name for name, scope in RATE_CHANGE_SCOPES.items() if scope in stored)
            else:
                raise ValueError(self._vo_rate_decision_error(conflicts))
        if not confirm_sanity:
            contract = self.get_contract(vo["contract_id"])
            assert contract is not None
            value = self._variation_lines_value(
                vo["contract_id"], lines, RATE_CHANGE_SCOPES.get(vo_resolution or "", "")
            )
            sanity = self.vo_sanity_error(contract, value, self.revised_contract_value(contract) + value)
            if sanity:
                raise ValueError(sanity)
        with self.conn:
            self.conn.execute(
                "UPDATE variations SET approval_date=?, approval_ref=? WHERE id=?", (approval_date, approval_ref, vo_id)
            )
            if conflicts and vo_resolution in RATE_CHANGE_SCOPES:
                for _item, line in conflicts:
                    self.conn.execute(
                        "UPDATE variation_lines SET rate_change_scope=? WHERE id=?",
                        (RATE_CHANGE_SCOPES[vo_resolution], line["id"]),
                    )
        self.apply_variation(vo_id)

    def revised_contract_value(self, contract: dict[str, Any]) -> Decimal:
        total = Decimal(contract["contract_amount"])
        for vo in self.list_variations(contract["id"]):
            if vo["approved"] and vo["applied"] and not vo.get("withdrawn"):
                total += Decimal(vo["value"])
        return total

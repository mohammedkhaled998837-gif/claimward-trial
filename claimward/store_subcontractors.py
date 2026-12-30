"""SQLite storage: one domain of the store.

Decimals are stored as TEXT so no binary floating point ever touches
money or quantities in the database either.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Mapping
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .domain import from_jsonable
from .money import ZERO
from .store_contracts import identity_key, name_too_long, reason_too_long

if TYPE_CHECKING:
    from .store import Store


def _written_text_errors(
    fields: Mapping[str, Any],
    name_fields: tuple[str, ...] = (),
    text_fields: tuple[str, ...] = (),
) -> list[str]:
    """Every over-limit name/written-text field, named at once: a paste
    accident past the limit is refused with its actual length instead
    of landing in the subcontract record and its history."""
    errors = [e for e in (name_too_long(f, fields.get(f)) for f in name_fields) if e]
    errors += [e for e in (reason_too_long(f, fields.get(f)) for f in text_fields) if e]
    return errors


def _create_subcontract(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    cols = [
        "code",
        "name_ar",
        "name_en",
        "scope_ar",
        "scope_en",
        "currency",
        "due_rule",
        "due_days",
        "retention_pct",
        "retention_release",
        "advance_amount",
        "advance_recovery_pct",
        "rounding_rule",
        "interest_basis",
        "delay_damages",
        "tax_withholding",
        "stated_price",
        "completion_date",
        "defects_end_date",
        "negative_net_rule",
        "tax_pct",
        "delay_damages_amount",
        "overpayment_rule",
    ]
    # Code/names past the name limit are a paste accident, not a
    # subcontractor (name_ar stored at 100418 chars).
    name_errors = _written_text_errors(
        fields,
        name_fields=("code", "name_ar", "name_en"),
        text_fields=("scope_ar", "scope_en"),
    )
    if name_errors:
        raise ValueError("رفض — مقاول الباطن. " + "; ".join(name_errors))
    # Identity ignores case, surrounding spaces, zero-width chars and
    # accent composition: 'SUB358', ' sub358 ' and
    # 'SUB<ZWSP>358' are one subcontract, never three splitting its
    # claims and payments between indistinguishable codes.
    code_key = identity_key(fields["code"])
    existing = next(
        (
            r["code"]
            for r in self.conn.execute("SELECT code FROM subcontracts WHERE contract_id=?", (contract_id,))
            if identity_key(r["code"]) == code_key
        ),
        None,
    )
    if existing is not None:
        raise ValueError(
            f"رفض — مقاول الباطن: كود الباطن {fields['code']} هو نفس الباطن الموجود {existing} في العقد ده (حالة الحروف والمسافات وحروف العرض الصفري ما تعملش باطن جديد) ومفيش حاجة اتحفظت. subcontract code {fields['code']} is the same as existing "
            f"subcontract {existing} on this contract (letter case, "
            "spaces and zero-width characters do not make a new "
            "subcontract); nothing was saved"
        )
    with self.conn:
        cur = self.conn.execute(
            f"INSERT INTO subcontracts (contract_id,{','.join(cols)}) VALUES (?,{','.join('?' * len(cols))})",
            [contract_id] + ["" if fields.get(c) is None else str(fields[c]) for c in cols],
        )
    return cur.lastrowid


def _list_subcontracts(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute("SELECT * FROM subcontracts WHERE contract_id=? ORDER BY code", (contract_id,))
    ]


def _get_subcontract(self: Store, sub_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM subcontracts WHERE id=?", (sub_id,)).fetchone()
    return dict(row) if row else None


def _add_sub_item(self: Store, sub_id: int, fields: dict[str, Any]) -> int | None:
    text_errors = _written_text_errors(
        fields,
        name_fields=("code", "unit", "main_item_code"),
        text_fields=("description_ar", "description_en"),
    )
    if text_errors:
        raise ValueError("رفض — مقاول الباطن: نص عدّى حد الطول. " + "; ".join(text_errors))
    code_key = identity_key(fields["code"])
    existing = next(
        (
            r["code"]
            for r in self.conn.execute("SELECT code FROM sub_items WHERE subcontract_id=?", (sub_id,))
            if identity_key(r["code"]) == code_key
        ),
        None,
    )
    if existing is not None:
        raise ValueError(
            f"رفض — مقاول الباطن: بند الباطن {fields['code']} هو نفس البند الموجود {existing} في الباطن ده (حالة الحروف والمسافات وحروف العرض الصفري ما تعملش بند جديد) ومفيش حاجة اتحفظت. subcontract item {fields['code']} is the same as existing "
            f"item {existing} on this subcontract (letter case, spaces "
            "and zero-width characters do not make a new item); "
            "nothing was saved"
        )
    with self.conn:
        cur = self.conn.execute(
            "INSERT INTO sub_items (subcontract_id, code, description_ar,"
            " description_en, unit, contract_qty, rate, main_item_code)"
            " VALUES (?,?,?,?,?,?,?,?)",
            (
                sub_id,
                fields["code"],
                fields["description_ar"],
                fields["description_en"],
                fields["unit"],
                str(fields["contract_qty"]),
                str(fields["rate"]),
                fields["main_item_code"],
            ),
        )
    return cur.lastrowid


def _list_sub_items(self: Store, sub_id: int) -> list[dict[str, Any]]:
    return [
        dict(r) for r in self.conn.execute("SELECT * FROM sub_items WHERE subcontract_id=? ORDER BY code", (sub_id,))
    ]


def _create_sub_claim(self: Store, sub_id: int, period_from: str, period_to: str) -> int | None:
    overlap = self.conn.execute(
        "SELECT number FROM sub_claims WHERE subcontract_id=? AND "
        "status NOT IN ('superseded','cancelled') AND period_from<=? "
        "AND period_to>=?",
        (sub_id, period_to, period_from),
    ).fetchone()
    if overlap:
        raise ValueError(
            f"رفض — مقاول الباطن: الفترة بتتداخل مع مستخلص باطن {overlap['number']} ومفيش حاجة اتحفظت. period overlaps sub-claim {overlap['number']}; nothing saved"
        )
    sub = self.get_subcontract(sub_id)
    assert sub is not None
    number = sub["next_claim_number"]
    with self.conn:
        cur = self.conn.execute(
            "INSERT INTO sub_claims (subcontract_id, number, period_from, period_to) VALUES (?,?,?,?)",
            (sub_id, number, period_from, period_to),
        )
        self.conn.execute("UPDATE subcontracts SET next_claim_number=? WHERE id=?", (number + 1, sub_id))
    return cur.lastrowid


def _set_sub_claim_delay_damages(self: Store, claim_id: int, amount: Decimal) -> None:
    with self.conn:
        self.conn.execute(
            "UPDATE sub_claims SET delay_damages_amount=?, legacy_delay_damages_amount='' WHERE id=?",
            (str(amount), claim_id),
        )


def _get_sub_claim(self: Store, claim_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM sub_claims WHERE id=?", (claim_id,)).fetchone()
    return dict(row) if row else None


def _list_sub_claims(self: Store, sub_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM sub_claims WHERE subcontract_id=? ORDER BY number, version", (sub_id,)
        )
    ]


def _set_sub_quantities(self: Store, claim_id: int, quantities: Mapping[int, tuple[Decimal, str]]) -> None:
    sheet_errors = [e for e in (name_too_long("sheet reference", sheet) for _qty, sheet in quantities.values()) if e]
    if sheet_errors:
        raise ValueError("رفض — مقاول الباطن. " + "; ".join(sheet_errors))
    with self.conn:
        for item_id, (qty, sheet) in quantities.items():
            self.conn.execute(
                "INSERT INTO sub_claim_lines (sub_claim_id, sub_item_id,"
                " measured_qty, sheet_ref) VALUES (?,?,?,?) "
                "ON CONFLICT(sub_claim_id, sub_item_id) DO UPDATE SET "
                "measured_qty=excluded.measured_qty,"
                " sheet_ref=excluded.sheet_ref",
                (claim_id, item_id, str(qty), sheet),
            )


def _sub_claim_lines(self: Store, claim_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT l.*, i.code, i.rate, i.main_item_code, i.unit,"
            " i.description_en FROM sub_claim_lines l"
            " JOIN sub_items i ON i.id=l.sub_item_id"
            " WHERE l.sub_claim_id=? ORDER BY i.code",
            (claim_id,),
        )
    ]


def _add_sub_deduction(self: Store, claim_id: int, fields: dict[str, Any]) -> int | None:
    text_errors = _written_text_errors(
        fields,
        name_fields=("reference",),
        text_fields=("remedial_action", "duplicate_note"),
    )
    reason_error = reason_too_long("deduction reason", fields.get("reason"))
    if reason_error:
        text_errors.append(reason_error)
    if text_errors:
        raise ValueError("رفض — مقاول الباطن: نص عدّى حد الطول. " + "; ".join(text_errors))
    claim = self.get_sub_claim(claim_id)
    assert claim is not None
    for other in self.list_sub_claims(claim["subcontract_id"]):
        if other["status"] in ("superseded", "cancelled"):
            continue
        for existing in self.list_sub_deductions(other["id"]):
            if existing.get("withdrawn_reason"):
                continue
            if identity_key(existing["reference"]) == identity_key(fields["reference"]):
                raise ValueError(
                    f"رفض — مقاول الباطن: المرجع {existing['reference']} مسجل قبل كده في مستخلص باطن {other['number']} في الباطن ده؛ تسجيله تاني هيخصم مرتين. reference {existing['reference']} already recorded "
                    f"on sub-claim {other['number']} of this subcontract; "
                    "recording it again would deduct twice"
                )
            if (
                other["id"] == claim_id
                and existing["kind"] == fields["kind"]
                and existing["item_code"] == fields["item_code"]
                and Decimal(existing["qty"]) == Decimal(str(fields["qty"]))
                and Decimal(existing["amount"]) == Decimal(str(fields["amount"]))
                and identity_key(existing["reason"]) == identity_key(fields["reason"])
            ):
                raise ValueError(
                    "رفض — مقاول الباطن: خصم مطابق مسجل قبل كده في مستخلص الباطن ده؛ تسجيله تاني هيخصم مرتين. identical deduction already recorded on this sub-claim; recording it again would deduct twice"
                )
            if (
                other["id"] == claim_id
                and existing["kind"] == fields["kind"]
                and existing["item_code"] == fields["item_code"]
                and Decimal(existing["amount"]) == Decimal(str(fields["amount"]))
                and not (fields.get("duplicate_confirmed") and str(fields.get("duplicate_note") or "").strip())
            ):
                raise ValueError(
                    f"رفض — مقاول الباطن: الخصم {existing['reference']} ({existing['reason']}، إشعار {existing['notice_date']}، {existing['amount']}) بيخصم المبلغ ده قبل كده في مستخلص الباطن ده؛ تسجيله تاني بيخصم مرتين وأكّد صراحة بملاحظة مستند مختلف لو هو مستند تاني فعلًا. deduction {existing['reference']} ({existing['reason']}, "
                    f"notice {existing['notice_date']}, "
                    f"{existing['amount']}) already deducts this amount "
                    "on this sub-claim; recording it again deducts twice. "
                    "Confirm explicitly with a distinct-document note "
                    "if it is genuinely a second document"
                )
    with self.conn:
        cur = self.conn.execute(
            "INSERT INTO sub_deductions (sub_claim_id, kind, item_code,"
            " qty, amount, reason, notice_date, remedial_action, reference,"
            " duplicate_confirmed, duplicate_note)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (
                claim_id,
                fields["kind"],
                fields["item_code"],
                str(fields["qty"]),
                str(fields["amount"]),
                fields["reason"],
                fields["notice_date"],
                fields["remedial_action"],
                fields["reference"],
                1 if fields.get("duplicate_confirmed") else 0,
                str(fields.get("duplicate_note") or ""),
            ),
        )
    return cur.lastrowid


def _list_sub_deductions(self: Store, claim_id: int) -> list[dict[str, Any]]:
    return [
        dict(r) for r in self.conn.execute("SELECT * FROM sub_deductions WHERE sub_claim_id=? ORDER BY id", (claim_id,))
    ]


def _delete_sub_deduction(self: Store, deduction_id: int, reason: str = "") -> None:
    too_long = reason_too_long("deduction withdrawal reason", str(reason or "").strip())
    if too_long:
        raise ValueError(too_long)
    if not str(reason or "").strip():
        raise ValueError("رفض — مقاول الباطن: سحب خصم محتاج سبب مكتوب. withdrawing a deduction needs a written reason")
    with self.conn:
        self.conn.execute(
            "UPDATE sub_deductions SET withdrawn_reason=? WHERE id=?", (str(reason).strip(), deduction_id)
        )


def _set_sub_claim_status(self: Store, claim_id: int, status: str, **fields: Any) -> None:
    sets = ["status=?"]
    values: list[Any] = [status]
    for key, value in fields.items():
        sets.append(f"{key}=?")
        values.append(value)
    values.append(claim_id)
    with self.conn:
        self.conn.execute(f"UPDATE sub_claims SET {','.join(sets)} WHERE id=?", values)


def _add_sub_payment(self: Store, claim_id: int, amount: Decimal, paid_date: str, reference: str) -> int | None:
    too_long = name_too_long("payment reference", (reference or "").strip())
    if too_long:
        raise ValueError(too_long)
    with self.immediate():
        claim = self.get_sub_claim(claim_id)
        assert claim is not None
        for other in self.list_sub_claims(claim["subcontract_id"]):
            if other["status"] == "superseded":
                continue
            for existing in self.list_sub_payments(other["id"]):
                # Reference identity ignores case, spaces, zero-width
                # characters and accent form: SPAY394,
                # spay394 and SPAY<ZWSP>394 are one payment.
                if identity_key(existing["reference"]) == identity_key(reference) and not existing["reversed"]:
                    raise ValueError(
                        f"رفض — مقاول الباطن: مرجع الدفعة {existing['reference']} مسجل قبل كده في مستخلص باطن {other['number']}؛ تسجيله تاني هيدفع مرتين. payment reference {existing['reference']} "
                        "already recorded on "
                        f"sub-claim {other['number']}; recording it again "
                        "would pay twice"
                    )
        reversed_row = next(
            (
                {"id": r["id"]}
                for r in self.list_sub_payments(claim_id)
                if r["reversed"] and identity_key(r["reference"]) == identity_key(reference)
            ),
            None,
        )
        if reversed_row:
            with self.conn:
                cur = self.conn.execute(
                    "INSERT INTO sub_payments (sub_claim_id, amount, paid_date,"
                    " reference, replaces_payment_id) VALUES (?,?,?,?,?)",
                    (claim_id, str(amount), paid_date, reference, reversed_row["id"]),
                )
            return cur.lastrowid
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO sub_payments (sub_claim_id, amount, paid_date, reference) VALUES (?,?,?,?)",
                (claim_id, str(amount), paid_date, reference),
            )
        return cur.lastrowid


def _list_sub_payments(self: Store, claim_id: int) -> list[dict[str, Any]]:
    return [
        dict(r) for r in self.conn.execute("SELECT * FROM sub_payments WHERE sub_claim_id=? ORDER BY id", (claim_id,))
    ]


def _reverse_sub_payment(self: Store, payment_id: int, reason: str) -> None:
    too_long = reason_too_long("payment reversal reason", str(reason or "").strip())
    if too_long:
        raise ValueError(too_long)
    with self.conn:
        self.conn.execute("UPDATE sub_payments SET reversed=1, reverse_reason=? WHERE id=?", (reason, payment_id))


def _sub_previous(self: Store, sub_id: int, before_number: int) -> dict[str, Decimal]:
    previous = {
        "retention_held_cum": ZERO,
        "advance_recovered_cum": ZERO,
        "carried_forward_cum": ZERO,
        "certified_gross_cum": ZERO,
        "overpaid_cum": ZERO,
    }
    overpaid = ZERO
    offsets = ZERO
    for claim in self.list_sub_claims(sub_id):
        if claim["status"] == "certified" and claim["number"] < before_number:
            summary = from_jsonable(json.loads(claim["snapshot_json"]))["summary"]
            paid = sum(
                (Decimal(pay["amount"]) for pay in self.list_sub_payments(claim["id"]) if not pay["reversed"]), ZERO
            )
            overpaid += max(ZERO, paid - Decimal(summary["net_payable"]))
            offsets += Decimal(summary.get("overpayment_offset") or ZERO)
    previous["overpaid_cum"] = max(ZERO, overpaid - offsets)
    for claim in self.list_sub_claims(sub_id):
        if claim["status"] == "certified" and claim["number"] < before_number:
            summary = from_jsonable(json.loads(claim["snapshot_json"]))["summary"]
            previous = {
                "retention_held_cum": Decimal(summary["retention_held_cum"]),
                "advance_recovered_cum": Decimal(summary["advance_recovered_cum"]),
                "carried_forward_cum": Decimal(summary["carried_forward_cum"]),
                "certified_gross_cum": Decimal(summary["certified_gross_cum"]),
                "overpaid_cum": previous["overpaid_cum"],
            }
    return previous


def _delete_subcontract(self: Store, sub_id: int) -> None:
    with self.conn:
        self.conn.execute("DELETE FROM sub_items WHERE subcontract_id=?", (sub_id,))
        self.conn.execute("DELETE FROM subcontracts WHERE id=?", (sub_id,))


def _delete_sub_item(self: Store, sub_id: int, item_id: int) -> None:
    with self.conn:
        self.conn.execute("DELETE FROM sub_items WHERE id=? AND subcontract_id=?", (item_id, sub_id))


def _supersede_sub_claim(self: Store, claim_id: int, reason: str) -> int | None:
    """Corrected version of a certified sub-claim, in one transaction.

    Lines and deductions copy over; payments already made follow the
    corrected version so they never vanish or become payable twice.
    Returns the new claim id, or None if it was already superseded.
    """
    too_long = reason_too_long("correction reason", str(reason or "").strip())
    if too_long:
        raise ValueError(too_long)
    claim = self.get_sub_claim(claim_id)
    try:
        with self.immediate():
            fresh = self.get_sub_claim(claim_id)
            if not fresh or fresh["status"] != "certified":
                return None
            assert claim is not None
            # Same claim month corrected: its written penalty follows;
            # old certified snapshots carry it there.  A certified
            # claim with no snapshot recorded no penalty in one, so
            # the corrected version starts from the claim's own
            # amount (zero when none was written), never a guess.
            delay_damages = Decimal(claim.get("delay_damages_amount") or ZERO)
            if not delay_damages and claim.get("snapshot_json"):
                summary = from_jsonable(json.loads(claim["snapshot_json"])).get("summary") or {}
                delay_damages = Decimal(summary.get("delay_damages") or ZERO)
            cur = self.conn.execute(
                "INSERT INTO sub_claims (subcontract_id, number, version,"
                " supersedes_id, period_from, period_to, delay_damages_amount)"
                " VALUES (?,?,?,?,?,?,?)",
                (
                    claim["subcontract_id"],
                    claim["number"],
                    claim["version"] + 1,
                    claim_id,
                    claim["period_from"],
                    claim["period_to"],
                    str(delay_damages),
                ),
            )
            new_id = cur.lastrowid
            for line in self.sub_claim_lines(claim_id):
                self.conn.execute(
                    "INSERT INTO sub_claim_lines (sub_claim_id, sub_item_id, measured_qty, sheet_ref) VALUES (?,?,?,?)",
                    (new_id, line["sub_item_id"], line["measured_qty"], line["sheet_ref"]),
                )
            for ded in self.list_sub_deductions(claim_id):
                self.conn.execute(
                    "INSERT INTO sub_deductions (sub_claim_id, kind,"
                    " item_code, qty, amount, reason, notice_date,"
                    " remedial_action, reference) VALUES (?,?,?,?,?,?,?,?,?)",
                    (
                        new_id,
                        ded["kind"],
                        ded["item_code"],
                        ded["qty"],
                        ded["amount"],
                        ded["reason"],
                        ded["notice_date"],
                        ded["remedial_action"],
                        ded["reference"],
                    ),
                )
            self.conn.execute(
                "UPDATE sub_payments SET sub_claim_id=? WHERE sub_claim_id=?",
                (new_id, claim_id),
            )
            self.conn.execute("UPDATE sub_claims SET correction_reason=? WHERE id=?", (reason, new_id))
            self.conn.execute("UPDATE sub_claims SET status='superseded' WHERE id=?", (claim_id,))
    except sqlite3.IntegrityError:
        return None
    return new_id

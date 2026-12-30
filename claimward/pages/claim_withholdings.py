"""Withholding lines on a claim (GCC 44.7-44.9): record, withdraw
before certification, release in a later claim, undo a release."""

from __future__ import annotations

from .. import importing
from ..domain import WITHHOLDING_KINDS
from ..money import fmt, parse_optional_decimal
from .common import Form, PageHost, Response, Row, _first, error_page, esc, redirect


def obligation_label(row: Row) -> str:
    kind = str(row["obligation_kind"])
    label = WITHHOLDING_KINDS.get(kind) or kind
    name = (row.get("obligation_name") or "").strip()
    return f"{label}: {name}" if name else label


class ClaimWithholdingsMixin(PageHost):
    def add_withholding(self, claim_id: int, form: Form) -> Response:
        claim = self.store.get_claim(claim_id)
        if not claim or claim["status"] != "submitted":
            return error_page(
                [
                    "حجز مبلغ يتسجل على مستخلص مقدّم ولسه ما اعتمدش — "
                    "withholding is recorded on a submitted, "
                    "uncertified claim"
                ],
                f"/claims/{claim_id}",
            )
        errors: list[str] = []
        try:
            amount = parse_optional_decimal(_first(form, "amount"), "withholding amount")
        except ValueError as exc:
            errors.append(str(exc))
            amount = None
        if amount is None and not errors:
            errors.append(
                "مبلغ الحجز لازم يتكتب — withholding amount is "
                "required; the assessed amount is entered, never "
                "defaulted"
            )
        kind = _first(form, "obligation_kind").strip()
        name = _first(form, "obligation_name").strip()
        reason = _first(form, "reason").strip()
        condition = _first(form, "release_condition").strip()
        if kind not in WITHHOLDING_KINDS:
            errors.append(
                "نوع الالتزام لازم يختار صراحة — choose the "
                "obligation kind (GCC 44.7, 44.8, 44.9 or a named "
                "other); nothing is preselected"
            )
        if kind == "other" and not name:
            errors.append(
                "الالتزام الآخر لازم يتسمى — a withholding under 'other' must name the obligation it is held for"
            )
        if not reason:
            errors.append("سبب الحجز لازم يتكتب — a withholding needs a written reason")
        if not condition:
            errors.append(
                "شرط الإفراج لازم يتكتب — a withholding needs its "
                "release condition: what must be performed for the "
                "money to come back"
            )
        if errors:
            return error_page(errors, f"/claims/{claim_id}")
        try:
            self.store.add_withholding(claim_id, amount, kind, name, reason, condition)
        except ValueError as exc:
            return error_page([str(exc)], f"/claims/{claim_id}")
        self.store.audit(
            claim["contract_id"],
            "withholding_recorded",
            f"claim {claim['number']}: {amount} held for {kind}"
            f"{' (' + name + ')' if name else ''} — {reason}; "
            f"release when: {condition}",
        )
        return redirect(f"/claims/{claim_id}?saved=1")

    def withdraw_withholding(self, claim_id: int, withholding_id: int) -> Response:
        claim = self.store.get_claim(claim_id)
        row = self.store.get_withholding(withholding_id)
        try:
            self.store.withdraw_withholding(claim_id, withholding_id)
        except ValueError as exc:
            return error_page([str(exc)], f"/claims/{claim_id}")
        self.store.audit(
            claim["contract_id"],
            "withholding_withdrawn",
            f"claim {claim['number']}: withholding {row['amount']} "
            f"for {row['obligation_kind']} withdrawn before "
            f"certification — {row['reason']}",
        )
        return redirect(f"/claims/{claim_id}?saved=1")

    def release_withholding(self, claim_id: int, withholding_id: int, form: Form) -> Response:
        claim = self.store.get_claim(claim_id)
        row = self.store.get_withholding(withholding_id)
        note = _first(form, "release_note").strip()
        release_date = _first(form, "release_date").strip()
        errors: list[str] = []
        if not note:
            errors.append(
                "فعل الإفراج لازم يتسمى — a release needs the named "
                "act: what was performed, with its evidence reference"
            )
        if not release_date:
            errors.append("تاريخ الإفراج المسجل مطلوب — release_date is required")
        else:
            try:
                release_date = importing.parse_date(release_date, "release date")
            except ValueError as exc:
                errors.append(str(exc))
        if errors:
            return error_page(errors, f"/claims/{claim_id}")
        try:
            self.store.release_withholding(claim_id, withholding_id, note, release_date)
        except ValueError as exc:
            return error_page([str(exc)], f"/claims/{claim_id}")
        self.store.audit(
            claim["contract_id"],
            "withholding_released",
            f"claim {claim['number']}: withholding {row['amount']} "
            f"held from claim {row['claim_number']} released "
            f"{release_date} — {note}",
        )
        return redirect(f"/claims/{claim_id}?saved=1")

    def undo_release_withholding(self, claim_id: int, withholding_id: int) -> Response:
        claim = self.store.get_claim(claim_id)
        row = self.store.get_withholding(withholding_id)
        try:
            self.store.undo_release_withholding(claim_id, withholding_id)
        except ValueError as exc:
            return error_page([str(exc)], f"/claims/{claim_id}")
        self.store.audit(
            claim["contract_id"],
            "withholding_release_undone",
            f"claim {claim['number']}: release of withholding "
            f"{row['amount']} held from claim {row['claim_number']} "
            f"undone before certification (was: {row['release_note']})",
        )
        return redirect(f"/claims/{claim_id}?saved=1")

    def _withholdings_block(self, claim: Row, rows: list[Row], frozen_view: bool) -> str:
        claim_id = claim["id"]
        if not rows:
            return "<p>مفيش مبالغ محجوزة على المستخلص ده — no withholding on this claim.</p>"
        body = []
        for w in rows:
            status_text = {
                "held": "محتجَز — held",
                "released": (
                    f"أُفرج عنه في مستخلص {w.get('released_claim_number')} "
                    f"بتاريخ {esc(w.get('release_date'))}: {esc(w.get('release_note'))} — released"
                ),
                "withdrawn": "اتلغى قبل الاعتماد — withdrawn before certification",
            }.get(w["status"], w["status"])
            action = "<td></td>"
            if not frozen_view and claim["status"] == "submitted" and w.get("id"):
                if w["status"] == "held" and w["claim_number"] == claim["number"]:
                    action = (
                        f"<td class='noprint'><form method='post' "
                        f"action='/claims/{claim_id}/withholdings/{w['id']}/withdraw'>"
                        f"<button class='secondary' type='submit'>"
                        f"إلغاء الحجز قبل الاعتماد — Withdraw</button></form></td>"
                    )
                elif w["status"] == "released" and w.get("released_claim_number") == claim["number"]:
                    action = (
                        f"<td class='noprint'><form method='post' "
                        f"action='/claims/{claim_id}/withholdings/{w['id']}/undo-release'>"
                        f"<button class='secondary' type='submit'>"
                        f"إلغاء الإفراج قبل الاعتماد — Undo release</button></form></td>"
                    )
            body.append(
                f"<tr><td>مستخلص {w['claim_number']}</td>"
                f"<td class='num'>{fmt(w['amount'])}</td>"
                f"<td>{esc(obligation_label(w))}</td>"
                f"<td>{esc(w['reason'])}</td>"
                f"<td>{esc(w['release_condition'])}</td>"
                f"<td>{status_text}</td>{action}</tr>"
            )
        return (
            "<table><tr><th>محجوز من مستخلص</th><th>المبلغ</th>"
            "<th>الالتزام Obligation</th><th>السبب Reason</th>"
            "<th>شرط الإفراج Release condition</th><th>الحالة</th></tr>" + "".join(body) + "</table>"
        )

    def _withholding_actions(self, claim: Row) -> str:
        """Record/release forms on a submitted claim; nothing preselected."""
        if claim["status"] != "submitted":
            return ""
        claim_id = claim["id"]
        options = "<option value=''>— اختر نوع الالتزام — choose the obligation —</option>" + "".join(
            f"<option value='{esc(kind)}'>{esc(label)}</option>" for kind, label in WITHHOLDING_KINDS.items()
        )
        held_earlier = [
            w
            for w in self.store.list_withholdings(claim["contract_id"])
            if w["status"] == "held" and w["claim_number"] < claim["number"]
        ]
        release_forms = "".join(
            f"""
<form method='post' action='/claims/{claim_id}/withholdings/{w["id"]}/release'
 style='margin-top:1rem'>
<p>حجز <span class='num'>{fmt(w["amount"])}</span> من مستخلص
{w["claim_number"]} — {esc(obligation_label(w))}: {esc(w["reason"])}.
شرط الإفراج: {esc(w["release_condition"])}</p>
<div class='grid'>
<div><label>فعل الإفراج ومرجع دليله — Release act and evidence *</label>
<input name='release_note' required
 placeholder='مثال: التزام ES اتنفذ واتفتش، مرجع التفتيش'></div>
<div><label>تاريخ الإفراج المسجل — Release date *</label>
<input name='release_date' required placeholder='YYYY-MM-DD أو DD/MM/YYYY'></div>
</div>
<button class='secondary' type='submit'>الإفراج عن الحجز في المستخلص ده —
Release this withholding in this claim</button>
</form>"""
            for w in held_earlier
        )
        return f"""
<div class='card noprint'><h2>حجز مبلغ لالتزام غير منفذ — Withholding (GCC 44.7–44.9)</h2>
<p><small>المبلغ المقدّر بيتحجز من صافي المستخلص ده ويفضل محتجَزًا
ومتتبعًا لحد ما الالتزام يتنفذ، فيُفرج عنه بفعل مسمى في مستخلص
لاحق — مش خصم نهائي. The assessed amount is held from this
certificate and tracked until the obligation is performed, then
released by a named act in a later claim.</small></p>
<form method='post' action='/claims/{claim_id}/withholdings'>
<div class='grid'>
<div><label>مبلغ الحجز — Withholding amount *</label>
<input name='amount' required inputmode='decimal'></div>
<div><label>نوع الالتزام — Obligation kind *</label>
<select name='obligation_kind' required>{options}</select></div>
<div><label>اسم الالتزام الآخر — Named other obligation</label>
<input name='obligation_name'
 placeholder='مطلوب لو النوع «آخر» — required for other'></div>
<div><label>سبب الحجز مكتوب — Reason *</label>
<input name='reason' required></div>
<div><label>شرط الإفراج — Release condition *</label>
<input name='release_condition' required
 placeholder='إيه اللي لازم يتنفذ عشان المبلغ يرجع؟'></div>
</div>
<button class='secondary' type='submit'>تسجيل الحجز — Record withholding</button>
</form>{release_forms}</div>"""

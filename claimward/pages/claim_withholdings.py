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
                ["withholding is recorded on a submitted, uncertified claim"],
                f"/claims/{claim_id}",
            )
        errors: list[str] = []
        try:
            amount = parse_optional_decimal(_first(form, "amount"), "withholding amount")
        except ValueError as exc:
            errors.append(str(exc))
            amount = None
        if amount is None and not errors:
            errors.append("withholding amount is required; the assessed amount is entered, never defaulted")
        kind = _first(form, "obligation_kind").strip()
        name = _first(form, "obligation_name").strip()
        reason = _first(form, "reason").strip()
        condition = _first(form, "release_condition").strip()
        if kind not in WITHHOLDING_KINDS:
            errors.append("choose the obligation kind (GCC 44.7, 44.8, 44.9 or a named other); nothing is preselected")
        if kind == "other" and not name:
            errors.append("a withholding under 'other' must name the obligation it is held for")
        if not reason:
            errors.append("a withholding needs a written reason")
        if not condition:
            errors.append(
                "a withholding needs its release condition: what must be performed for the money to come back"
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
            errors.append("a release needs the named act: what was performed, with its evidence reference")
        if not release_date:
            errors.append("release_date is required")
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
            return "<p>no withholding on this claim.</p>"
        body = []
        for w in rows:
            status_text = {
                "held": "held",
                "released": (
                    f"released in claim {w.get('released_claim_number')} "
                    f"on {esc(w.get('release_date'))}: {esc(w.get('release_note'))}"
                ),
                "withdrawn": "withdrawn before certification",
            }.get(w["status"], w["status"])
            action = "<td></td>"
            if not frozen_view and claim["status"] == "submitted" and w.get("id"):
                if w["status"] == "held" and w["claim_number"] == claim["number"]:
                    action = (
                        f"<td class='noprint'><form method='post' "
                        f"action='/claims/{claim_id}/withholdings/{w['id']}/withdraw'>"
                        f"<button class='secondary' type='submit'>"
                        f"Withdraw</button></form></td>"
                    )
                elif w["status"] == "released" and w.get("released_claim_number") == claim["number"]:
                    action = (
                        f"<td class='noprint'><form method='post' "
                        f"action='/claims/{claim_id}/withholdings/{w['id']}/undo-release'>"
                        f"<button class='secondary' type='submit'>"
                        f"Undo release</button></form></td>"
                    )
            body.append(
                f"<tr><td>Claim {w['claim_number']}</td>"
                f"<td class='num'>{fmt(w['amount'])}</td>"
                f"<td>{esc(obligation_label(w))}</td>"
                f"<td>{esc(w['reason'])}</td>"
                f"<td>{esc(w['release_condition'])}</td>"
                f"<td>{status_text}</td>{action}</tr>"
            )
        return (
            "<table><tr><th>Withheld from claim</th><th>Amount</th>"
            "<th>Obligation</th><th>Reason</th>"
            "<th>Release condition</th><th>Status</th></tr>" + "".join(body) + "</table>"
        )

    def _withholding_actions(self, claim: Row) -> str:
        """Record/release forms on a submitted claim; nothing preselected."""
        if claim["status"] != "submitted":
            return ""
        claim_id = claim["id"]
        options = "<option value=''>— choose the obligation —</option>" + "".join(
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
<p>Withholding <span class='num'>{fmt(w["amount"])}</span> from claim
{w["claim_number"]} — {esc(obligation_label(w))}: {esc(w["reason"])}.
Release condition: {esc(w["release_condition"])}</p>
<div class='grid'>
<div><label>Release act and evidence *</label>
<input name='release_note' required
 placeholder='e.g. ES obligation performed and inspected, inspection reference'></div>
<div><label>Release date *</label>
<input name='release_date' required placeholder='YYYY-MM-DD or DD/MM/YYYY'></div>
</div>
<button class='secondary' type='submit'>Release this withholding in this claim</button>
</form>"""
            for w in held_earlier
        )
        return f"""
<div class='card noprint'><h2>Withholding (GCC 44.7–44.9)</h2>
<p><small>The assessed amount is held from this
certificate and tracked until the obligation is performed, then
released by a named act in a later claim.</small></p>
<form method='post' action='/claims/{claim_id}/withholdings'>
<div class='grid'>
<div><label>Withholding amount *</label>
<input name='amount' required inputmode='decimal'></div>
<div><label>Obligation kind *</label>
<select name='obligation_kind' required>{options}</select></div>
<div><label>Named other obligation</label>
<input name='obligation_name'
 placeholder='required for other'></div>
<div><label>Reason *</label>
<input name='reason' required></div>
<div><label>Release condition *</label>
<input name='release_condition' required
 placeholder='What must be performed for the money to come back?'></div>
</div>
<button class='secondary' type='submit'>Record withholding</button>
</form>{release_forms}</div>"""

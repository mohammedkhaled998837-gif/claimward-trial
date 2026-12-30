"""Mobilization approval & C-ESMP review page (SPD GCC 16.2)."""

from __future__ import annotations

from datetime import date
from typing import Any

from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page

_FIELDS = ("reference", "kind", "submitted_date", "description")
_KIND_LABELS = {
    "mobilization": "mobilization measures",
    "additional_msip": "additional MSIP",
    "cesmp_update": "C-ESMP review update",
}


class MobilizationMixin(PageHost):
    def mobilization_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, as_of_raw, error = open_register_page(self.store, contract_id, query, "mobilization")
        if error is not None:
            return error
        rows = self.store.list_mobilization_submissions(contract_id)
        counts = self.store.mobilization_counts(contract_id, as_of)
        due = self.store.cesmp_review_due(contract_id)
        if due is None:
            review = "next C-ESMP review not computed (no approved C-ESMP update recorded)"
        elif as_of is not None and due < as_of:
            review = (
                f"next C-ESMP review due {due.isoformat()} —"
                f" {(as_of - due).days} day(s) overdue as of {as_of.isoformat()}"
            )
        elif as_of is not None:
            review = f"next C-ESMP review due {due.isoformat()} as of {as_of.isoformat()}"
        else:
            review = f"next C-ESMP review due {due.isoformat()} (choose an as-of date to judge it)"
        blocks = [self._submission_block(r, as_of) for r in rows]
        kind_options = "".join(
            f"<option value='{value}'>{esc(label)}</option>" for value, label in _KIND_LABELS.items()
        )
        body = f"""
<h1>Mobilization approval &amp; C-ESMP review</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor shall not mobilize to the Site except with
the Project Manager's approval of the proposed measures to
address environmental and social risks, applying at least the
MSIPs and the Code of Conduct from the bid. Any additional
MSIP needed for the ongoing work is submitted for the Project
Manager's approval, and all of them together form the C-ESMP,
which the Contractor reviews periodically, at least every six
months, updates, and submits in its updated form for the
Project Manager's approval (GCC 16.2).
Source: SPD Small Works Sep 2025 GCC 16.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
Kind and the Project Manager's decision are explicit choices
— no choice is marked in advance — and a mobilization date
is recorded only on an approved mobilization submission and
not before the approval date; the next review is due six
calendar months from the last standing approval of a C-ESMP
update.</p>
<p>Submissions: standing {counts["standing"]} |
awaiting PM approval {counts["awaiting_approval"]} |
approved {counts["approved"]} | rejected {counts["rejected"]} |
mobilized {counts["mobilized"]} | {review}</p>
<form method='get' action='/contracts/{contract_id}/mobilization'>
<label>As of</label>
<input name='as_of' value='{esc(as_of_raw)}' placeholder='YYYY-MM-DD'>
<button class='secondary'>Show</button></form>
{"".join(blocks) or "<p>no submissions recorded yet.</p>"}
<div class='card'><h2>New submission</h2>
<form method='post' action='/contracts/{contract_id}/mobilization'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Kind *</label>
<select name='kind' required><option value=''>— Choose —</option>
{kind_options}</select></div>
<div><label>Submitted *</label>
<input name='submitted_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Description *</label><input name='description' required></div>
</div><button>Record submission</button></form></div>"""
        return page("Mobilization approval & C-ESMP review", body)

    def _submission_block(self, r: dict[str, Any], as_of: date | None) -> str:
        standing = r["status"] == "standing"
        if r["mobilized_date"]:
            state = f"mobilized {esc(r['mobilized_date'])} after PM approval {esc(r['decision_date'])}"
        elif r["decision"] == "approved":
            state = f"approved by the PM {esc(r['decision_date'])}"
        elif r["decision"] == "rejected":
            state = f"rejected by the PM {esc(r['decision_date'])} — shall not mobilize on it"
        elif as_of is not None:
            waiting = (as_of - date.fromisoformat(r["submitted_date"])).days
            state = f"awaiting PM approval — {waiting} day(s) waiting as of {as_of.isoformat()}"
        else:
            state = "awaiting PM approval (choose an as-of date to count the wait)"
        action = "cancel" if standing else "restore"
        label = "Cancel submission" if standing else "Restore submission"
        return f"""
<div class='card'><h2>{esc(r["reference"])}</h2>
<p>Status: <strong>{"standing" if standing else "cancelled"}</strong><br>
Kind: {esc(_KIND_LABELS.get(r["kind"], r["kind"]))}
| Submitted: {esc(r["submitted_date"])}<br>
Description: {esc(r["description"])}<br>
{state}</p>
<form method='post' action='/mobilization/{r["id"]}/decision'>
<select name='decision' required><option value=''>— Choose —</option>
<option value='approved'>approved</option>
<option value='rejected'>rejected</option></select>
<input name='decision_date' placeholder='Decision YYYY-MM-DD' required>
<button class='secondary'>Record PM decision</button></form>
<form method='post' action='/mobilization/{r["id"]}/withdraw-decision'>
<input name='reason' placeholder='withdrawal reason' required>
<button class='secondary'>Withdraw decision</button></form>
<form method='post' action='/mobilization/{r["id"]}/mobilized'>
<input name='mobilized_date' placeholder='Mobilized YYYY-MM-DD' required>
<button class='secondary'>Record mobilization</button></form>
<form method='post' action='/mobilization/{r["id"]}/withdraw-mobilized'>
<input name='reason' placeholder='withdrawal reason' required>
<button class='secondary'>Withdraw mobilization</button></form>
<form method='post' action='/mobilization/{r["id"]}/correct'>
<input name='description' value='{esc(r["description"])}' required>
<input name='reason' placeholder='correction reason' required>
<button class='secondary'>Correct description</button></form>
<form method='post' action='/mobilization/{r["id"]}/{action}'>
<input name='reason' placeholder='written reason' required>
<button class='secondary'>{label}</button></form>
<p><small>{esc(r["history"])}</small></p></div>"""

    def create_mobilization_submission(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_mobilization_submission(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/mobilization")
        self.store.audit(contract_id, "mobilization_submission", fields["reference"])
        return redirect(f"/contracts/{contract_id}/mobilization")

    def mobilization_action(self, submission_id: int, form: Form, action: str) -> Response:
        row = self.store.get_mobilization_submission(submission_id)
        if not row:
            return error_page(["mobilization submission not found"], status=404)
        try:
            if action == "decision":
                fields = {k: _first(form, k) for k in ("decision", "decision_date")}
                self.store.record_mobilization_decision(submission_id, fields)
            elif action == "withdraw-decision":
                self.store.withdraw_mobilization_decision(submission_id, {"reason": _first(form, "reason")})
            elif action == "mobilized":
                self.store.record_mobilized(submission_id, {"mobilized_date": _first(form, "mobilized_date")})
            elif action == "withdraw-mobilized":
                self.store.withdraw_mobilized(submission_id, {"reason": _first(form, "reason")})
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("description", "reason")}
                self.store.correct_mobilization_submission(submission_id, fields)
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown mobilization action {action}"], status=404)
                self.store.set_mobilization_submission_status(submission_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/mobilization")
        self.store.audit(row["contract_id"], f"mobilization_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/mobilization")

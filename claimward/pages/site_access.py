"""Site access, PM instructions & Bank audit page (GCC 21.1, 22.1-22.3)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..store_site_access import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page

_FIELDS = ENTRY_FIELDS
_KIND_LABELS = {
    "site_access": "site access (GCC 21.1)",
    "pm_instruction": "PM instruction (GCC 22.1)",
    "bank_audit": "Bank inspection & audit (GCC 22.3)",
}
_OUTCOME_LABELS = {
    "access_given": "access given",
    "access_refused": "access refused",
    "instruction_carried_out": "instruction carried out",
    "not_carried_out_unlawful": "not carried out, unlawful",
    "records_provided": "records provided",
    "records_refused": "records refused",
}
_OUTCOMES = {
    "site_access": ("access_given", "access_refused"),
    "pm_instruction": ("instruction_carried_out", "not_carried_out_unlawful"),
    "bank_audit": ("records_provided", "records_refused"),
}


class SiteAccessMixin(PageHost):
    def site_access_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, as_of_raw, error = open_register_page(self.store, contract_id, query, "site-access")
        if error is not None:
            return error
        rows = self.store.list_site_access_events(contract_id)
        counts = self.store.site_access_counts(contract_id, as_of)
        overdue = (
            f"overdue {counts['overdue']} as of {as_of.isoformat()}"
            if as_of is not None
            else "overdue not judged (choose an as-of date)"
        )
        blocks = [self._event_block(r, as_of) for r in rows]
        kind_options = "".join(
            f"<option value='{value}'>{esc(label)}</option>" for value, label in _KIND_LABELS.items()
        )
        body = f"""
<h1>Site access, instructions &amp; audit</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor shall allow the Project Manager and any person
authorized by the Project Manager (including Bank staff, consultants,
stakeholders and third parties) access to the Site and any place where
work is being or is to be carried out, including environmental and
social audit (GCC 21.1). The Contractor shall carry out all Project
Manager instructions that comply with the laws applicable at the Site
(GCC 22.1), keep accurate and systematic accounts and records showing
time and cost changes (GCC 22.2), and allow the Bank or its appointee
to inspect and audit the Site, accounts, records and documents
(GCC 22.3).
Source: SPD Small Works Sep 2025 GCC 21.1, 22.1–22.3
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
Kind and outcome are explicit choices — no option is pre-selected —
and the due date is entered exactly as stated in the request or
instruction.</p>
<p>Events: standing {counts["standing"]} |
completed {counts["completed"]} | awaiting {counts["awaiting"]} |
late {counts["late"]} | {overdue} |
access given {counts["access_given"]} |
instruction carried out {counts["instruction_carried_out"]} |
not carried out (unlawful) {counts["unlawful_not_carried_out"]} |
records provided {counts["records_provided"]} |
refused {counts["refused"]}</p>
<form method='get' action='/contracts/{contract_id}/site-access'>
<label>As of</label>
<input name='as_of' value='{esc(as_of_raw)}' placeholder='YYYY-MM-DD'>
<button class='secondary'>Show</button></form>
{"".join(blocks) or "<p>no events recorded yet.</p>"}
<div class='card'><h2>New event</h2>
<form method='post' action='/contracts/{contract_id}/site-access'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Kind *</label>
<select name='kind' required><option value=''>— Choose —</option>
{kind_options}</select></div>
<div><label>Party *</label><input name='party_name' required></div>
<div><label>Purpose *</label><input name='purpose' required></div>
<div><label>Event date *</label>
<input name='event_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Due date *</label>
<input name='due_date' placeholder='YYYY-MM-DD' required></div>
</div><button>Record event</button></form></div>"""
        return page("Site access, instructions and audit", body)

    def _event_block(self, r: dict[str, Any], as_of: date | None) -> str:
        standing = r["status"] == "standing"
        if r["outcome"]:
            late = (date.fromisoformat(r["completed_date"]) - date.fromisoformat(r["due_date"])).days
            state = f"{esc(_OUTCOME_LABELS.get(r['outcome'], r['outcome']))} {esc(r['completed_date'])}"
            if late > 0:
                state += f" — {late} day(s) late after the due date {esc(r['due_date'])}"
        elif as_of is not None and date.fromisoformat(r["due_date"]) < as_of:
            past = (as_of - date.fromisoformat(r["due_date"])).days
            state = f"awaiting — {past} day(s) overdue as of {as_of.isoformat()}"
        elif as_of is not None:
            state = f"awaiting — due {esc(r['due_date'])} as of {as_of.isoformat()}"
        else:
            state = f"awaiting — due {esc(r['due_date'])} (choose an as-of date to judge it)"
        outcome_options = "".join(
            f"<option value='{value}'>{esc(_OUTCOME_LABELS[value])}</option>" for value in _OUTCOMES[r["kind"]]
        )
        action = "cancel" if standing else "restore"
        label = "Cancel event" if standing else "Restore event"
        return f"""
<div class='card'><h2>{esc(r["reference"])}</h2>
<p>Status: <strong>{"standing" if standing else "cancelled"}</strong><br>
Kind: {esc(_KIND_LABELS.get(r["kind"], r["kind"]))}
| Party: {esc(r["party_name"])}<br>
Purpose: {esc(r["purpose"])}<br>
Event: {esc(r["event_date"])} | Due: {esc(r["due_date"])}<br>
{state}</p>
<form method='post' action='/site-access/{r["id"]}/complete'>
<select name='outcome' required><option value=''>— Choose —</option>
{outcome_options}</select>
<input name='completed_date' placeholder='Completed YYYY-MM-DD' required>
<button class='secondary'>Record completion</button></form>
<form method='post' action='/site-access/{r["id"]}/withdraw-completion'>
<input name='reason' placeholder='withdrawal reason' required>
<button class='secondary'>Withdraw completion</button></form>
<form method='post' action='/site-access/{r["id"]}/correct'>
<input name='party_name' value='{esc(r["party_name"])}' required>
<input name='purpose' value='{esc(r["purpose"])}' required>
<input name='reason' placeholder='correction reason' required>
<button class='secondary'>Correct</button></form>
<form method='post' action='/site-access/{r["id"]}/{action}'>
<input name='reason' placeholder='written reason' required>
<button class='secondary'>{label}</button></form>
<p><small>{esc(r["history"])}</small></p></div>"""

    def create_site_access_event(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_site_access_event(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/site-access")
        self.store.audit(contract_id, "site_access_event", fields["reference"])
        return redirect(f"/contracts/{contract_id}/site-access")

    def site_access_action(self, event_id: int, form: Form, action: str) -> Response:
        row = self.store.get_site_access_event(event_id)
        if not row:
            return error_page(["site access event not found"], status=404)
        try:
            if action == "complete":
                fields = {k: _first(form, k) for k in ("outcome", "completed_date")}
                self.store.complete_site_access_event(event_id, fields)
            elif action == "withdraw-completion":
                self.store.withdraw_site_access_completion(event_id, {"reason": _first(form, "reason")})
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("party_name", "purpose", "reason")}
                self.store.correct_site_access_event(event_id, fields)
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown site access action {action}"], status=404)
                self.store.set_site_access_event_status(event_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/site-access")
        self.store.audit(row["contract_id"], f"site_access_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/site-access")

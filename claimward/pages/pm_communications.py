"""PM decisions, delegation & communications page (GCC 4.1, 5.1, 6.1)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..store_pm_communications import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page

_FIELDS = ENTRY_FIELDS
_KIND_LABELS = {
    "pm_decision": "PM decision (GCC 4.1)",
    "delegation": "delegation (GCC 5.1)",
    "revocation": "revocation of delegation (GCC 5.1)",
    "notice": "notice (GCC 6.1)",
}
_WRITTEN_LABELS = {
    "written": "in writing",
    "not_written": "not in writing",
}
_DECIDED_LABELS = {
    "project_manager": "Project Manager",
    "delegate": "delegate",
}
_PCC_LABELS = {
    "pcc_allows_or_silent": "PCC allows or is silent",
    "pcc_prohibits": "PCC prohibits delegation",
}
_ADJUDICATOR_LABELS = {
    "not_adjudicator": "not the Adjudicator",
    "is_adjudicator": "is the Adjudicator",
}


def _options(labels: dict[str, str]) -> str:
    return "".join(f"<option value='{value}'>{esc(label)}</option>" for value, label in labels.items())


class PmCommunicationsMixin(PageHost):
    def pm_communications_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, as_of_raw, error = open_register_page(self.store, contract_id, query, "pm-communications")
        if error is not None:
            return error
        rows = self.store.list_pm_communications(contract_id)
        counts = self.store.pm_communication_counts(contract_id, as_of)
        awaiting = (
            f"awaiting delivery {counts['awaiting_delivery']}"
            f" (longest {counts['awaiting_days_max']} day(s) as of {as_of.isoformat()})"
            if as_of is not None
            else f"awaiting delivery {counts['awaiting_delivery']} (choose an as-of date to judge the wait)"
        )
        blocks = [self._entry_block(r, as_of) for r in rows]
        body = f"""
<h1>PM decisions, delegation &amp; communications</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Project Manager decides contractual matters between the
Employer and the Contractor on behalf of the Employer, unless
expressly stated otherwise (GCC 4.1). The Project Manager may
delegate any duties or responsibilities to other people — except
the Adjudicator — after notifying the Contractor, and may revoke
any delegation after notifying the Contractor, unless the PCC
provide otherwise (GCC 5.1). Communications referred to in the
conditions are not effective unless they are in writing, and a
notice is not effective until it is delivered (GCC 6.1).
Source: SPD Small Works Sep 2025 GCC 4.1, 5.1, 6.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
Kind, whether it is in writing, who decided, the PCC position and
whether the delegate is the Adjudicator are explicit choices —
no choice is pre-selected. A delegate's decision must name a
delegation that was effective on the day the decision was sent
and has not yet been revoked by a delivered revocation.</p>
<p>Register: standing {counts["standing"]} |
effective {counts["effective"]} | {awaiting} |
not written, not effective {counts["not_written_not_effective"]} |
delegations active {counts["delegations_active"]} |
delegations revoked {counts["delegations_revoked"]} |
decisions by delegate {counts["decisions_by_delegate"]}</p>
<form method='get' action='/contracts/{contract_id}/pm-communications'>
<label>As of</label>
<input name='as_of' value='{esc(as_of_raw)}' placeholder='YYYY-MM-DD'>
<button class='secondary'>Show</button></form>
{"".join(blocks) or "<p>no entries recorded yet.</p>"}
<div class='card'><h2>New entry</h2>
<form method='post' action='/contracts/{contract_id}/pm-communications'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Kind *</label>
<select name='kind' required><option value=''>— Choose —</option>
{_options(_KIND_LABELS)}</select></div>
<div><label>Party *</label><input name='party_name' required></div>
<div><label>Subject *</label><input name='subject' required></div>
<div><label>In writing? *</label>
<select name='written' required><option value=''>— Choose —</option>
{_options(_WRITTEN_LABELS)}</select></div>
<div><label>Sent date *</label>
<input name='sent_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Decided by (decisions only)</label>
<select name='decided_by'><option value=''>— Choose —</option>
{_options(_DECIDED_LABELS)}</select></div>
<div><label>Delegation reference (delegate decisions only)</label>
<input name='delegation_reference'></div>
<div><label>Revokes delegation (revocations only)</label>
<input name='revokes_reference'></div>
<div><label>PCC position (delegations only)</label>
<select name='pcc_position'><option value=''>— Choose —</option>
{_options(_PCC_LABELS)}</select></div>
<div><label>Delegate is the Adjudicator? (delegations only)</label>
<select name='delegate_is_adjudicator'><option value=''>— Choose —</option>
{_options(_ADJUDICATOR_LABELS)}</select></div>
</div><button>Record entry</button></form></div>"""
        return page("PM decisions, delegation and communications", body)

    def _entry_block(self, r: dict[str, Any], as_of: date | None) -> str:
        standing = r["status"] == "standing"
        if r["written"] != "written":
            state = "not written — not effective (GCC 6.1)"
        elif r["delivered_date"]:
            state = f"delivered {esc(r['delivered_date'])} — effective {esc(r['delivered_date'])}"
        elif as_of is not None:
            waiting = (as_of - date.fromisoformat(r["sent_date"])).days
            state = f"awaiting delivery — {waiting} day(s) as of {as_of.isoformat()}"
        else:
            state = "awaiting delivery (choose an as-of date to judge the wait)"
        extra = ""
        if r["kind"] == "pm_decision":
            extra = f"<br>Decided by: {esc(_DECIDED_LABELS.get(r['decided_by'], r['decided_by']))}"
            if r["delegation_reference"]:
                extra += f" | Delegation: {esc(r['delegation_reference'])}"
        elif r["kind"] == "delegation":
            extra = (
                f"<br>PCC: {esc(_PCC_LABELS.get(r['pcc_position'], r['pcc_position']))}"
                f" | {esc(_ADJUDICATOR_LABELS.get(r['delegate_is_adjudicator'], r['delegate_is_adjudicator']))}"
            )
        elif r["kind"] == "revocation":
            extra = f"<br>Revokes: {esc(r['revokes_reference'])}"
        action = "cancel" if standing else "restore"
        label = "Cancel entry" if standing else "Restore entry"
        return f"""
<div class='card'><h2>{esc(r["reference"])}</h2>
<p>Status: <strong>{"standing" if standing else "cancelled"}</strong><br>
Kind: {esc(_KIND_LABELS.get(r["kind"], r["kind"]))}
| Party: {esc(r["party_name"])}<br>
Subject: {esc(r["subject"])}<br>
{esc(_WRITTEN_LABELS.get(r["written"], r["written"]))}
| Sent: {esc(r["sent_date"])}{extra}<br>
{state}</p>
<form method='post' action='/pm-communications/{r["id"]}/deliver'>
<input name='delivered_date' placeholder='Delivered YYYY-MM-DD' required>
<button class='secondary'>Record delivery</button></form>
<form method='post' action='/pm-communications/{r["id"]}/withdraw-delivery'>
<input name='reason' placeholder='withdrawal reason' required>
<button class='secondary'>Withdraw delivery</button></form>
<form method='post' action='/pm-communications/{r["id"]}/correct'>
<input name='party_name' value='{esc(r["party_name"])}' required>
<input name='subject' value='{esc(r["subject"])}' required>
<input name='reason' placeholder='correction reason' required>
<button class='secondary'>Correct</button></form>
<form method='post' action='/pm-communications/{r["id"]}/{action}'>
<input name='reason' placeholder='written reason' required>
<button class='secondary'>{label}</button></form>
<p><small>{esc(r["history"])}</small></p></div>"""

    def create_pm_communication(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_pm_communication(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/pm-communications")
        self.store.audit(contract_id, "pm_communication", fields["reference"])
        return redirect(f"/contracts/{contract_id}/pm-communications")

    def pm_communication_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_pm_communication(entry_id)
        if not row:
            return error_page(["entry not found"], status=404)
        try:
            if action == "deliver":
                self.store.deliver_pm_communication(entry_id, {"delivered_date": _first(form, "delivered_date")})
            elif action == "withdraw-delivery":
                self.store.withdraw_pm_communication_delivery(entry_id, {"reason": _first(form, "reason")})
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("party_name", "subject", "reason")}
                self.store.correct_pm_communication(entry_id, fields)
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown entry action {action}"], status=404)
                self.store.set_pm_communication_status(entry_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/pm-communications")
        self.store.audit(row["contract_id"], f"pm_communication_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/pm-communications")

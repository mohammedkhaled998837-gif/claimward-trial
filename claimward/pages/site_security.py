"""Security of the site page (SPD GCC 29.1)."""

from __future__ import annotations

from datetime import date
from typing import Any

from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page

_FIELDS = ("reference", "kind", "subject", "event_date", "description", "purpose")
_KIND_LABELS = {
    "security_plan": "security management plan",
    "authorized_notice": "authorized-personnel notice",
    "security_personnel": "security personnel",
    "unauthorized_incident": "unauthorized-person incident",
    "use_of_force": "use-of-force incident",
}


class SiteSecurityMixin(PageHost):
    def site_security_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, as_of_raw, error = open_register_page(self.store, contract_id, query, "site-security")
        if error is not None:
            return error
        rows = self.store.list_site_security_records(contract_id)
        counts = self.store.site_security_counts(contract_id, as_of)
        blocks = [self._record_block(r, as_of) for r in rows]
        kind_options = "".join(
            f"<option value='{value}'>{esc(label)}</option>" for value, label in _KIND_LABELS.items()
        )
        body = f"""
<h1>Security of the site</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Contractor is responsible for the security of the site and
for keeping unauthorized persons out; authorized persons are the
Contractor's personnel, the Employer, and anyone identified by a
notice from the Employer or the Project Manager. The security
management plan is submitted for the Project Manager's
No-objection, security personnel undergo a background check and
training in the use of force and appropriate conduct, and force
may be used only for a preventive or defensive purpose and in
proportion to the threat (GCC 29.1).
Source: SPD Small Works Sep 2025 GCC 29.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
The kind and the force purpose are explicit choices — nothing is
pre-selected — and a security person missing a check or training
is named.</p>
<p>Records: standing {counts["standing"]} |
plans {counts["plans"]} |
awaiting PM No-objection {counts["awaiting_no_objection"]} |
no-objection {counts["no_objection"]} | objected {counts["objected"]} |
authorized notices {counts["authorized_notices"]} |
security personnel {counts["security_personnel"]} |
missing background check {counts["missing_check"]} |
missing training {counts["missing_training"]} |
unauthorized incidents {counts["unauthorized_incidents"]} |
use of force {counts["use_of_force"]} |
force not preventive/defensive {counts["force_not_preventive_defensive"]}</p>
<form method='get' action='/contracts/{contract_id}/site-security'>
<label>As of</label>
<input name='as_of' value='{esc(as_of_raw)}' placeholder='YYYY-MM-DD'>
<button class='secondary'>Show</button></form>
{"".join(blocks) or "<p>no records yet.</p>"}
<div class='card'><h2>New record</h2>
<form method='post' action='/contracts/{contract_id}/site-security'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Kind *</label>
<select name='kind' required><option value=''>— Choose —</option>
{kind_options}</select></div>
<div><label>Subject *</label><input name='subject' required></div>
<div><label>Date *</label>
<input name='event_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Description *</label><input name='description' required></div>
<div><label>Force purpose (use of force only)</label>
<select name='purpose'><option value=''>— Choose —</option>
<option value='preventive'>preventive</option>
<option value='defensive'>defensive</option>
<option value='other'>other</option></select></div>
</div><button>Record</button></form></div>"""
        return page("Security of the site", body)

    def _record_block(self, r: dict[str, Any], as_of: date | None) -> str:
        standing = r["status"] == "standing"
        if r["kind"] == "security_plan":
            if r["decision"] == "no_objection":
                state = f"PM No-objection {esc(r['decision_date'])}"
            elif r["decision"] == "objection":
                state = f"PM objection {esc(r['decision_date'])}"
            elif as_of is not None:
                waiting = (as_of - date.fromisoformat(r["event_date"])).days
                state = f"awaiting PM No-objection — {waiting} day(s) waiting as of {as_of.isoformat()}"
            else:
                state = "awaiting PM No-objection (choose an as-of date to count the wait)"
        elif r["kind"] == "security_personnel":
            missing = []
            if not r["check_date"]:
                missing.append("missing background check")
            if not r["training_date"]:
                missing.append("missing training")
            state = (
                "background check "
                + (esc(r["check_date"]) if r["check_date"] else "—")
                + " | training "
                + (esc(r["training_date"]) if r["training_date"] else "—")
                + (f" | {' and '.join(missing)}" if missing else " | complete")
            )
        elif r["kind"] == "use_of_force":
            if r["purpose"] == "other":
                state = "force not preventive/defensive (GCC 29.1)"
            else:
                state = f"use of force {esc(r['purpose'])} — preventive/defensive purpose recorded"
        elif r["kind"] == "authorized_notice":
            state = "authorized by notice (GCC 29.1)"
        else:
            state = "unauthorized person incident (GCC 29.1)"
        action = "cancel" if standing else "restore"
        label = "Cancel record" if standing else "Restore record"
        return f"""
<div class='card'><h2>{esc(r["reference"])}</h2>
<p>Status: <strong>{"standing" if standing else "cancelled"}</strong><br>
Kind: {esc(_KIND_LABELS.get(r["kind"], r["kind"]))}
| Subject: {esc(r["subject"])}
| Date: {esc(r["event_date"])}<br>
Description: {esc(r["description"])}<br>
{state}</p>
<form method='post' action='/site-security/{r["id"]}/decision'>
<select name='decision' required><option value=''>— Choose —</option>
<option value='no_objection'>No-objection</option>
<option value='objection'>objection</option></select>
<input name='decision_date' placeholder='Decision YYYY-MM-DD' required>
<button class='secondary'>Record PM decision</button></form>
<form method='post' action='/site-security/{r["id"]}/withdraw-decision'>
<input name='reason' placeholder='withdrawal reason' required>
<button class='secondary'>Withdraw decision</button></form>
<form method='post' action='/site-security/{r["id"]}/check'>
<input name='fact_date' placeholder='Background check YYYY-MM-DD' required>
<button class='secondary'>Record background check</button></form>
<form method='post' action='/site-security/{r["id"]}/withdraw-check'>
<input name='reason' placeholder='withdrawal reason' required>
<button class='secondary'>Withdraw check</button></form>
<form method='post' action='/site-security/{r["id"]}/training'>
<input name='fact_date' placeholder='Training YYYY-MM-DD' required>
<button class='secondary'>Record training</button></form>
<form method='post' action='/site-security/{r["id"]}/withdraw-training'>
<input name='reason' placeholder='withdrawal reason' required>
<button class='secondary'>Withdraw training</button></form>
<form method='post' action='/site-security/{r["id"]}/correct'>
<input name='description' value='{esc(r["description"])}' required>
<input name='reason' placeholder='correction reason' required>
<button class='secondary'>Correct description</button></form>
<form method='post' action='/site-security/{r["id"]}/{action}'>
<input name='reason' placeholder='written reason' required>
<button class='secondary'>{label}</button></form>
<p><small>{esc(r["history"])}</small></p></div>"""

    def create_site_security_record(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_site_security_record(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/site-security")
        self.store.audit(contract_id, "site_security_record", fields["reference"])
        return redirect(f"/contracts/{contract_id}/site-security")

    def site_security_action(self, record_id: int, form: Form, action: str) -> Response:
        row = self.store.get_site_security_record(record_id)
        if not row:
            return error_page(["site security record not found"], status=404)
        try:
            if action == "decision":
                fields = {k: _first(form, k) for k in ("decision", "decision_date")}
                self.store.record_site_security_decision(record_id, fields)
            elif action == "withdraw-decision":
                self.store.withdraw_site_security_decision(record_id, {"reason": _first(form, "reason")})
            elif action in ("check", "training"):
                self.store.record_site_security_fact(record_id, action, {"fact_date": _first(form, "fact_date")})
            elif action in ("withdraw-check", "withdraw-training"):
                self.store.withdraw_site_security_fact(
                    record_id, action.removeprefix("withdraw-"), {"reason": _first(form, "reason")}
                )
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("description", "reason")}
                self.store.correct_site_security_record(record_id, fields)
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown site security action {action}"], status=404)
                self.store.set_site_security_record_status(record_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/site-security")
        self.store.audit(row["contract_id"], f"site_security_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/site-security")

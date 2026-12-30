"""Performance security register page (SPD GCC 54.1)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from ..money import fmt
from ..store_securities import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page

_KIND_LABELS = {
    "performance": "Performance security",
    "es_performance": "ES performance security",
}
_FORM_LABELS = {
    "bank_guarantee": "Bank guarantee",
    "performance_bond": "Performance bond",
    "other_named": "Other named form",
}
_FIELDS = ENTRY_FIELDS


class SecuritiesMixin(PageHost):
    def securities_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, as_of_raw, error = open_register_page(self.store, contract_id, query, "securities")
        if error is not None:
            return error
        rows = self.store.list_securities(contract_id)
        cert_date = self.store.completion_certificate_date(contract_id)
        totals: dict[tuple[str, str], Decimal] = {}
        for s in rows:
            if s["status"] == "standing":
                key = (s["kind"], s["currency"])
                totals[key] = totals.get(key, Decimal("0")) + Decimal(s["amount"])
        if totals:
            total_lines = "<br>".join(
                f"standing total {esc(_KIND_LABELS.get(kind, kind))} {esc(currency)}: <strong>{fmt(total)}</strong>"
                for (kind, currency), total in sorted(totals.items())
            )
        else:
            total_lines = "standing total: none standing"
        blocks = [self._security_block(contract_id, s, cert_date, as_of) for s in rows]
        kind_options = "".join(f"<option value='{k}'>{esc(v)}</option>" for k, v in _KIND_LABELS.items())
        form_options = "".join(f"<option value='{k}'>{esc(v)}</option>" for k, v in _FORM_LABELS.items())
        cert_note = (
            f"completion certificate date recorded on the certified final claim: {esc(cert_date)}"
            if cert_date
            else "completion certificate date is not recorded on a certified final"
            " claim yet, so the GCC 54.1 required validity end is not computed"
            " and nothing is assumed"
        )
        body = f"""
<h1>Performance security</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Performance Security (and the ES Performance Security if
the Particular Conditions require it) is provided to the Employer
no later than the date specified in the Letter of Acceptance, in
the amount specified in the Particular Conditions, from a bank or
surety acceptable to the Employer, and in the currencies of the
Contract Price. A bank guarantee remains valid until 28 days
after the Completion Certificate, and a performance bond until
one year after it (GCC 54.1).
Source: SPD Small Works Sep 2025 GCC 54.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
There is no default kind, form or currency: choose and record
everything as issued.</p>
<p>{cert_note}</p>
<p>{total_lines}</p>
<form method='get' action='/contracts/{contract_id}/securities'>
<label>As of</label>
<input name='as_of' value='{esc(as_of_raw)}' placeholder='YYYY-MM-DD'>
<button class='secondary'>Show</button></form>
{"".join(blocks) or "<p>no securities recorded yet.</p>"}
<div class='card'><h2>New security</h2>
<form method='post' action='/contracts/{contract_id}/securities'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Kind *</label>
<select name='kind' required><option value=''>— choose —</option>{kind_options}</select></div>
<div><label>Form *</label>
<select name='form_kind' required><option value=''>— choose —</option>{form_options}</select></div>
<div><label>Issuer (bank or surety) *</label><input name='issuer' required></div>
<div><label>Amount *</label><input name='amount' required></div>
<div><label>Currency *</label><input name='currency' required></div>
<div><label>Issue date *</label>
<input name='issue_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Expiry date *</label>
<input name='expiry_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Date provided *</label>
<input name='provided_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Letter of Acceptance deadline *</label>
<input name='loa_deadline_date' placeholder='YYYY-MM-DD' required></div>
</div><button>Record security</button></form></div>"""
        return page("Performance security", body)

    def _security_block(self, contract_id: int, s: dict[str, Any], cert_date: str, as_of: date | None) -> str:
        standing = s["status"] == "standing"
        notes = []
        provided = date.fromisoformat(s["provided_date"])
        loa = date.fromisoformat(s["loa_deadline_date"])
        if provided > loa:
            notes.append(
                f"provided late by {(provided - loa).days} day(s) after the"
                f" Letter of Acceptance deadline {esc(s['loa_deadline_date'])}"
            )
        required_until = self.store.security_required_valid_until(contract_id, s["form_kind"])
        if required_until:
            expiry = date.fromisoformat(s["expiry_date"])
            required = date.fromisoformat(required_until)
            if expiry < required:
                notes.append(
                    f"expiry {esc(s['expiry_date'])} is"
                    f" {(required - expiry).days} days short of the GCC 54.1 required"
                    f" validity until {esc(required_until)}"
                )
            else:
                notes.append(f"covers the required validity until {esc(required_until)}")
        elif cert_date and s["form_kind"] == "other_named":
            notes.append("other named form, no GCC 54.1 validity period computed")
        if as_of is not None and standing and date.fromisoformat(s["expiry_date"]) < as_of:
            notes.append(f"expired as of {as_of.isoformat()}")
        action = "cancel" if standing else "restore"
        label = "Cancel security with reason" if standing else "Restore security with reason"
        return f"""
<div class='card'><h2>{esc(s["reference"])}</h2>
<p>Status: <strong>{"standing" if standing else "cancelled with reason"}</strong><br>
{esc(_KIND_LABELS.get(s["kind"], s["kind"]))} | {esc(_FORM_LABELS.get(s["form_kind"], s["form_kind"]))}<br>
Issuer: {esc(s["issuer"])} | Amount:
<strong>{fmt(Decimal(s["amount"]))} {esc(s["currency"])}</strong><br>
Issue: {esc(s["issue_date"])} | Expiry: {esc(s["expiry_date"])} |
Provided: {esc(s["provided_date"])} |
LoA deadline: {esc(s["loa_deadline_date"])}<br>
{"<br>".join(notes)}</p>
<form method='post' action='/securities/{s["id"]}/correct'>
<input name='issuer' value='{esc(s["issuer"])}' required>
<input name='amount' value='{esc(s["amount"])}' required>
<input name='expiry_date' value='{esc(s["expiry_date"])}' required>
<input name='reason' placeholder='correction reason' required>
<button class='secondary'>Correct</button></form>
<form method='post' action='/securities/{s["id"]}/{action}'>
<input name='reason' placeholder='written reason' required>
<button class='secondary'>{label}</button></form>
<p><small>{esc(s["history"])}</small></p></div>"""

    def create_security(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_security(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/securities")
        self.store.audit(contract_id, "security", fields["reference"])
        return redirect(f"/contracts/{contract_id}/securities")

    def security_action(self, security_id: int, form: Form, action: str) -> Response:
        row = self.store.get_security(security_id)
        if not row:
            return error_page(["security not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("issuer", "amount", "expiry_date", "reason")}
                self.store.correct_security(security_id, fields)
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown security action {action}"], status=404)
                self.store.set_security_status(security_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/securities")
        self.store.audit(row["contract_id"], f"security_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/securities")

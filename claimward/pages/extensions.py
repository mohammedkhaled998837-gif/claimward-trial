"""Extension of intended completion date register (SPD GCC 31/32)."""

from __future__ import annotations

import csv
import io
from typing import Any

from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect

_CAUSES = {
    "compensation_event": "Compensation event (GCC 31.1)",
    "variation": "Variation (GCC 31.1)",
    "acceleration": "Accepted acceleration (GCC 32.1)",
    "other_named": "Other named cause",
}


class ExtensionsMixin(PageHost):
    def extensions_page(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_completion_extensions(contract_id)
        revised = self.store.revised_completion_date(contract_id)
        totals = self.store.eot_totals(contract_id)
        blocks = []
        for e in rows:
            standing = e["status"] == "standing"
            action = "cancel" if standing else "restore"
            label = "Cancel decision" if standing else "Restore decision"
            blocks.append(f"""
<div class='card'><h2>{esc(e["reference"])}</h2>
<p>Status: <strong>{"standing" if standing else "cancelled"}</strong><br>
Decision: {esc(e["decision_date"])} |
Cause: {esc(_CAUSES.get(e["cause_kind"], e["cause_kind"]))}<br>
Intended completion: {esc(e["previous_intended_date"])}
← <strong>{esc(e["new_intended_date"])}</strong><br>
{esc(e["reason"])}<br>
Delay event: {esc(e.get("delay_event_number") or "—")} |
Days claimed/assessed/granted:
{esc(e.get("days_claimed") if e.get("days_claimed") is not None else "—")} /
{esc(e.get("days_assessed") if e.get("days_assessed") is not None else "—")} /
{esc(e.get("days_granted") if e.get("days_granted") is not None else "—")}</p>
<form method='post' action='/extensions/{e["id"]}/{action}'>
<input name='reason' placeholder='written reason' required>
<button class='secondary'>{label}</button></form>
<p><small>{esc(e["history"])}</small></p></div>""")
        options = "".join(f"<option value='{k}'>{esc(v)}</option>" for k, v in _CAUSES.items())
        body = f"""
<h1>Extension of intended completion date</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>The Project Manager extends the contractual intended
completion date if a compensation event or variation made
completion by that date impossible without acceleration at extra
cost, and decides how long the extension is within 21 days of
the Contractor's request with its documents (GCC 31.1 and 31.2);
accepted acceleration brings the date forward by agreement of
the parties (GCC 32.1). Each decision is recorded with its
reference, date and cause, and the original date
({esc(contract["completion_date"] or "not recorded")}) does not
change; the standing revised date now
<strong>{esc(revised or "not recorded")}</strong> is the one
delay days and early termination in the final claim are
calculated on. Source:
SPD Small Works Sep 2025 GCC 31/32
(<https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt>).
There is no default cause: choose the decision cause yourself.
Claimed, assessed and granted days are written by the user from
the extension request and its decision, and no days are assumed;
granted must match the difference between the two dates. Totals
of standing decisions: claimed
{totals["days_claimed"]} days, assessed {totals["days_assessed"]}, granted
{totals["days_granted"]}, and the revised date {esc(totals["revised_completion_date"] or "not recorded")}.
<a href='/contracts/{contract_id}/extensions.csv'>Export</a></p>
{"".join(blocks) or "<p>no extension decisions recorded yet.</p>"}
<div class='card'><h2>New extension/acceleration decision</h2>
<form method='post' action='/contracts/{contract_id}/extensions'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Decision date *</label>
<input name='decision_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Cause *</label>
<select name='cause_kind' required><option value=''>— choose —</option>{options}</select></div>
<div><label>New intended date *</label>
<input name='new_intended_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Written reason *</label><input name='reason' required></div>
<div><label>Delay event number</label><input name='delay_event_number'></div>
<div><label>Days claimed</label><input name='days_claimed'></div>
<div><label>Days assessed</label><input name='days_assessed'></div>
<div><label>Days granted</label><input name='days_granted'></div>
</div><button>Record decision</button></form></div>"""
        return page("Extension of intended completion date", body)

    def create_completion_extension(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {
            k: _first(form, k)
            for k in (
                "reference",
                "decision_date",
                "cause_kind",
                "new_intended_date",
                "reason",
                "delay_event_number",
                "days_claimed",
                "days_assessed",
                "days_granted",
            )
        }
        try:
            self.store.create_completion_extension(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/extensions")
        self.store.audit(contract_id, "completion_extension", fields["reference"])
        return redirect(f"/contracts/{contract_id}/extensions")

    def extension_action(self, extension_id: int, form: Form, action: str) -> Response:
        row = self.store.get_completion_extension(extension_id)
        if not row:
            return error_page(["extension decision not found"], status=404)
        status = {"cancel": "cancelled", "restore": "standing"}.get(action)
        if status is None:  # pragma: no cover - routes only pass known actions
            return error_page([f"unknown extension action {action}"], status=404)
        try:
            self.store.set_completion_extension_status(extension_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/extensions")
        self.store.audit(row["contract_id"], f"extension_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/extensions")

    def extensions_csv(self, contract_id: int) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "reference",
                "decision_date",
                "cause_kind",
                "delay_event_number",
                "days_claimed",
                "days_assessed",
                "days_granted",
                "previous_intended_date",
                "new_intended_date",
                "status",
                "reason",
            ]
        )
        for e in self.store.list_completion_extensions(contract_id):
            writer.writerow(
                [
                    _safe_csv_cell(e["reference"]),
                    e["decision_date"],
                    e["cause_kind"],
                    _safe_csv_cell(e.get("delay_event_number") or ""),
                    "" if e.get("days_claimed") is None else e["days_claimed"],
                    "" if e.get("days_assessed") is None else e["days_assessed"],
                    "" if e.get("days_granted") is None else e["days_granted"],
                    e["previous_intended_date"],
                    e["new_intended_date"],
                    e["status"],
                    _safe_csv_cell(e["reason"]),
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode(),
            {"Content-Disposition": "attachment; filename=extensions.csv"},
        )

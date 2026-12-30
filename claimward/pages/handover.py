"""As-built drawings & O&M manuals register page (SPD GCC 60)."""

from __future__ import annotations

from typing import Any

from ..money import fmt
from ..store_handover import ENTRY_FIELDS, KINDS, handover_exposure, handover_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page


class HandoverMixin(PageHost):
    def handover_documents_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(
            self.store, contract_id, query, "handover-documents", parse=True
        )
        if error is not None:
            return error
        rows = self.store.list_handover_documents(contract_id)
        blocks = []
        for r in rows:
            standing, _ = handover_standing(r, as_of)
            kind_label = r["kind_other"] if r["kind"] == "other" else KINDS[r["kind"]]
            actions = ""
            if r["status"] == "standing":
                actions = f"""
<form method='post' action='/handover-documents/{r["id"]}/supply'>
<input name='supplied_date' placeholder='Supplied YYYY-MM-DD' required>
<input name='reason' placeholder='Correction reason (if correcting)'>
<button class='secondary'>Record supply</button></form>
<form method='post' action='/handover-documents/{r["id"]}/approve'>
<input name='approved_date' placeholder='PM approval YYYY-MM-DD' required>
<input name='reason' placeholder='Correction reason (if correcting)'>
<button class='secondary'>Record PM approval</button></form>
<form method='post' action='/handover-documents/{r["id"]}/withdraw-approval'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw approval</button></form>
<form method='post' action='/handover-documents/{r["id"]}/withdraw-supply'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw supply</button></form>
<form method='post' action='/handover-documents/{r["id"]}/cancel'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Cancel document</button></form>"""
            else:
                actions = f"""
<form method='post' action='/handover-documents/{r["id"]}/restore'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Restore document</button></form>"""
            blocks.append(f"""
<div class='card'><h2>{esc(r["reference"])}</h2>
<p>{esc(kind_label)} | PCC due date: {esc(r["due_date"])} |
PCC withholding: <span class='num'>{fmt(r["withholding_amount"])}</span>
{esc(r["currency"])}<br>
Standing: <strong>{esc(standing)}</strong></p>
{actions}
<p><small>{esc(r["history"])}</small></p></div>""")
        exposure = handover_exposure(rows, as_of)
        if as_of is None:
            exposure_html = (
                "<p>Choose an as-of date so lateness and the "
                "withholding amount are judged; without one the "
                "program does not judge lateness.</p>"
            )
        elif exposure:
            lines = "".join(
                f"<tr><td>{esc(currency)}</td><td class='num'>{fmt(amount)}</td></tr>"
                for currency, amount in sorted(exposure.items())
            )
            exposure_html = f"""
<div class='card'><h2>GCC 60.2 withholding exposure at {as_of.isoformat()}</h2>
<p>The sum of the PCC amounts of standing documents that are
overdue and unsupplied, or supplied and still without Project
Manager approval, each currency on its own with no
conversion.</p>
<table><tr><th>Currency</th><th>Amount</th></tr>{lines}</table></div>"""
        else:
            exposure_html = f"<p>At {as_of.isoformat()} no GCC 60.2 withholding stands.</p>"
        body = f"""
<h1>As-built drawings &amp; O&amp;M manuals</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>If as-built drawings and/or operating and maintenance
manuals are required, the Contractor supplies them by the
dates stated in the PCC (GCC 60.1); if they are not supplied
by those dates or do not obtain the Project Manager's
approval, the Project Manager withholds the amount stated in
the PCC from amounts due (GCC 60.2). Record each required
document with its reference, explicitly chosen kind, PCC due
date, and withholding amount and currency written explicitly
(write 0 if the PCC states no amount), then supply and
approval as recorded facts; lateness is judged only at an
as-of date you choose, and cancellation, restore, and
withdrawal of supply or approval take a written reason with
the history kept.
Source: World Bank SPD Small Works GCC 60.1-60.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<form method='get' action='/contracts/{contract_id}/handover-documents'>
<label>As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>Show</button></form>
{exposure_html}
{"".join(blocks) or "<p>No documents recorded yet.</p>"}
<div class='card'><h2>New required document</h2>
<form method='post' action='/contracts/{contract_id}/handover-documents'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Kind *</label><select name='kind' required>
<option value=''>Choose</option>
<option value='as_built'>As-built drawings</option>
<option value='manuals'>Operating and maintenance manuals</option>
<option value='other'>Other named kind</option></select></div>
<div><label>Other kind name</label><input name='kind_other'></div>
<div><label>PCC due date *</label>
<input name='due_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>PCC withholding amount * (write 0 if none)</label>
<input name='withholding_amount' inputmode='decimal' required></div>
<div><label>Currency *</label><input name='currency' required></div>
</div>
<button>Record document</button></form></div>"""
        return page("As-built drawings & O&M manuals", body)

    def create_handover_document(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_handover_document(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/handover-documents")
        self.store.audit(contract_id, "handover_document", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/handover-documents")

    def handover_document_action(self, document_id: int, form: Form, action: str) -> Response:
        row = self.store.get_handover_document(document_id)
        if not row:
            return error_page(["handover document not found"], status=404)
        try:
            if action == "supply":
                self.store.supply_handover_document(
                    document_id,
                    {"supplied_date": _first(form, "supplied_date"), "reason": _first(form, "reason")},
                )
            elif action == "approve":
                self.store.approve_handover_document(
                    document_id,
                    {"approved_date": _first(form, "approved_date"), "reason": _first(form, "reason")},
                )
            elif action == "withdraw-approval":
                self.store.withdraw_handover_approval(document_id, _first(form, "reason"))
            elif action == "withdraw-supply":
                self.store.withdraw_handover_supply(document_id, _first(form, "reason"))
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_handover_document_status(document_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown handover document action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/handover-documents")
        self.store.audit(row["contract_id"], f"handover_document_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/handover-documents")

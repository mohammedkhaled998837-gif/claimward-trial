"""Contract documents register page (SPD GCC 2.3)."""

from __future__ import annotations

from typing import Any

from ..store_contract_documents import DOCUMENT_KINDS, ENTRY_FIELDS, document_priority
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect


class ContractDocumentsMixin(PageHost):
    def contract_documents_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_contract_documents(contract_id)
        totals = self.store.contract_document_totals(contract_id)
        missing = totals["missing_kinds"]
        if missing:
            missing_note = (
                "<p>kinds with no standing "
                "document yet: "
                + ", ".join(f"{esc(kind)} ({DOCUMENT_KINDS[kind][0]})" for kind in missing)
                + ". (Not recorded here does not mean "
                "not part of the Contract; record it when a copy is held.)</p>"
            )
        else:
            missing_note = "<p>every one of the nine GCC 2.3 kinds has a standing document.</p>"
        kind_rows = "".join(
            f"<tr><td>({letter})</td><td>{esc(kind)}</td><td>{esc(label)}</td>"
            f"<td class='num'>{totals['per_kind'][kind]}</td></tr>"
            for kind, (letter, label) in DOCUMENT_KINDS.items()
        )
        standing_rows = [r for r in rows if r["status"] == "standing"]
        options = "".join(
            f"<option value='{r['id']}'>{esc(r['reference'])} ({DOCUMENT_KINDS[r['kind']][0]})</option>"
            for r in standing_rows
        )
        conflict_block = ""
        if len(standing_rows) >= 2:
            conflict_block = f"""
<div class='card'><h2>Conflict check</h2>
<p>(Choose two standing documents; the higher GCC 2.3 kind prevails,
and GCC 2.3 gives no order within a kind.)</p>
<form method='post' action='/contracts/{contract_id}/contract-documents/conflict'>
<div class='grid'>
<div><label>First *</label>
<select name='first_id' required><option value=''>choose</option>{options}</select></div>
<div><label>Second *</label>
<select name='second_id' required><option value=''>choose</option>{options}</select></div>
</div>
<button class='secondary'>Check conflict</button></form></div>"""
        blocks = [self._contract_document_block(row) for row in rows]
        body = f"""
<h1>Contract documents</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Record here every document you hold: its explicitly chosen kind,
its reference, title and date, and an 'other' document must name
where it is listed in the Particular Conditions.
Source: World Bank SPD Small Works GCC 2.3
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The documents forming the Contract are interpreted in the
order of priority (a) Agreement, (b) Letter of Acceptance,
(c) Contractor's Bid, (d) Particular Conditions of Contract,
(e) General Conditions of Contract including Appendices,
(f) Specification, (g) Drawings, (h) Bill of Quantities
(Activity Schedule in lump-sum contracts), (i) any other
document listed in the PCC as forming part of the Contract.)</p>
{missing_note}
<div class='card'><h2>Totals</h2>
<p>Standing: <strong>{totals["standing"]}</strong> |
Kinds present: <strong>{totals["kinds_present"]}
of {totals["kinds_total"]}</strong></p>
<table><tr><th>Priority</th><th>Kind</th>
<th>Name</th><th>Count</th></tr>{kind_rows}</table></div>
{"".join(blocks) or "<p>no contract documents recorded yet.</p>"}
{conflict_block}
<div class='card'><h2>New contract document</h2>
<form method='post' action='/contracts/{contract_id}/contract-documents'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Kind *</label>
<select name='kind' required>
<option value=''>choose</option>
<option value='agreement'>(a) Agreement</option>
<option value='letter_of_acceptance'>(b) Letter of Acceptance</option>
<option value='contractor_bid'>(c) Contractor's Bid</option>
<option value='pcc'>(d) Particular Conditions</option>
<option value='gcc'>(e) General Conditions</option>
<option value='specification'>(f) Specification</option>
<option value='drawings'>(g) Drawings</option>
<option value='boq'>(h) Bill of Quantities</option>
<option value='other_pcc_listed'>(i) other PCC-listed</option>
</select></div>
<div><label>Title *</label><input name='title' required></div>
<div><label>Document date *</label>
<input name='document_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required></div>
<div><label>PCC listing reference</label>
<input name='pcc_listing_reference'></div>
</div>
<label>Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>Record</button></form></div>"""
        return page("Contract documents", body)

    def _contract_document_block(self, row: dict[str, Any]) -> str:
        listing = ""
        if row["pcc_listing_reference"]:
            listing = f"<br>PCC listing: {esc(row['pcc_listing_reference'])}"
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel entry with a reason" if action_name == "cancel" else "Restore entry with a reason"
        return f"""
<div class='card'><h2>Document {esc(row["reference"])}</h2>
<p>Priority: <strong>{esc(document_priority(row))}</strong><br>
Kind: {esc(row["kind"])} | Title: {esc(row["title"])}<br>
Document date: {esc(row["document_date"])} |
Status: <strong>{esc(row["status"])}</strong>{listing}<br>
Description: {esc(row["description"])}</p>
<form method='post' action='/contract-documents/{row["id"]}/correct'>
<div class='grid'>
<div><label>Title *</label><input name='title' value='{esc(row["title"])}' required></div>
<div><label>Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct title &amp; description</button></form>
<form method='post' action='/contract-documents/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_contract_document(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_contract_document(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/contract-documents")
        self.store.audit(contract_id, "contract_document", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/contract-documents")

    def contract_document_conflict(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        try:
            first_id = int(_first(form, "first_id"))
            second_id = int(_first(form, "second_id"))
        except ValueError:
            return error_page(["choose two documents to check"], f"/contracts/{contract_id}/contract-documents")
        for entry_id in (first_id, second_id):
            row = self.store.get_contract_document(entry_id)
            if not row or row["contract_id"] != contract_id:
                return error_page(
                    ["contract document entry not found on this contract"],
                    f"/contracts/{contract_id}/contract-documents",
                )
        try:
            result = self.store.resolve_document_conflict(first_id, second_id)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/contract-documents")
        body = f"""
<h1>Conflict check</h1>
<p><a href='/contracts/{contract_id}/contract-documents'>← Contract documents</a></p>
<div class='card'><p><strong>{esc(result)}</strong></p></div>"""
        return page("Conflict check", body)

    def contract_document_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_contract_document(entry_id)
        if not row:
            return error_page(["contract document entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("title", "description", "reason")}
                self.store.correct_contract_document(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_contract_document_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown contract document action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/contract-documents")
        self.store.audit(row["contract_id"], f"contract_document_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/contract-documents")

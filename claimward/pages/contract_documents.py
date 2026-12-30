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
                "<p>أنواع لسه مش موجودة في السجل — kinds with no standing "
                "document yet: "
                + ", ".join(f"{esc(kind)} ({DOCUMENT_KINDS[kind][0]})" for kind in missing)
                + ". اللي مش مسجل هنا مش معناه إنه مش جزء من العقد؛ "
                "سجّله لما توصلك نسخته. (Not recorded here does not mean "
                "not part of the Contract; record it when a copy is held.)</p>"
            )
        else:
            missing_note = (
                "<p>كل أنواع GCC 2.3 التسعة موجودة في السجل — every one of "
                "the nine GCC 2.3 kinds has a standing document.</p>"
            )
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
<div class='card'><h2>تعارض بين مستندين — Conflict check</h2>
<p>اختار مستندين واقفين؛ اللي نوعه أعلى في ترتيب GCC 2.3 هو اللي
يغلب، ونفس النوع مالوش ترتيب جوه نفسه في البند.
(Choose two standing documents; the higher GCC 2.3 kind prevails,
and GCC 2.3 gives no order within a kind.)</p>
<form method='post' action='/contracts/{contract_id}/contract-documents/conflict'>
<div class='grid'>
<div><label>المستند الأول First *</label>
<select name='first_id' required><option value=''>اختر — choose</option>{options}</select></div>
<div><label>المستند التاني Second *</label>
<select name='second_id' required><option value=''>اختر — choose</option>{options}</select></div>
</div>
<button class='secondary'>افحص التعارض — Check conflict</button></form></div>"""
        blocks = [self._contract_document_block(row) for row in rows]
        body = f"""
<h1>مستندات العقد — Contract documents</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المستندات اللي بتكوّن العقد بتتفسّر بترتيب الأولوية ده:
(a) الاتفاقية، (b) خطاب القبول، (c) عطاء المقاول،
(d) الشروط الخاصة، (e) الشروط العامة وملاحقها،
(f) المواصفات، (g) الرسومات، (h) المقايسة (جدول الأنشطة
في عقود المبلغ المقطوع)، (i) أي مستند تاني مذكور في
الشروط الخاصة إنه جزء من العقد (GCC 2.3). سجّل هنا كل
مستند معاك: نوعه المختار صراحة ومرجعه وعنوانه وتاريخه،
والمستند التاني لازم يتسمّى مكان ذكره في الشروط الخاصة.
المصدر: World Bank SPD Small Works GCC 2.3
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The documents forming the Contract are interpreted in the
order of priority (a) Agreement, (b) Letter of Acceptance,
(c) Contractor's Bid, (d) Particular Conditions of Contract,
(e) General Conditions of Contract including Appendices,
(f) Specification, (g) Drawings, (h) Bill of Quantities
(Activity Schedule in lump-sum contracts), (i) any other
document listed in the PCC as forming part of the Contract.)</p>
{missing_note}
<div class='card'><h2>الإجماليات — Totals</h2>
<p>واقفة Standing: <strong>{totals["standing"]}</strong> |
أنواع موجودة Kinds present: <strong>{totals["kinds_present"]}
من {totals["kinds_total"]}</strong></p>
<table><tr><th>الأولوية Priority</th><th>النوع Kind</th>
<th>الاسم Name</th><th>العدد Count</th></tr>{kind_rows}</table></div>
{"".join(blocks) or "<p>لسه مفيش مستندات مسجلة — no contract documents recorded yet.</p>"}
{conflict_block}
<div class='card'><h2>مستند جديد — New contract document</h2>
<form method='post' action='/contracts/{contract_id}/contract-documents'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النوع Kind *</label>
<select name='kind' required>
<option value=''>اختر — choose</option>
<option value='agreement'>(a) الاتفاقية — Agreement</option>
<option value='letter_of_acceptance'>(b) خطاب القبول — Letter of Acceptance</option>
<option value='contractor_bid'>(c) عطاء المقاول — Contractor's Bid</option>
<option value='pcc'>(d) الشروط الخاصة — Particular Conditions</option>
<option value='gcc'>(e) الشروط العامة وملاحقها — General Conditions</option>
<option value='specification'>(f) المواصفات — Specification</option>
<option value='drawings'>(g) الرسومات — Drawings</option>
<option value='boq'>(h) المقايسة — Bill of Quantities</option>
<option value='other_pcc_listed'>(i) مستند تاني مذكور في الشروط الخاصة — other PCC-listed</option>
</select></div>
<div><label>العنوان Title *</label><input name='title' required></div>
<div><label>تاريخ المستند Document date *</label>
<input name='document_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>مكان ذكره في الشروط الخاصة PCC listing reference</label>
<input name='pcc_listing_reference'></div>
</div>
<label>الوصف Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>سجل — Record</button></form></div>"""
        return page("مستندات العقد", body)

    def _contract_document_block(self, row: dict[str, Any]) -> str:
        listing = ""
        if row["pcc_listing_reference"]:
            listing = f"<br>مذكور في الشروط الخاصة PCC listing: {esc(row['pcc_listing_reference'])}"
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>مستند Document {esc(row["reference"])}</h2>
<p>الأولوية Priority: <strong>{esc(document_priority(row))}</strong><br>
النوع Kind: {esc(row["kind"])} | العنوان Title: {esc(row["title"])}<br>
تاريخ المستند Document date: {esc(row["document_date"])} |
الحالة Status: <strong>{esc(row["status"])}</strong>{listing}<br>
الوصف Description: {esc(row["description"])}</p>
<form method='post' action='/contract-documents/{row["id"]}/correct'>
<div class='grid'>
<div><label>العنوان Title *</label><input name='title' value='{esc(row["title"])}' required></div>
<div><label>الوصف Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح العنوان والوصف — Correct title &amp; description</button></form>
<form method='post' action='/contract-documents/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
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
            return error_page(
                ["choose two documents to check — اختر مستندين"], f"/contracts/{contract_id}/contract-documents"
            )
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
<h1>فحص التعارض — Conflict check</h1>
<p><a href='/contracts/{contract_id}/contract-documents'>← مستندات العقد Contract documents</a></p>
<div class='card'><p><strong>{esc(result)}</strong></p></div>"""
        return page("فحص التعارض", body)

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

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
<input name='supplied_date' placeholder='تاريخ التسليم Supplied YYYY-MM-DD' required>
<input name='reason' placeholder='سبب التصحيح Correction reason (لو بيتصحح)'>
<button class='secondary'>سجل التسليم — Record supply</button></form>
<form method='post' action='/handover-documents/{r["id"]}/approve'>
<input name='approved_date' placeholder='تاريخ اعتماد مدير المشروع PM approval YYYY-MM-DD' required>
<input name='reason' placeholder='سبب التصحيح Correction reason (لو بيتصحح)'>
<button class='secondary'>سجل الاعتماد — Record PM approval</button></form>
<form method='post' action='/handover-documents/{r["id"]}/withdraw-approval'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>اسحب الاعتماد — Withdraw approval</button></form>
<form method='post' action='/handover-documents/{r["id"]}/withdraw-supply'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>اسحب التسليم — Withdraw supply</button></form>
<form method='post' action='/handover-documents/{r["id"]}/cancel'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>الغِ المستند — Cancel document</button></form>"""
            else:
                actions = f"""
<form method='post' action='/handover-documents/{r["id"]}/restore'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>استرجع المستند — Restore document</button></form>"""
            blocks.append(f"""
<div class='card'><h2>{esc(r["reference"])}</h2>
<p>{esc(kind_label)} | آخر ميعاد في PCC — PCC due date: {esc(r["due_date"])} |
مبلغ الحجز في PCC — PCC withholding: <span class='num'>{fmt(r["withholding_amount"])}</span>
{esc(r["currency"])}<br>
الحالة Standing: <strong>{esc(standing)}</strong></p>
{actions}
<p><small>{esc(r["history"])}</small></p></div>""")
        exposure = handover_exposure(rows, as_of)
        if as_of is None:
            exposure_html = (
                "<p>اختار تاريخ عرض as_of عشان التأخير ومبلغ الحجز يتحسبوا؛ "
                "من غيره البرنامج مش بيحكم على التأخير. (Choose an as-of date "
                "to judge lateness and withholding; without one nothing is judged.)</p>"
            )
        elif exposure:
            lines = "".join(
                f"<tr><td>{esc(currency)}</td><td class='num'>{fmt(amount)}</td></tr>"
                for currency, amount in sorted(exposure.items())
            )
            exposure_html = f"""
<div class='card'><h2>مبلغ الحجز المستحق عند {as_of.isoformat()} —
GCC 60.2 withholding exposure at {as_of.isoformat()}</h2>
<p>مجموع مبالغ PCC للمستندات الواقفة المتأخرة من غير تسليم أو
المسلمة ولسه من غير اعتماد مدير المشروع، كل عملة لوحدها من غير
تحويل. (PCC amounts of standing documents overdue-unsupplied or
supplied-unapproved, per currency, never converted.)</p>
<table><tr><th>العملة Currency</th><th>المبلغ Amount</th></tr>{lines}</table></div>"""
        else:
            exposure_html = (
                f"<p>عند {as_of.isoformat()} مفيش مبلغ حجز GCC 60.2 واقف. "
                f"(At {as_of.isoformat()} no GCC 60.2 withholding stands.)</p>"
            )
        body = f"""
<h1>رسومات as-built وكتيبات التشغيل والصيانة — As-built drawings &amp; O&amp;M manuals</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>لو رسومات as-built و/أو كتيبات تشغيل وصيانة مطلوبة، المقاول
بيسلمها في المواعيد المكتوبة في PCC (GCC 60.1)؛ ولو ما اتسلمتش
في مواعيدها أو ما خدتش اعتماد مدير المشروع، مدير المشروع بيحجز
المبلغ المكتوب في PCC من المستحقات (GCC 60.2). سجّل كل مستند
مطلوب بمرجعه ونوعه المختار صراحة وميعاد PCC ومبلغ الحجز وعملته
مكتوبين صراحة (اكتب 0 لو PCC مش كاتب مبلغ)، وبعدين التسليم
والاعتماد كحقائق مسجلة؛ التأخير بيتحكم عليه عند تاريخ عرض
تختاره بس، والإلغاء والاسترجاع وسحب التسليم أو الاعتماد بسبب
مكتوب والتاريخ محفوظ. المصدر: World Bank SPD Small Works
GCC 60.1-60.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Supply by the PCC dates; unapproved or late documents stand to
have the PCC amount withheld under GCC 60.2.)</p>
<form method='get' action='/contracts/{contract_id}/handover-documents'>
<label>تاريخ العرض As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>اعرض — Show</button></form>
{exposure_html}
{"".join(blocks) or "<p>لسه مفيش مستندات مسجلة — no documents recorded yet.</p>"}
<div class='card'><h2>مستند مطلوب جديد — New required document</h2>
<form method='post' action='/contracts/{contract_id}/handover-documents'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النوع Kind *</label><select name='kind' required>
<option value=''>اختار — choose</option>
<option value='as_built'>رسومات as-built — as-built drawings</option>
<option value='manuals'>كتيبات تشغيل وصيانة — operating and maintenance manuals</option>
<option value='other'>غيره — other named kind</option></select></div>
<div><label>اسم النوع التاني Other kind name</label><input name='kind_other'></div>
<div><label>آخر ميعاد في PCC — PCC due date *</label>
<input name='due_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>مبلغ الحجز في PCC — PCC withholding amount * (اكتب 0 لو مفيش)</label>
<input name='withholding_amount' inputmode='decimal' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
</div>
<button>سجل المستند — Record document</button></form></div>"""
        return page("رسومات as-built وكتيبات التشغيل والصيانة", body)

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

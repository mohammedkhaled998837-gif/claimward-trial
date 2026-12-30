"""Other contractors & site sharing register page (SPD GCC 8.1-8.2)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..store_other_contractors import KINDS, SOURCES, other_contractor_standing, overlap_days
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail, open_register_page, withdraw_form

_RECORD_ACTIONS = {
    "start": ("record_other_contractor_start", ("started_date",)),
    "finish": ("record_other_contractor_finish", ("finished_date",)),
    "modify": (
        "record_other_contractor_modification",
        ("notified_date", "new_start", "new_end", "description"),
    ),
    "correct": ("correct_other_contractor", ("party", "facilities", "reason")),
}

_WITHDRAW_ACTIONS = {
    "withdraw-start": "start",
    "withdraw-finish": "finish",
    "withdraw-modification": "modification",
}


class OtherContractorsMixin(PageHost):
    def other_contractors_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(
            self.store, contract_id, query, "other-contractors", parse=True
        )
        if error is not None:
            return error
        rows = self.store.list_other_contractors(contract_id)
        totals = self.store.other_contractor_totals(contract_id, as_of.isoformat() if as_of else None)
        if as_of is None:
            as_of_note = (
                "<p>اختار تاريخ عرض as_of عشان اللي مستني يبدأ واللي جاي "
                "يتحكم عليهم؛ من غيره الجدول بيظهر بمواعيده بس. "
                "(Choose an as_of date to judge awaiting start and "
                "upcoming; without one, schedule dates are named with "
                "no day-count judgement.)</p>"
            )
        else:
            as_of_note = f"<p>الحكم عند {as_of.isoformat()} — judged at {as_of.isoformat()}.</p>"
        blocks = [self._other_contractor_block(row, rows, as_of) for row in rows]
        body = f"""
<h1>المقاولون الآخرون ومشاركة الموقع — Other contractors &amp; site sharing</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول بيتعاون وبيشارك الموقع مع مقاولين تانيين وجهات عامة
ومرافق والمالك بين التواريخ اللي في جدول المقاولين الآخرين
المشار إليه في الشروط الخاصة PCC، وبيوفر لهم التسهيلات
والخدمات الموصوفة في الجدول؛ والمالك يقدر يعدّل الجدول ولازم
يخطر المقاول بالتعديل (GCC 8.1). وكمان، زي ما المواصفات بتقول
أو مدير المشروع بيأمر، المقاول بيتعاون ويدي فرص مناسبة لموظفي
المالك أو غيرهم اللي اتخطر بيهم عشان يعملوا أي تقييم بيئي
واجتماعي (GCC 8.2). سجّل كل مشاركة هنا بنوعها ومصدرها المختارين
صراحة وتواريخ جدولها والتسهيلات المستحقة زي ما هي مكتوبة، وبعدين
بداية المشاركة ونهايتها وتعديلات الجدول بتاريخ إخطارها لما
يحصلوا؛ البداية المتأخرة والنهاية بعد آخر الجدول واقعة متسجلة
بتتمسى بأيامها ومش بتترفض، والتداخل بين جداول واقفة بيتحسب
بالأيام الشاملة.
المصدر: World Bank SPD Small Works GCC 8.1–8.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Cooperate and share the Site with other contractors, public
authorities, utilities and the Employer between the Schedule
of Other Contractors dates, providing the facilities and
services described; schedule modifications are notified; ES
assessment opportunities are allowed as specified or
instructed.)</p>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/other-contractors'>
<label>تاريخ العرض As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>اعرض عند التاريخ — Show at date</button></form>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>بدأت Started</th>
<th>خلصت Finished</th><th>بداية متأخرة Late start</th>
<th>عدّت آخر الجدول Overrun</th><th>تعديلات جدول Modifications</th>
<th>مستنية تبدأ Awaiting start</th><th>جاية Upcoming</th>
<th>أزواج متداخلة Overlapping pairs</th>
<th>أيام تداخل Overlap days</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["started"]}</td>
<td class='num'>{totals["finished"]}</td>
<td class='num'>{totals["late_start"]}</td>
<td class='num'>{totals["overrun"]}</td>
<td class='num'>{totals["modifications"]}</td>
<td class='num'>{totals["awaiting_start"]}</td>
<td class='num'>{totals["upcoming"]}</td>
<td class='num'>{totals["overlapping_pairs"]}</td>
<td class='num'>{totals["overlap_days"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش مشاركات موقع — no site sharing yet.</p>"}
<div class='card'><h2>مشاركة موقع جديدة — New site sharing</h2>
<form method='post' action='/contracts/{contract_id}/other-contractors'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النوع Kind *</label>
<select name='kind' required>
<option value=''>اختر — choose</option>
<option value='other_contractor'>مقاول آخر — other contractor</option>
<option value='public_authority'>جهة عامة — public authority</option>
<option value='utility'>مرفق — utility</option>
<option value='employer'>المالك — Employer</option>
<option value='es_assessment'>تقييم بيئي واجتماعي — ES assessment</option>
</select></div>
<div><label>الطرف Party *</label><input name='party' required></div>
<div><label>المصدر Source *</label>
<select name='source' required>
<option value=''>اختر — choose</option>
<option value='schedule'>جدول المقاولين الآخرين — Schedule (PCC)</option>
<option value='specification'>المواصفات — Specification</option>
<option value='pm_instruction'>تعليمات مدير المشروع — PM instruction</option>
</select></div>
<div><label>بداية الجدول Schedule start *</label>
<input name='schedule_start' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>نهاية الجدول Schedule end *</label>
<input name='schedule_end' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
</div>
<label>التسهيلات والخدمات المستحقة Facilities &amp; services owed *</label>
<textarea name='facilities' rows='3' required></textarea>
<button>سجل المشاركة — Record site sharing</button></form></div>"""
        return page("المقاولون الآخرون ومشاركة الموقع", body)

    def _other_contractor_block(self, row: dict[str, Any], rows: list[dict[str, Any]], as_of: date | None) -> str:
        standing = other_contractor_standing(row, as_of)
        facts = []
        forms = []
        overlaps = [
            f"{esc(other['reference'])}: {overlap_days(row, other)} days"
            for other in rows
            if other["id"] != row["id"]
            and other["status"] == "standing"
            and row["status"] == "standing"
            and overlap_days(row, other)
        ]
        if overlaps:
            facts.append("تداخل جدول مع Schedule overlap with " + "، ".join(overlaps))
        if row["started_date"]:
            facts.append(f"بدأت المشاركة Sharing started: {esc(row['started_date'])}")
            forms.append(self._withdraw_form(row, "withdraw-start", "اسحب البداية بسبب — Withdraw start"))
        else:
            facts.append("لسه المشاركة ما بدأتش — sharing not started yet")
            forms.append(f"""
<form method='post' action='/other-contractors/{row["id"]}/start'>
<label>تاريخ بداية المشاركة Sharing started *</label>
<input name='started_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required>
<button class='secondary'>سجل البداية — Record start</button></form>""")
        if row["finished_date"]:
            facts.append(f"خلصت المشاركة Sharing finished: {esc(row['finished_date'])}")
            forms.append(self._withdraw_form(row, "withdraw-finish", "اسحب النهاية بسبب — Withdraw finish"))
        else:
            facts.append("لسه المشاركة ما خلصتش — sharing not finished yet")
            forms.append(f"""
<form method='post' action='/other-contractors/{row["id"]}/finish'>
<label>تاريخ نهاية المشاركة Sharing finished *</label>
<input name='finished_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required>
<button class='secondary'>سجل النهاية — Record finish</button></form>""")
        if row["prev_start"]:
            facts.append(f"آخر تعديل جدول Last schedule modification notified: {esc(row['modification_notified'])}")
            forms.append(
                self._withdraw_form(row, "withdraw-modification", "اسحب تعديل الجدول بسبب — Withdraw modification")
            )
        forms.append(f"""
<form method='post' action='/other-contractors/{row["id"]}/modify'>
<div class='grid'>
<div><label>تاريخ إخطار التعديل Modification notified *</label>
<input name='notified_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>البداية الجديدة New start *</label>
<input name='new_start' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>النهاية الجديدة New end *</label>
<input name='new_end' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
</div>
<label>وصف التعديل Modification description *</label>
<textarea name='description' rows='2' required></textarea>
<button class='secondary'>سجل تعديل الجدول — Record schedule modification</button></form>
<form method='post' action='/other-contractors/{row["id"]}/correct'>
<div class='grid'>
<div><label>الطرف Party *</label><input name='party' value='{esc(row["party"])}' required></div>
<div><label>التسهيلات Facilities *</label>
<input name='facilities' value='{esc(row["facilities"])}' required></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الطرف والتسهيلات — Correct party &amp; facilities</button></form>""")
        return f"""
<div class='card'><h2>مشاركة Site sharing {esc(row["reference"])}</h2>
<p>{esc(KINDS[row["kind"]])} | {esc(row["party"])} |
{esc(SOURCES[row["source"]])}<br>
الجدول Schedule: {esc(row["schedule_start"])} إلى to {esc(row["schedule_end"])}
(الأصلي original: {esc(row["original_start"])} إلى to {esc(row["original_end"])}) |
الحالة Status: <strong>{esc(row["status"])}</strong><br>
التسهيلات Facilities: {esc(row["facilities"])}<br>
{"<br>".join(facts)}<br>
الوضع Standing: <strong>{esc(standing)}</strong></p>
{entry_card_tail("other-contractors", row, forms, "الغِ المشاركة بسبب — Cancel entry", "استرجع المشاركة بسبب — Restore entry")}"""

    @staticmethod
    def _withdraw_form(row: dict[str, Any], action: str, label: str) -> str:
        return withdraw_form("other-contractors", row, action, label)

    def create_other_contractor(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {
            k: _first(form, k)
            for k in (
                "reference",
                "kind",
                "party",
                "source",
                "schedule_start",
                "schedule_end",
                "facilities",
            )
        }
        try:
            self.store.create_other_contractor(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/other-contractors")
        self.store.audit(contract_id, "other_contractor", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/other-contractors")

    def other_contractor_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_other_contractor(entry_id)
        if not row:
            return error_page(["other-contractor entry not found"], status=404)
        try:
            if action in _RECORD_ACTIONS:
                method, keys = _RECORD_ACTIONS[action]
                fields = {k: _first(form, k) for k in keys}
                getattr(self.store, method)(entry_id, fields)
            elif action in _WITHDRAW_ACTIONS:
                self.store.withdraw_other_contractor_fact(entry_id, _WITHDRAW_ACTIONS[action], _first(form, "reason"))
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_other_contractor_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown other-contractor action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/other-contractors")
        self.store.audit(row["contract_id"], f"other_contractor_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/other-contractors")

"""Key personnel and equipment register page (SPD GCC 9.1-9.2)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..store_key_personnel import ENTRY_FIELDS, GROUNDS, KINDS, SOURCES, key_personnel_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail, open_register_page, withdraw_form

_RECORD_ACTIONS = {
    "decision": ("record_key_personnel_decision", ("decision", "decision_date", "qualifications")),
    "removal": (
        "record_key_personnel_removal",
        ("ground", "removal_date", "replacement_appropriate", "replacement", "description"),
    ),
    "correct": ("correct_key_personnel", ("name", "role", "reason")),
}

_WITHDRAW_ACTIONS = {
    "withdraw-decision": "decision",
    "withdraw-removal": "removal",
}


class KeyPersonnelMixin(PageHost):
    def key_personnel_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(
            self.store, contract_id, query, "key-personnel", parse=True
        )
        if error is not None:
            return error
        rows = self.store.list_key_personnel(contract_id)
        totals = self.store.key_personnel_totals(contract_id, as_of.isoformat() if as_of else None)
        if as_of is None:
            as_of_note = (
                "<p>اختار تاريخ عرض as_of عشان اللي مستني قرار مدير "
                "المشروع يتحكم عليه مستني بقاله قد إيه؛ من غيره "
                "التواريخ بتظهر بس من غير حكم بالأيام. (Choose an "
                "as_of date to judge how long proposals have awaited "
                "the Project Manager's decision; without one, dates "
                "are named with no day-count judgement.)</p>"
            )
        else:
            as_of_note = f"<p>الحكم عند {as_of.isoformat()} — judged at {as_of.isoformat()}.</p>"
        blocks = [self._key_personnel_block(row, as_of) for row in rows]
        body = f"""
<h1>الأفراد الرئيسيون والمعدات — Key personnel &amp; equipment</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول بيشغّل الأفراد الرئيسيين وبيستخدم المعدات المذكورة
في عطائه لتنفيذ الأعمال، أو أفرادًا ومعدات تانية يعتمدها مدير
المشروع. ومدير المشروع ما يعتمدش بديلًا مقترحًا لأفراد
رئيسيين أو معدات إلا لو مؤهلاته أو خصائصه ذات الصلة مساوية
جوهريًا أو أفضل من اللي اتقترحت في العطاء (GCC 9.1). ومدير
المشروع يقدر يطلب إبعاد أي شخص شغال في الموقع أو الأعمال،
بما فيه الأفراد الرئيسيون، لأسباب GCC 9.2 (أ)–(ز)؛ والمقاول
بعدها يعيّن بسرعة بديلًا مناسبًا بمهارات وخبرة مكافئة لو كان
ده مناسبًا. سجّل كل فرد رئيسي ومعدة وفرد آخر هنا بنوعه
ومصدره المختارين صراحة، وقرار مدير المشروع لما يحصل،
والإبعاد بسببه والبديل المسمّى أو التصريح إن البديل مش مناسب.
اعتماد بديل مؤهلاته متسجلة أقل من العطاء بيترفض باسمه.
المصدر: World Bank SPD Small Works GCC 9.1–9.2
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Employ the Key Personnel and use the Equipment identified
in the Bid, or others approved by the Project Manager; a
replacement is approved only if its qualifications or
characteristics are substantially equal to or better than
those proposed in the Bid; removal of a person may be
required on the GCC 9.2 grounds, with a suitable replacement
of equivalent skills and experience if appropriate.)</p>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/key-personnel'>
<label>تاريخ العرض As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>اعرض عند التاريخ — Show at date</button></form>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>أفراد رئيسيون Key Personnel</th>
<th>معدات Equipment</th><th>أفراد آخرون Other personnel</th>
<th>معتمدة Approved</th><th>مرفوضة Rejected</th>
<th>مستنية قرار Awaiting decision</th><th>اتبعدت Removed</th>
<th>بدلاء بعد الإبعاد Replacements</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["key_personnel"]}</td>
<td class='num'>{totals["equipment"]}</td>
<td class='num'>{totals["other_personnel"]}</td>
<td class='num'>{totals["approved"]}</td>
<td class='num'>{totals["rejected"]}</td>
<td class='num'>{totals["awaiting_decision"]}</td>
<td class='num'>{totals["removed"]}</td>
<td class='num'>{totals["replacements"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش أفراد أو معدات — no key personnel or equipment yet.</p>"}
<div class='card'><h2>فرد أو معدة جديدة — New entry</h2>
<form method='post' action='/contracts/{contract_id}/key-personnel'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>النوع Kind *</label>
<select name='kind' required>
<option value=''>اختر — choose</option>
<option value='key_personnel'>أفراد رئيسيون — Key Personnel (9.1)</option>
<option value='equipment'>معدات — Equipment (9.1)</option>
<option value='other_personnel'>أفراد آخرون — other personnel (9.1)</option>
</select></div>
<div><label>الاسم أو المعدة Name / equipment *</label><input name='name' required></div>
<div><label>الدور أو الاستخدام Role / use *</label><input name='role' required></div>
<div><label>المصدر Source *</label>
<select name='source' required>
<option value=''>اختر — choose</option>
<option value='bid'>مذكور في العطاء — identified in the Bid</option>
<option value='pm_approved_other'>آخر لاعتماد مدير المشروع — other, for PM approval</option>
<option value='replacement'>بديل مقترح — proposed replacement</option>
</select></div>
<div><label>بيحل محل Replaces (للبديل بس)</label><input name='replaces'></div>
<div><label>تاريخ الاقتراح Proposed *</label>
<input name='proposed_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
</div>
<button>سجل — Record entry</button></form></div>"""
        return page("الأفراد الرئيسيون والمعدات", body)

    def _key_personnel_block(self, row: dict[str, Any], as_of: date | None) -> str:
        standing = key_personnel_standing(row, as_of)
        facts = []
        forms = []
        if row["decision"]:
            facts.append(f"قرار مدير المشروع PM decision: {esc(row['decision'])} {esc(row['decision_date'])}")
            forms.append(self._withdraw_form(row, "withdraw-decision", "اسحب القرار بسبب — Withdraw decision"))
        else:
            facts.append("مستني قرار مدير المشروع — awaiting PM decision")
            forms.append(f"""
<form method='post' action='/key-personnel/{row["id"]}/decision'>
<div class='grid'>
<div><label>القرار Decision *</label>
<select name='decision' required>
<option value=''>اختر — choose</option>
<option value='approved'>معتمد — approved</option>
<option value='rejected'>مرفوض — rejected</option>
</select></div>
<div><label>تاريخ القرار Decision date *</label>
<input name='decision_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>المؤهلات Qualifications *</label>
<select name='qualifications' required>
<option value=''>اختر — choose</option>
<option value='equal_or_better'>مساوية جوهريًا أو أفضل من العطاء — substantially equal or better</option>
<option value='below'>أقل من العطاء — below the Bid</option>
<option value='not_applicable'>مش بديل — not a replacement</option>
</select></div>
</div>
<button class='secondary'>سجل القرار — Record decision</button></form>""")
        if row["removal_date"]:
            facts.append(
                f"اتبعد Removed: {esc(row['removal_date'])} — {esc(GROUNDS[row['removal_ground']])}"
                + (f"؛ البديل replacement {esc(row['replacement'])}" if row["replacement"] else "؛ مفيش بديل مناسب")
            )
            forms.append(self._withdraw_form(row, "withdraw-removal", "اسحب الإبعاد بسبب — Withdraw removal"))
        elif row["kind"] != "equipment":
            ground_options = "".join(f"<option value='{key}'>{esc(label)}</option>" for key, label in GROUNDS.items())
            forms.append(f"""
<form method='post' action='/key-personnel/{row["id"]}/removal'>
<div class='grid'>
<div><label>سبب الإبعاد Ground (GCC 9.2) *</label>
<select name='ground' required>
<option value=''>اختر — choose</option>{ground_options}
</select></div>
<div><label>تاريخ الإبعاد Removal date *</label>
<input name='removal_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>البديل مناسب؟ Replacement appropriate? *</label>
<select name='replacement_appropriate' required>
<option value=''>اختر — choose</option>
<option value='yes'>أيوه، البديل مسمّى — yes, named below</option>
<option value='no'>لأ، مش مناسب — not appropriate</option>
</select></div>
<div><label>البديل Replacement</label><input name='replacement'></div>
</div>
<label>الوصف Description *</label>
<textarea name='description' rows='2' required></textarea>
<button class='secondary'>سجل الإبعاد — Record removal</button></form>""")
        forms.append(f"""
<form method='post' action='/key-personnel/{row["id"]}/correct'>
<div class='grid'>
<div><label>الاسم Name *</label><input name='name' value='{esc(row["name"])}' required></div>
<div><label>الدور Role *</label><input name='role' value='{esc(row["role"])}' required></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الاسم والدور — Correct name &amp; role</button></form>""")
        replaces = f" | بيحل محل replaces {esc(row['replaces'])}" if row["replaces"] else ""
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["name"])}</h2>
<p>{esc(KINDS[row["kind"]])} | {esc(row["role"])}<br>
المصدر Source: {esc(SOURCES[row["source"]])}{replaces}<br>
اتقترح Proposed: {esc(row["proposed_date"])} |
الحالة Status: <strong>{esc(row["status"])}</strong><br>
{"<br>".join(facts)}<br>
الوضع Standing: <strong>{esc(standing)}</strong></p>
{entry_card_tail("key-personnel", row, forms, "الغِ القيد بسبب — Cancel entry", "استرجع القيد بسبب — Restore entry")}"""

    @staticmethod
    def _withdraw_form(row: dict[str, Any], action: str, label: str) -> str:
        return withdraw_form("key-personnel", row, action, label)

    def create_key_personnel(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_key_personnel(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/key-personnel")
        self.store.audit(contract_id, "key_personnel", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/key-personnel")

    def key_personnel_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_key_personnel(entry_id)
        if not row:
            return error_page(["key personnel entry not found"], status=404)
        try:
            if action in _RECORD_ACTIONS:
                method, keys = _RECORD_ACTIONS[action]
                fields = {k: _first(form, k) for k in keys}
                getattr(self.store, method)(entry_id, fields)
            elif action in _WITHDRAW_ACTIONS:
                self.store.withdraw_key_personnel_fact(entry_id, _WITHDRAW_ACTIONS[action], _first(form, "reason"))
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_key_personnel_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown key personnel action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/key-personnel")
        self.store.audit(row["contract_id"], f"key_personnel_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/key-personnel")

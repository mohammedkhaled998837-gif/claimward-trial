"""Delays ordered by the Project Manager register page (SPD GCC 33.1)."""

from __future__ import annotations

from ..store_ordered_delays import ENTRY_FIELDS, SCOPES, ordered_delay_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page


class OrderedDelaysMixin(PageHost):
    def ordered_delays_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(
            self.store, contract_id, query, "ordered-delays", parse=True
        )
        if error is not None:
            return error
        rows = self.store.list_ordered_delays(contract_id)
        totals = self.store.ordered_delay_totals(contract_id)
        if as_of is None:
            as_of_note = (
                "<p>اختار تاريخ عرض as_of عشان أيام التأخير الجاري "
                "تتحسب؛ من غيره الجاري بيظهر ongoing من غير عدد أيام. "
                "(Choose an as_of date to count ongoing ordered-delay "
                "days; without one, ongoing is named with no day count.)</p>"
            )
        else:
            as_of_note = (
                f"<p>أيام الجاري محسوبة عند {as_of.isoformat()} — ongoing days counted at {as_of.isoformat()}.</p>"
            )
        blocks = []
        for row in rows:
            standing, _days = ordered_delay_standing(row, as_of)
            if row["resume_date"]:
                resume_text = f"استؤنف Resumed: {esc(row['resume_date'])} بمرجع by {esc(row['resume_reference'])}"
                resume_form = f"""
<form method='post' action='/ordered-delays/{row["id"]}/withdraw-resume'>
<input name='reason' placeholder='سبب سحب الاستئناف Reason' required>
<button class='secondary'>اسحب الاستئناف بسبب — Withdraw resume</button></form>"""
            else:
                resume_text = "لسه ما استؤنفش — not resumed yet (ongoing)"
                resume_form = f"""
<form method='post' action='/ordered-delays/{row["id"]}/resume'>
<div class='grid'>
<div><label>تاريخ الاستئناف Resume date *</label>
<input name='resume_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>مرجع تعليمات الاستئناف Resume reference *</label>
<input name='resume_reference' required></div>
</div>
<button class='secondary'>سجل الاستئناف — Record resume</button></form>"""
            action_name = "cancel" if row["status"] == "standing" else "restore"
            action_label = (
                "الغِ التعليمات بسبب — Cancel instruction"
                if action_name == "cancel"
                else "استرجع التعليمات بسبب — Restore instruction"
            )
            blocks.append(f"""
<div class='card'><h2>تأخير بأمر Ordered delay {esc(row["reference"])}</h2>
<p>{esc(SCOPES[row["scope"]])} |
تاريخ التعليمات Instruction date: {esc(row["instruction_date"])} |
متأخر من Delayed from: {esc(row["delayed_from"])} |
الحالة Status: <strong>{esc(row["status"])}</strong><br>
{esc(row["activity"])}<br>
{resume_text}<br>
الوضع Standing: <strong>{esc(standing)}</strong></p>
{resume_form}
<form method='post' action='/ordered-delays/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>""")
        body = f"""
<h1>التأخير بأمر مدير المشروع — Delays ordered by the Project Manager</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>مدير المشروع يقدر يأمر المقاول يأخر بدء أو تقدم أي نشاط في
الأعمال (GCC 33.1). سجّل كل تعليمات تأخير هنا بنوعها المختار
صراحة (بدء ولا تقدم) وتاريخها والنشاط ومن إمتى التأخير، وبعدين
تعليمات الاستئناف لما الشغل يرجع؛ أيام التأخير بأمر هي الفرق
بين تاريخ التأخير وتاريخ الاستئناف، واللي لسه ما استؤنفش بيظهر
ongoing وأيامه بتتحسب عند تاريخ عرض تختاره بس. المصدر: World
Bank SPD Small Works GCC 33.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Project Manager may instruct the Contractor to delay the
start or progress of any activity within the Works.)</p>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/ordered-delays'>
<label>تاريخ العرض As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>اعرض عند التاريخ — Show at date</button></form>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>استؤنفت Resumed</th>
<th>جارية Ongoing</th><th>أيام التأخير المستأنفة Resumed delay days</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["resumed"]}</td>
<td class='num'>{totals["ongoing"]}</td>
<td class='num'>{totals["resumed_days"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش تعليمات تأخير — no ordered-delay instructions yet.</p>"}
<div class='card'><h2>تعليمات تأخير جديدة — New delay instruction</h2>
<form method='post' action='/contracts/{contract_id}/ordered-delays'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>تاريخ التعليمات Instruction date *</label>
<input name='instruction_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>نوع التأخير Scope *</label>
<select name='scope' required>
<option value=''>اختر — choose</option>
<option value='start'>تأخير بدء النشاط — delay the start</option>
<option value='progress'>تأخير تقدم النشاط — delay the progress</option>
</select></div>
<div><label>متأخر من Delayed from *</label>
<input name='delayed_from' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
</div>
<label>النشاط Activity *</label>
<textarea name='activity' rows='3' required></textarea>
<button>سجل التعليمات — Record instruction</button></form></div>"""
        return page("التأخير بأمر مدير المشروع", body)

    def create_ordered_delay(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_ordered_delay(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/ordered-delays")
        self.store.audit(contract_id, "ordered_delay", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/ordered-delays")

    def ordered_delay_action(self, delay_id: int, form: Form, action: str) -> Response:
        row = self.store.get_ordered_delay(delay_id)
        if not row:
            return error_page(["ordered delay not found"], status=404)
        try:
            if action == "resume":
                fields = {k: _first(form, k) for k in ("resume_date", "resume_reference")}
                self.store.record_ordered_delay_resume(delay_id, fields)
            elif action == "withdraw-resume":
                self.store.withdraw_ordered_delay_resume(delay_id, _first(form, "reason"))
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_ordered_delay_status(delay_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown ordered delay action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/ordered-delays")
        self.store.audit(row["contract_id"], f"ordered_delay_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/ordered-delays")

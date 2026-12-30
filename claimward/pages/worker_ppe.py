"""Worker PPE and violations metric register page (SPD Appendix B(e)(ii))."""

from __future__ import annotations

from typing import Any

from ..store_worker_ppe import _COLUMNS, worker_ppe_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_METRIC_FIELDS = _COLUMNS
_FIELDS = ("reference", "reporting_period", *_METRIC_FIELDS)


def _metric_inputs() -> str:
    return """
<div><label>عدد العمال Number of workers *</label>
<input name='number_workers' required></div>
<div><label>ساعات العمل Work hours *</label>
<input name='work_hours' required></div>
<div><label>نسبة PPE الكاملة Full PPE percent *</label>
<input name='ppe_full_percent' required></div>
<div><label>نسبة PPE الجزئية Partial PPE percent *</label>
<input name='ppe_partial_percent' required></div>
<div><label>حالة المخالفات Violations state *</label>
<select name='violations_state' required>
<option value=''>اختر — choose</option>
<option value='observed'>اتلاحظت مخالفات — worker violations observed</option>
<option value='none'>مفيش مخالفات — no worker violations observed</option>
</select></div>
<div><label>المخالفات حسب النوع Violations by type</label>
<input name='violations_by_type'></div>
<div><label>التحذيرات Warnings given *</label>
<input name='warnings_given' required></div>
<div><label>التحذيرات المتكررة Repeat warnings given *</label>
<input name='repeat_warnings' required></div>
<div><label>حالة المتابعة Follow-up state *</label>
<select name='follow_up_state' required>
<option value=''>اختر — choose</option>
<option value='taken'>اتاخدت إجراءات متابعة — follow-up actions taken</option>
<option value='not_yet'>المتابعة لسه ما اتسجلتش — follow-up not yet recorded</option>
<option value='none'>مفيش متابعة تتاخد — no follow-up actions to take (if any)</option>
</select></div>
<div><label>إجراءات المتابعة Follow-up actions</label>
<input name='follow_up_actions'></div>"""


class WorkerPpeMixin(PageHost):
    def worker_ppe_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_worker_ppe(contract_id)
        totals = self.store.worker_ppe_totals(contract_id)
        blocks = [self._worker_ppe_block(row) for row in rows]
        body = f"""
<h1>العمال وPPE والمخالفات — Workers, PPE and violations</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>الإشراف على الصحة والسلامة في تقارير التقدم: عدد العمال
وساعات العمل ومقياس استخدام PPE (نسبة العمال بـPPE كاملة
وجزئية وغيره) ومخالفات العمال الملاحظة حسب نوع المخالفة
(PPE أو غيره) والتحذيرات والتحذيرات المتكررة وإجراءات
المتابعة المتاخدة إن وجدت (Appendix B(e)(ii)). كل سجل فترة
تقرير واحدة: المرجع وفترة التقرير بيتكتبوا زي ما هما، وعدد
العمال واحد على الأقل وساعات العمل من صفر، ونسبتا PPE
الكاملة والجزئية كل واحدة من صفر لمية ومجموعهما فوق مية
بيترفض بالاسم، ونسبة اللي من غير PPE كاملة ولا جزئية
بتتحسب مية ناقص النسبتين ومفيش حاجة بتتخترع. حالة
المخالفات صريحة من غير افتراضي: اتلاحظت بأنواعها زي ما
اتكتبت، أو مفيش مخالفات من غير نص. التحذيرات المتكررة فوق
التحذيرات بتترفض بالاسم. حالة المتابعة صريحة: اتاخدت
بنصها وبتقف بس طول ما فيه تحذيرات؛ أو لسه ما اتسجلتش من
غير نص وبتتمسّى كده ضد البند والبند ما قالش فترة فمفيش
فترة بتتخترع؛ أو مفيش متابعة تتاخد من غير نص وبتقف بس
لما مفيش تحذيرات. نسب PPE ما بتتجمعش عبر الفترات.
المصدر: World Bank SPD Small Works Appendix B(e)(ii)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Health and safety supervision: number of workers, work
hours, metric of PPE use (percentage of workers with full
personal protection equipment (PPE), partial, etc.), worker
violations observed (by type of violation, PPE or
otherwise), warnings given, repeat warnings given,
follow-up actions taken (if any), Appendix B(e)(ii).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>عمال Workers</th>
<th>ساعات Work hours</th><th>مخالفات Observed</th>
<th>مفيش None</th><th>تحذيرات Warnings</th>
<th>متكررة Repeat</th><th>متابعة Taken</th>
<th>لسه Not yet</th><th>مفيش متابعة None</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["workers"]}</td>
<td class='num'>{totals["work_hours"]}</td>
<td class='num'>{totals["observed"]}</td>
<td class='num'>{totals["none"]}</td>
<td class='num'>{totals["warnings"]}</td>
<td class='num'>{totals["repeat_warnings"]}</td>
<td class='num'>{totals["taken"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["follow_none"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات عمال وPPE — no worker PPE records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/worker-ppe'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>فترة التقرير Reporting period *</label>
<input name='reporting_period' required></div>
{_metric_inputs()}
</div>
<button>سجل — Record worker PPE metric</button></form></div>"""
        return page("العمال وPPE والمخالفات", body)

    def _worker_ppe_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["reporting_period"])}</h2>
<p>العمال Workers: {row["number_workers"]}، الساعات
Work hours: {row["work_hours"]}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(worker_ppe_standing(row))}</strong></p>
<form method='post' action='/worker-ppe/{row["id"]}/correct'>
<div class='grid'>
{_metric_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح المقياس — Correct metric</button></form>
<form method='post' action='/worker-ppe/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_worker_ppe(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_worker_ppe(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/worker-ppe")
        self.store.audit(contract_id, "worker_ppe", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/worker-ppe")

    def worker_ppe_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_worker_ppe(entry_id)
        if not row:
            return error_page(["worker PPE entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_METRIC_FIELDS, "reason")}
                self.store.correct_worker_ppe(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_worker_ppe_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown worker PPE action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/worker-ppe")
        self.store.audit(row["contract_id"], f"worker_ppe_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/worker-ppe")

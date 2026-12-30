"""Progress report ES metrics register page (SPD GCC 30.4)."""

from __future__ import annotations

from typing import Any

from ..store_progress_es_metrics import (
    CYBER_PCC_STATES,
    ENTRY_FIELDS,
    ES_BASES,
    ES_STATES,
    progress_es_metrics_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = (
    "es_state",
    "es_detail",
    "cyber_pcc_state",
    "cyber_compliance_status",
    "cyber_foreseeable_risk",
    "cyber_mitigation",
    "reason",
)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


class ProgressEsMetricsMixin(PageHost):
    def progress_es_metrics_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_progress_es_metrics(contract_id)
        totals = self.store.progress_es_metrics_totals(contract_id)
        blocks = [self._report_block(row) for row in rows]
        body = f"""
<h1>مقاييس ES في تقرير التقدم — Progress report ES metrics</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>ما لم تقل المواصفات غير كده، كل تقرير تقدم لازم يضمّن
مقاييس البيئة والمجتمع (ES) اللي في Appendix B. ولو مذكور في
PCC، التقرير يضمّن حالة الالتزام بإدارة مخاطر الأمن
السيبراني وأي خطر سيبراني متوقع وتخفيفه. الأساس بيتختار
صراحة من غير افتراضي ومرجع المواصفات بيتكتب زي ما هو ومفيش
مقياس بيتخترع، و«لسه ما اتضمّنتش» بتتمسّى ضد GCC 30.4.
المصدر: World Bank SPD Small Works GCC 30.4
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Unless otherwise stated in the Specification, each progress
report shall include the ES metrics set out in Appendix B; if
stated in the PCC, it shall include cyber security compliance
status and any foreseeable risk and mitigation, GCC 30.4.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>Appendix B</th>
<th>المواصفات غير كده Specification otherwise</th>
<th>اتضمّنت Included</th><th>لسه Not yet</th>
<th>سايبر مذكور Cyber stated</th>
<th>سايبر مش مذكور Cyber not stated</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["appendix_b"]}</td>
<td class='num'>{totals["specification_otherwise"]}</td>
<td class='num'>{totals["included"]}</td>
<td class='num'>{totals["not_yet"]}</td>
<td class='num'>{totals["cyber_stated"]}</td>
<td class='num'>{totals["cyber_not_stated"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش تقارير — no progress reports yet.</p>"}
<div class='card'><h2>تقرير تقدم جديد — New progress report check</h2>
<form method='post' action='/contracts/{contract_id}/progress-es-metrics'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>فترة التقرير Report period *</label>
<input name='report_period' required></div>
<div><label>تاريخ التقرير Report date *</label>
<input name='report_date' type='date' required></div>
<div><label>أساس ES — ES basis *</label>
<select name='es_basis' required>
<option value=''>اختر — choose</option>{_options(ES_BASES)}
</select></div>
<div><label>مرجع المواصفات Specification reference</label>
<input name='specification_reference'></div>
<div><label>حالة ES — ES state *</label>
<select name='es_state' required>
<option value=''>اختر — choose</option>{_options(ES_STATES)}
</select></div>
<div><label>تفصيل المقاييس Metrics detail</label>
<input name='es_detail'></div>
<div><label>السايبر في PCC — Cyber in PCC *</label>
<select name='cyber_pcc_state' required>
<option value=''>اختر — choose</option>{_options(CYBER_PCC_STATES)}
</select></div>
<div><label>حالة الالتزام Compliance status</label>
<input name='cyber_compliance_status'></div>
<div><label>الخطر المتوقع Foreseeable risk</label>
<input name='cyber_foreseeable_risk'></div>
<div><label>التخفيف Mitigation</label>
<input name='cyber_mitigation'></div>
</div>
<button>سجل — Record report</button></form></div>"""
        return page("مقاييس ES في تقرير التقدم", body)

    def _report_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["report_period"])}</h2>
<p>{esc(ES_BASES.get(row["es_basis"], row["es_basis"]))}
{esc(row["specification_reference"])}<br>
تاريخ التقرير Report date: {esc(row["report_date"])}<br>
ES: {esc(ES_STATES.get(row["es_state"], row["es_state"]))}
{esc(row["es_detail"])}<br>
السايبر Cyber: {esc(CYBER_PCC_STATES.get(row["cyber_pcc_state"], row["cyber_pcc_state"]))}
{esc(row["cyber_compliance_status"])} {esc(row["cyber_foreseeable_risk"])}
{esc(row["cyber_mitigation"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(progress_es_metrics_standing(row))}</strong></p>
<form method='post' action='/progress-es-metrics/{row["id"]}/correct'>
<div class='grid'>
<div><label>حالة ES — ES state *</label>
<select name='es_state' required>
<option value=''>اختر — choose</option>{_options(ES_STATES)}
</select></div>
<div><label>تفصيل المقاييس Metrics detail</label>
<input name='es_detail'></div>
<div><label>السايبر في PCC — Cyber in PCC *</label>
<select name='cyber_pcc_state' required>
<option value=''>اختر — choose</option>{_options(CYBER_PCC_STATES)}
</select></div>
<div><label>حالة الالتزام Compliance status</label>
<input name='cyber_compliance_status'></div>
<div><label>الخطر المتوقع Foreseeable risk</label>
<input name='cyber_foreseeable_risk'></div>
<div><label>التخفيف Mitigation</label>
<input name='cyber_mitigation'></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الحالات — Correct states</button></form>
<form method='post' action='/progress-es-metrics/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_progress_es_metrics(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_progress_es_metrics(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/progress-es-metrics")
        self.store.audit(contract_id, "progress_es_metrics", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/progress-es-metrics")

    def progress_es_metrics_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_progress_es_metrics(entry_id)
        if not row:
            return error_page(["progress ES metrics entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_progress_es_metrics(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_progress_es_metrics_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown progress ES metrics action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/progress-es-metrics")
        self.store.audit(row["contract_id"], f"progress_es_metrics_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/progress-es-metrics")

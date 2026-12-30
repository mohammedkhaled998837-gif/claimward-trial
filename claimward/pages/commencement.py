"""Commencement and approved Program register page (SPD GCC 16.1)."""

from __future__ import annotations

from typing import Any

from ..store_commencement import (
    COMMENCEMENTS,
    ENTRY_FIELDS,
    PROGRAM_STATES,
    commencement_standing,
)
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect

_FIELDS = ENTRY_FIELDS

_CORRECT_FIELDS = (
    "program_state",
    "approval_reference",
    "approval_date",
    "commencement",
    "commenced_date",
    "reason",
)


def _options(choices: dict[str, str]) -> str:
    return "".join(f"<option value='{esc(key)}'>{esc(label)}</option>" for key, label in choices.items())


def _state_inputs() -> str:
    return f"""
<div><label>حالة البرنامج Program state *</label>
<select name='program_state' required>
<option value=''>اختر — choose</option>{_options(PROGRAM_STATES)}
</select></div>
<div><label>مرجع الاعتماد Approval reference</label>
<input name='approval_reference'></div>
<div><label>تاريخ الاعتماد Approval date</label>
<input name='approval_date' placeholder='YYYY-MM-DD'></div>
<div><label>بدء التنفيذ Commencement *</label>
<select name='commencement' required>
<option value=''>اختر — choose</option>{_options(COMMENCEMENTS)}
</select></div>
<div><label>تاريخ البدء الفعلي Commenced date</label>
<input name='commenced_date' placeholder='YYYY-MM-DD'></div>"""


class CommencementMixin(PageHost):
    def commencement_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_commencement(contract_id)
        totals = self.store.commencement_totals(contract_id)
        blocks = [self._commencement_block(row) for row in rows]
        body = f"""
<h1>بدء التنفيذ والبرنامج المعتمد — Commencement &amp; Program</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول يقدر يبدأ تنفيذ الأعمال في تاريخ البدء، وينفذها حسب
البرنامج اللي قدمه، محدّثًا باعتماد مدير المشروع، ويكملها في
تاريخ الإتمام المقصود (GCC 16.1). حالة البرنامج وبدء التنفيذ
بيتختاروا صراحة، والبدء بعد تاريخ البدء بيتمسّى بعدد الأيام
من غير ما يخترع إخلال، لأن البند ما حطش آخر يوم للبدء.
المصدر: World Bank SPD Small Works GCC 16.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor may commence execution of the Works on the
Start Date and shall carry out the Works in accordance with
the Program submitted by the Contractor, as updated with the
approval of the Project Manager, and complete them by the
Intended Completion Date.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>بدأت Commenced</th>
<th>لسه Not commenced</th><th>برنامج معتمد Program approved</th>
<th>مستنية اعتماد Awaiting approval</th>
<th>بدأت في تاريخ البدء On Start Date</th>
<th>بدأت بعده After Start Date</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["commenced"]}</td>
<td class='num'>{totals["not_commenced"]}</td>
<td class='num'>{totals["program_approved"]}</td>
<td class='num'>{totals["awaiting_approval"]}</td>
<td class='num'>{totals["on_start_date"]}</td>
<td class='num'>{totals["after_start_date"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات — no commencement entries yet.</p>"}
<div class='card'><h2>سجل جديد — New commencement entry</h2>
<form method='post' action='/contracts/{contract_id}/commencement'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>القطاع Section *</label><input name='section' required></div>
<div><label>تاريخ البدء Start Date *</label>
<input name='start_date' placeholder='YYYY-MM-DD' required></div>
<div><label>تاريخ الإتمام المقصود Intended Completion Date *</label>
<input name='intended_completion_date' placeholder='YYYY-MM-DD' required></div>
<div><label>مرجع البرنامج Program reference *</label>
<input name='program_reference' required></div>
<div><label>تاريخ تقديم البرنامج Program submitted date *</label>
<input name='program_submitted_date' placeholder='YYYY-MM-DD' required></div>
{_state_inputs()}
</div>
<button>سجل — Record commencement</button></form></div>"""
        return page("بدء التنفيذ والبرنامج المعتمد", body)

    def _commencement_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["section"])}</h2>
<p>تاريخ البدء Start Date: {esc(row["start_date"])} |
الإتمام المقصود Intended Completion: {esc(row["intended_completion_date"])}<br>
البرنامج Program: {esc(row["program_reference"])}
اتقدم submitted {esc(row["program_submitted_date"])} —
{esc(PROGRAM_STATES[row["program_state"]])}
{esc(row["approval_reference"])} {esc(row["approval_date"])}<br>
البدء Commencement: {esc(COMMENCEMENTS[row["commencement"]])}
{esc(row["commenced_date"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(commencement_standing(row))}</strong></p>
<form method='post' action='/commencement/{row["id"]}/correct'>
<div class='grid'>
{_state_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح الحالة — Correct state</button></form>
<form method='post' action='/commencement/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_commencement(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_commencement(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/commencement")
        self.store.audit(contract_id, "commencement", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/commencement")

    def commencement_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_commencement(entry_id)
        if not row:
            return error_page(["commencement entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in _CORRECT_FIELDS}
                self.store.correct_commencement(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_commencement_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown commencement action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/commencement")
        self.store.audit(row["contract_id"], f"commencement_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/commencement")

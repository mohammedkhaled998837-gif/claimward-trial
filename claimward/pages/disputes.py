"""Dispute procedure register page (SPD GCC 24.1-24.4)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..store_disputes import ENTRY_FIELDS, GROUNDS, OUTCOMES, PARTIES, dispute_cost, dispute_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page

_RECORD_ACTIONS = {
    "refer": ("record_dispute_referral", ("referral_date",)),
    "decide": ("record_dispute_decision", ("decision_date", "outcome", "summary")),
    "arbitrate": ("record_dispute_arbitration", ("party", "arbitration_date", "institution")),
    "cost": ("record_dispute_cost", ("hours", "hourly_rate", "expenses", "currency")),
}

_WITHDRAW_ACTIONS = {
    "withdraw-referral": "referral",
    "withdraw-decision": "decision",
    "withdraw-arbitration": "arbitration",
    "withdraw-cost": "cost",
}


class DisputesMixin(PageHost):
    def disputes_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(self.store, contract_id, query, "disputes", parse=True)
        if error is not None:
            return error
        rows = self.store.list_disputes(contract_id)
        totals = self.store.dispute_totals(contract_id)
        costs = self.store.dispute_cost_totals(contract_id)
        if as_of is None:
            as_of_note = (
                "<p>اختار تاريخ عرض as_of عشان التأخير والنهائية يتحكم "
                "عليهم؛ من غيره الوضع بيظهر بالمواعيد بس من غير عدد أيام "
                "تأخير. (Choose an as_of date to judge overdue and "
                "finality; without one, deadlines are named with no "
                "overdue day count.)</p>"
            )
        else:
            as_of_note = f"<p>الحكم عند {as_of.isoformat()} — judged at {as_of.isoformat()}.</p>"
        cost_rows = "".join(
            f"<tr><td>{esc(currency)}</td><td class='num'>{bucket['total']}</td>"
            f"<td class='num'>{bucket['each_half']}</td></tr>"
            for currency, bucket in sorted(costs.items())
        )
        blocks = []
        for row in rows:
            blocks.append(self._dispute_block(row, as_of))
        body = f"""
<h1>إجراءات المنازعات — Procedure for disputes</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>لو المقاول شايف قرار مدير المشروع خارج سلطته أو خاطئ، القرار
بيتحال للمحكّم (Adjudicator) خلال 14 يوم من إخطار قرار مدير
المشروع (GCC 24.1)، والمحكّم بيقرر كتابة خلال 28 يوم من استلام
إخطار المنازعة (GCC 24.2). أتعاب المحكّم بالساعة بسعر الشروط
الخاصة PCC زائد المصروفات القابلة للاسترداد، والتكلفة بتتقسم
بالنص بين المالك والمقاول مهما كان القرار؛ وأي طرف يقدر يحيل
قرار المحكّم للتحكيم خلال 28 يوم، ولو محدش أحال بيبقى القرار
نهائي وملزم (GCC 24.3)، والتحكيم عند الجهة والمكان المسميين في
PCC (GCC 24.4). سجّل كل منازعة هنا بسببها المختار صراحة، وبعدين
الإحالة والقرار والتحكيم والتكلفة لما يحصلوا؛ المتأخر بيتمسى
بأيام تأخيره وهو واقعة متسجلة مش مرفوضة.
المصدر: World Bank SPD Small Works GCC 24.1–24.4
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(A PM decision believed outside the PM's authority or wrongly
taken is referred to the Adjudicator within 14 days; the
Adjudicator decides in writing within 28 days; the hourly PCC
cost plus expenses is divided equally; either party may refer
the decision to arbitration within 28 days.)</p>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/disputes'>
<label>تاريخ العرض As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>اعرض عند التاريخ — Show at date</button></form>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>لسه ما اتحالتش Not referred</th>
<th>مستنية قرار المحكّم Awaiting decision</th><th>اتقررت Decided</th>
<th>في التحكيم In arbitration</th><th>إحالة متأخرة Late referral</th>
<th>قرار متأخر Late decision</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["not_referred"]}</td>
<td class='num'>{totals["awaiting_decision"]}</td>
<td class='num'>{totals["decided"]}</td>
<td class='num'>{totals["in_arbitration"]}</td>
<td class='num'>{totals["late_referral"]}</td>
<td class='num'>{totals["late_decision"]}</td></tr></table>
<table><tr><th>عملة تكلفة المحكّم Cost currency</th>
<th>الإجمالي Total</th><th>نص كل طرف Each party half</th></tr>
{cost_rows or "<tr><td colspan='3'>لسه مفيش تكلفة متسجلة — no cost recorded yet.</td></tr>"}
</table></div>
{"".join(blocks) or "<p>لسه مفيش منازعات — no disputes yet.</p>"}
<div class='card'><h2>منازعة جديدة — New dispute</h2>
<form method='post' action='/contracts/{contract_id}/disputes'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>مرجع قرار مدير المشروع PM decision reference *</label>
<input name='pm_decision_reference' required></div>
<div><label>تاريخ إخطار قرار مدير المشروع PM decision notified *</label>
<input name='pm_decision_notified_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>السبب Ground *</label>
<select name='ground' required>
<option value=''>اختر — choose</option>
<option value='outside_authority'>خارج سلطة مدير المشروع — outside the PM's authority</option>
<option value='wrongly_taken'>قرار خاطئ — wrongly taken</option>
</select></div>
</div>
<label>الوصف Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>سجل المنازعة — Record dispute</button></form></div>"""
        return page("إجراءات المنازعات", body)

    def _dispute_block(self, row: dict[str, Any], as_of: date | None) -> str:
        standing = dispute_standing(row, as_of)
        facts = []
        forms = []
        if row["referral_date"]:
            facts.append(f"أُحيلت للمحكّم Referred to the Adjudicator: {esc(row['referral_date'])}")
            forms.append(self._withdraw_form(row, "withdraw-referral", "اسحب الإحالة بسبب — Withdraw referral"))
        else:
            facts.append("لسه ما أُحيلتش للمحكّم — not referred to the Adjudicator yet")
            forms.append(f"""
<form method='post' action='/disputes/{row["id"]}/refer'>
<label>تاريخ الإحالة للمحكّم Referral date *</label>
<input name='referral_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required>
<button class='secondary'>سجل الإحالة — Record referral</button></form>""")
        if row["decision_date"]:
            facts.append(
                f"قرار المحكّم Adjudicator decision: {esc(row['decision_date'])} "
                f"({esc(OUTCOMES[row['outcome']])}) — {esc(row['summary'])}"
            )
            forms.append(self._withdraw_form(row, "withdraw-decision", "اسحب القرار بسبب — Withdraw decision"))
        else:
            facts.append("لسه مفيش قرار محكّم — no Adjudicator decision yet")
            forms.append(f"""
<form method='post' action='/disputes/{row["id"]}/decide'>
<div class='grid'>
<div><label>تاريخ قرار المحكّم Decision date *</label>
<input name='decision_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>النتيجة Outcome *</label>
<select name='outcome' required>
<option value=''>اختر — choose</option>
<option value='pm_decision_upheld'>قرار مدير المشروع قائم — PM decision upheld</option>
<option value='pm_decision_overturned'>قرار مدير المشروع اتلغى — PM decision overturned</option>
<option value='other'>نتيجة أخرى — other outcome</option>
</select></div>
</div>
<label>ملخص القرار المكتوب Written decision summary *</label>
<textarea name='summary' rows='2' required></textarea>
<button class='secondary'>سجل القرار — Record decision</button></form>""")
        if row["arbitration_date"]:
            facts.append(
                f"أُحيلت للتحكيم Referred to arbitration: {esc(row['arbitration_date'])} "
                f"من by {esc(PARTIES[row['arbitration_party']])} "
                f"عند at {esc(row['arbitration_institution'])}"
            )
            forms.append(
                self._withdraw_form(row, "withdraw-arbitration", "اسحب إحالة التحكيم بسبب — Withdraw arbitration")
            )
        else:
            facts.append("لسه مفيش إحالة تحكيم — no arbitration referral yet")
            forms.append(f"""
<form method='post' action='/disputes/{row["id"]}/arbitrate'>
<div class='grid'>
<div><label>الطرف المحيل Referring party *</label>
<select name='party' required>
<option value=''>اختر — choose</option>
<option value='employer'>المالك — Employer</option>
<option value='contractor'>المقاول — Contractor</option>
</select></div>
<div><label>تاريخ إحالة التحكيم Arbitration referral date *</label>
<input name='arbitration_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
<div><label>جهة ومكان التحكيم في PCC Institution &amp; place (PCC) *</label>
<input name='institution' required></div>
</div>
<button class='secondary'>سجل إحالة التحكيم — Record arbitration referral</button></form>""")
        cost = dispute_cost(row)
        if cost is not None:
            total, half = cost
            facts.append(
                f"تكلفة المحكّم Adjudicator cost: {esc(row['cost_hours'])} h × "
                f"{esc(row['cost_hourly_rate'])} + {esc(row['cost_expenses'])} "
                f"مصروفات expenses = {total} {esc(row['cost_currency'])}، "
                f"نص كل طرف each party half {half} {esc(row['cost_currency'])}"
            )
            forms.append(self._withdraw_form(row, "withdraw-cost", "اسحب التكلفة بسبب — Withdraw cost"))
        else:
            facts.append("لسه مفيش تكلفة محكّم متسجلة — no Adjudicator cost recorded yet")
            forms.append(f"""
<form method='post' action='/disputes/{row["id"]}/cost'>
<div class='grid'>
<div><label>ساعات المحكّم Hours *</label><input name='hours' required></div>
<div><label>سعر الساعة في PCC Hourly rate (PCC) *</label>
<input name='hourly_rate' required></div>
<div><label>المصروفات Expenses (اكتب 0 لو مفيش) *</label>
<input name='expenses' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
</div>
<button class='secondary'>سجل التكلفة — Record cost</button></form>""")
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ المنازعة بسبب — Cancel dispute"
            if action_name == "cancel"
            else "استرجع المنازعة بسبب — Restore dispute"
        )
        return f"""
<div class='card'><h2>منازعة Dispute {esc(row["reference"])}</h2>
<p>قرار مدير المشروع PM decision {esc(row["pm_decision_reference"])} |
أُخطر Notified: {esc(row["pm_decision_notified_date"])} |
{esc(GROUNDS[row["ground"]])} |
الحالة Status: <strong>{esc(row["status"])}</strong><br>
{esc(row["description"])}<br>
{"<br>".join(facts)}<br>
الوضع Standing: <strong>{esc(standing)}</strong></p>
{"".join(forms)}
<form method='post' action='/disputes/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    @staticmethod
    def _withdraw_form(row: dict[str, Any], action: str, label: str) -> str:
        return f"""
<form method='post' action='/disputes/{row["id"]}/{action}'>
<input name='reason' placeholder='سبب السحب Reason' required>
<button class='secondary'>{label}</button></form>"""

    def create_dispute(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_dispute(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/disputes")
        self.store.audit(contract_id, "dispute", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/disputes")

    def dispute_action(self, dispute_id: int, form: Form, action: str) -> Response:
        row = self.store.get_dispute(dispute_id)
        if not row:
            return error_page(["dispute not found"], status=404)
        try:
            if action in _RECORD_ACTIONS:
                method, keys = _RECORD_ACTIONS[action]
                fields = {k: _first(form, k) for k in keys}
                getattr(self.store, method)(dispute_id, fields)
            elif action in _WITHDRAW_ACTIONS:
                self.store.withdraw_dispute_fact(dispute_id, _WITHDRAW_ACTIONS[action], _first(form, "reason"))
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_dispute_status(dispute_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown dispute action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/disputes")
        self.store.audit(row["contract_id"], f"dispute_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/disputes")

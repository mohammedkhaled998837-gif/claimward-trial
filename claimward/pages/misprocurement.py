"""Misprocurement declaration page (Appendix A 2.2(c))."""

from __future__ import annotations

from typing import Any

from ..store_misprocurement import misprocurement_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import practice_select

_FIELDS = (
    "reference",
    "determined_on",
    "representative",
    "representative_of",
    "practice",
    "phase",
    "borrower_action",
    "action_details",
    "failure_details",
    "outcome",
    "bank_action",
    "basis",
)
_CORRECT_FIELDS = _FIELDS[1:]


def _entry_inputs() -> str:
    return (
        """
<div><label>تاريخ القرار Determined on *</label>
<input name='determined_on' required></div>
<div><label>الممثل Representative *</label>
<input name='representative' required></div>
<div><label>ممثل مين Representative of *</label>
<select name='representative_of' required>
<option value=''>اختر — choose</option>
<option value='borrower'>المقترض — Borrower</option>
<option value='proceeds_recipient'>مستلم حصيلة القرض — recipient of loan proceeds</option>
</select></div>
"""
        + practice_select()
        + "\n"
        + """<div><label>المرحلة Phase *</label>
<select name='phase' required>
<option value=''>اختر — choose</option>
<option value='procurement'>الشراء — procurement process</option>
<option value='selection'>الاختيار — selection</option>
<option value='execution'>تنفيذ العقد — contract execution</option>
</select></div>
<div><label>إجراء المقترض Borrower action *</label>
<select name='borrower_action' required>
<option value=''>اختر — choose</option>
<option value='timely_appropriate'>في وقته ومناسب — timely and appropriate</option>
<option value='not_taken'>ما اتاخدش — not taken</option>
</select></div>
<div><label>تفاصيل الإجراء Action details</label>
<input name='action_details'></div>
<div><label>تفاصيل عدم الإجراء Failure details</label>
<input name='failure_details'></div>
<div><label>النتيجة Outcome *</label>
<select name='outcome' required>
<option value=''>اختر — choose</option>
<option value='declared'>اتعلن سوء شراء — misprocurement declared</option>
<option value='not_declared'>ما اتعلنش — not declared</option>
</select></div>
<div><label>إجراء البنك Bank action</label>
<input name='bank_action'></div>
<div><label>الأساس Basis</label>
<input name='basis'></div>"""
    )


class MisprocurementMixin(PageHost):
    def misprocurement_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_misprocurement(contract_id)
        totals = self.store.misprocurement_totals(contract_id)
        blocks = [self._misprocurement_block(row) for row in rows]
        body = f"""
<h1>إعلان سوء الشراء — Misprocurement declaration</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>البنك يقدر، غير العلاجات القانونية في الاتفاقية
القانونية، ياخد إجراءات مناسبة تانية منها إعلان سوء
الشراء، لو قرر في أي وقت إن ممثلي المقترض أو مستلم أي
جزء من حصيلة القرض عملوا ممارسات فساد أو احتيال أو
تواطؤ أو إكراه أو عرقلة أثناء الشراء أو الاختيار أو
تنفيذ العقد، من غير ما المقترض ياخد إجراء في وقته
ومناسب يرضي البنك، ومنه إنه ما بلّغش البنك في وقته لما
عرف (Appendix A 2.2(c)). كل سجل قرار واحد: المرجع
والتاريخ والممثل بيتكتبوا زي ما هما. ممثل مين والممارسة
والمرحلة وإجراء المقترض والنتيجة صريحين من غير
افتراضي، وخانات الاختيار التاني بتترفض، والإعلان بس
لما إجراء المقترض ما اتاخدش.
المصدر: World Bank SPD Small Works Appendix A 2.2(c)
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(In addition to the legal remedies in the Legal Agreement,
the Bank may take other appropriate actions, including
declaring misprocurement, if representatives of the
Borrower or of a recipient of loan proceeds engaged in
corrupt, fraudulent, collusive, coercive, or obstructive
practices during procurement, selection and/or execution,
without timely and appropriate Borrower action satisfactory
to the Bank, Appendix A 2.2(c).)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th><th>اتعلن Declared</th>
<th>ما اتعلنش Not declared</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["declared"]}</td>
<td class='num'>{totals["not_declared"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش سجلات سوء شراء — no misprocurement records yet.</p>"}
<div class='card'><h2>سجل جديد — New record</h2>
<form method='post' action='/contracts/{contract_id}/misprocurement'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
{_entry_inputs()}
</div>
<button>سجل — Record determination</button></form></div>"""
        return page("إعلان سوء الشراء — Misprocurement", body)

    def _misprocurement_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = (
            "الغِ السجل بسبب — Cancel entry" if action_name == "cancel" else "استرجع السجل بسبب — Restore entry"
        )
        return f"""
<div class='card'><h2>{esc(row["reference"])}</h2>
<p>تاريخ القرار Determined on: {esc(row["determined_on"])}<br>
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوضع Standing: <strong>{esc(misprocurement_standing(row))}</strong></p>
<form method='post' action='/misprocurement/{row["id"]}/correct'>
<div class='grid'>
{_entry_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح السجل — Correct determination</button></form>
<form method='post' action='/misprocurement/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_misprocurement(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_misprocurement(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/misprocurement")
        self.store.audit(contract_id, "misprocurement", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/misprocurement")

    def misprocurement_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_misprocurement(entry_id)
        if not row:
            return error_page(["misprocurement entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_misprocurement(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_misprocurement_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown misprocurement action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/misprocurement")
        self.store.audit(row["contract_id"], f"misprocurement_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/misprocurement")

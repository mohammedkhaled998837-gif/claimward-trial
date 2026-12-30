"""Preliminaries screen: fixed vs time-related items."""

from __future__ import annotations

import csv
import io
from typing import Any

from ..store_preliminaries import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect

_KIND_AR = {
    "fixed": "ثابت — fixed (claimed in full)",
    "time_related": "مرتبط بالزمن — time-related (by elapsed period)",
}

_FIELDS = ENTRY_FIELDS


class PreliminariesMixin(PageHost):
    def preliminaries_page(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_preliminaries(contract_id)
        totals = self.store.preliminaries_totals(contract_id)
        over = ""
        if totals["over_period_refs"]:
            over = (
                "<p class='warn'>المنقضي عدّى مدة التسعير والمستحق مقفول عند "
                "المبلغ كله — over the priced period, earned capped at the "
                "full amount: " + esc(", ".join(totals["over_period_refs"])) + "</p>"
            )
        blocks = []
        for r in rows:
            period = ""
            if r["kind"] == "time_related":
                period = (
                    f"المدة المنقضية Elapsed: {r['elapsed_days']} من {r['total_days']} يوم"
                    f"{' (عدّى المدة — over period)' if r['over_period'] else ''} | "
                )
            if r["status"] == "standing":
                correct = ""
                if r["kind"] == "time_related":
                    correct = f"""
<form method='post' action='/preliminaries/{r["id"]}/correct'>
<input name='elapsed_days' placeholder='منقضي مصحح — corrected elapsed days' required>
<input name='reason' placeholder='سبب التصحيح' required>
<button class='secondary'>صحّح بسبب — Correct</button></form>"""
                forms = (
                    correct
                    + f"""
<form method='post' action='/preliminaries/{r["id"]}/cancel'>
<input name='reason' placeholder='سبب الإلغاء' required>
<button class='secondary'>الغي بسبب — Cancel</button></form>"""
                )
            else:
                forms = f"""
<form method='post' action='/preliminaries/{r["id"]}/restore'>
<input name='reason' placeholder='سبب الاسترجاع' required>
<button class='secondary'>استرجع بسبب — Restore</button></form>"""
            blocks.append(f"""
<div class='card'><h2>{esc(r["reference"])} — {esc(r["description"])}</h2>
<p>النوع Kind: <strong>{_KIND_AR[r["kind"]]}</strong>
{f" (ملغي — {esc(r['status'])})" if r["status"] != "standing" else ""}<br>
{period}المبلغ Amount: {esc(r["amount"])} |
المستحق Earned: {r["earned"]} ({r["earned_pct"]}%) |
الباقي Remaining: {r["remaining"]}</p>
{forms}
<p><small>{esc(r["history"])}</small></p></div>""")
        body = f"""
<h1>البنود التمهيدية — Preliminaries</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a> |
<a href='/contracts/{contract_id}/preliminaries.csv'>تصدير CSV — Export</a></p>
<p>بنود التمهيديات نوعين: ثابت (تجهيز، تأمينات) بيُستحق كله مرة
واحدة، ومرتبط بالزمن (طاقم موقع، كرفانات، ونش) بيُستحق بنسبة المدة
المنقضية من المدة اللي سعره مغطيها. النوع والمبلغ والمدتين بيكتبهم
المهندس من تسعير العقد — البرنامج ما بيخترعش نوع ولا مبلغ ولا مدة،
والخانة الفاضية بتترفض باسمها، والبند الثابت مالوش مدة فخاناتها
تتساب فاضية. لو المنقضي عدّى مدة التسعير المستحق بيقف عند المبلغ
كله ويتمسّى، ومابيتحسبش مرتين. تصحيح المنقضي والإلغاء والاسترجاع
بسبب والتاريخ محفوظ.
(Fixed preliminaries are earned in full; time-related ones earn
amount times elapsed over total days, capped at the full amount.
Kind, amount and both day counts are written by the user.)</p>
<p>واقفة Standing: {totals["standing"]} |
ملغية Cancelled: {totals["cancelled"]} |
المبلغ Amount: {totals["amount"]} |
المستحق Earned: {totals["earned"]} |
الباقي Remaining: {totals["remaining"]}<br>
ثابت Fixed: مبلغ {totals["fixed_amount"]}، مستحق {totals["fixed_earned"]} |
مرتبط بالزمن Time-related: مبلغ {totals["time_amount"]}،
مستحق {totals["time_earned"]}</p>
{over}
{"".join(blocks) or "<p>لسه مفيش بنود تمهيدية مسجلة.</p>"}
<div class='card'><h2>بند تمهيدي جديد — New preliminaries item</h2>
<form method='post' action='/contracts/{contract_id}/preliminaries'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>الوصف Description *</label>
<input name='description' placeholder='طاقم الموقع — site staff' required></div>
<div><label>النوع Kind *</label><select name='kind' required>
<option value=''>اختار — choose</option>
<option value='fixed'>ثابت — fixed</option>
<option value='time_related'>مرتبط بالزمن — time-related</option>
</select></div>
<div><label>المبلغ Amount *</label><input name='amount' required></div>
<div><label>مدة التسعير بالأيام Total days (للزمني)</label>
<input name='total_days' placeholder='سيبها فاضية للثابت — blank for fixed'></div>
<div><label>المنقضي بالأيام Elapsed days (للزمني)</label>
<input name='elapsed_days' placeholder='سيبها فاضية للثابت — blank for fixed'></div>
</div><button>سجل البند — Record</button></form></div>"""
        return page("البنود التمهيدية", body)

    def create_preliminary(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_preliminary(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/preliminaries")
        self.store.audit(contract_id, "preliminaries", f"{fields['reference']} {fields['kind']}")
        return redirect(f"/contracts/{contract_id}/preliminaries")

    def preliminary_action(self, record_id: int, form: Form, action: str) -> Response:
        record = self.store.get_preliminary(record_id)
        if not record:
            return error_page(["preliminaries item not found"], status=404)
        back = f"/contracts/{record['contract_id']}/preliminaries"
        try:
            if action == "correct":
                self.store.correct_preliminary(
                    record_id,
                    {k: _first(form, k) for k in ("elapsed_days", "reason")},
                )
            elif action == "cancel":
                self.store.set_preliminary_status(record_id, "cancelled", _first(form, "reason"))
            elif action == "restore":
                self.store.set_preliminary_status(record_id, "standing", _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown preliminaries action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], back)
        self.store.audit(record["contract_id"], f"preliminaries_{action}", record["reference"])
        return redirect(back)

    def preliminaries_csv(self, contract_id: int) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "reference",
                "description",
                "kind",
                "amount",
                "total_days",
                "elapsed_days",
                "earned",
                "earned_pct",
                "remaining",
                "over_period",
                "status",
            ]
        )
        for r in self.store.list_preliminaries(contract_id):
            writer.writerow(
                [
                    _safe_csv_cell(r["reference"]),
                    _safe_csv_cell(r["description"]),
                    r["kind"],
                    r["amount"],
                    "" if r["total_days"] is None else r["total_days"],
                    "" if r["elapsed_days"] is None else r["elapsed_days"],
                    str(r["earned"]),
                    str(r["earned_pct"]),
                    str(r["remaining"]),
                    "yes" if r["over_period"] else "no",
                    r["status"],
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=preliminaries-{contract_id}.csv"},
        )

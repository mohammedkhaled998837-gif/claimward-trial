"""Split from web.py without behavior change."""

from __future__ import annotations

from datetime import date, timedelta

from ..domain import (
    FINAL_CHECKLIST_ITEMS,
    RETENTION_RELEASE_MODES,
)
from ..domain_final import taking_over_deadline
from ..money import ZERO, fmt
from .common import Form, PageHost, Query, Response, _first, _select, error_page, esc, page, redirect


class FinalChecklistMixin(PageHost):
    def final_checklist_page(self, contract_id: int, query: Query) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        items = {r["item_key"]: r for r in self.store.list_final_checklist(contract_id)}
        blockers = self.store.final_checklist_blockers(contract_id)
        # A ticked item with a live blocker (it appeared after ticking)
        # does not count as settled: the page must not show complete
        # while unpaid/held/owed/open-event blockers are open.
        settled = sum(
            1 for key, r in items.items() if r["status"] in ("done", "not_applicable") and key not in blockers
        )
        blocker_html = ""
        if blockers:
            lines = "".join(f"<li>{esc(key)}: {esc(msg)}</li>" for key, msgs in blockers.items() for msg in msgs)
            blocker_html = (
                "<div class='warn'><strong>موانع حية مفتوحة — live "
                "blockers open; the checklist is not complete and "
                "these items cannot be marked done or not applicable "
                f"until settled:</strong><ul>{lines}</ul></div>"
            )
        as_of = (query.get("as_of") or "").strip()
        closing = ""
        if not as_of:
            closing = (
                "<p class='warn'>اختار تاريخ العرض عشان أرقام "
                "الإغلاق والساعة تتحسب — choose an as-of date; "
                "nothing is assumed.</p>"
            )
        else:
            try:
                as_of_date = date.fromisoformat(as_of)
            except ValueError:
                return error_page([f"as_of must be YYYY-MM-DD: {as_of}"], f"/contracts/{contract_id}/final-checklist")
            row = next(
                (
                    r
                    for r in self.store.portfolio(as_of, include_archived=True)["contracts"]
                    if r["contract"]["id"] == contract_id
                ),
                None,
            )
            if row:
                cur = esc(contract["currency"])
                if row["retention_held"] > 0 and row["defects_end_date"]:
                    left = row["defects_days_left"]
                    when = (
                        f"باقي {left} يوم ({left} days left)"
                        if left >= 0
                        else f"عدّت من {-left} يوم ({-left} days overdue)"
                    )
                    defects_line = (
                        f"<p class='warn'>اللي بعد الحساب الختامي — "
                        f"after the final account: فترة ضمان العيوب "
                        f"بتخلص {esc(row['defects_end_date'])} "
                        f"(defects liability period ends "
                        f"{esc(row['defects_end_date'])}), {when}; "
                        f"المحتجز اللي لسه محتجَز retention still held "
                        f"{fmt(row['retention_held'])} {cur} بيتصرف "
                        f"بعدها بمستخلص صرف باقي المحتجز "
                        f"(retention-release claim after that date, "
                        f"SPD GCC 50.2).</p>"
                    )
                elif row["retention_held"] > 0:
                    defects_line = (
                        "<p class='warn'>محتجز لسه محتجَز retention "
                        f"still held {fmt(row['retention_held'])} {cur}، "
                        "وتاريخ انتهاء فترة الضمان مش محسوب: تاريخ "
                        "شهادة الإتمام أو فترة الضمان مش مسجلين — "
                        "defects end not computed; completion "
                        "certificate date or defects period not "
                        "recorded.</p>"
                    )
                else:
                    defects_line = ""
                open_defects = self.store.open_defect_notices(contract_id)
                if open_defects:
                    names = ", ".join(f"{d['number']} (deadline {d['repair_deadline']})" for d in open_defects)
                    defects_line += (
                        "<p class='warn'>عيوب مُبلَّغة واقفة — notified "
                        f"defect(s) still standing: {esc(names)}; فترة "
                        "الضمان ممتدة defects period extended (GCC 38) "
                        "وصرف باقي المحتجز واقف لحد اعتماد إصلاحها أو "
                        "خصم تكلفتها المقيّمة بسطر مسمى (GCC 50.2/39.1) "
                        "— see the defect notices register.</p>"
                    )
                closing = f"""
<div class='card'><h2>أرقام الإغلاق — Closing numbers at {esc(as_of)}</h2>
<table>
<tr><td>قيمة العقد النهائية المعدلة Final contract value (revised)</td>
<td class='num'>{fmt(row["revised"])} {cur}</td></tr>
<tr><td>المعتمد إجمالي Certified gross cumulative</td>
<td class='num'>{fmt(row["certified_gross"])} {cur}</td></tr>
<tr><td>صافي المعتمد المستحق Net certified payable</td>
<td class='num'>{fmt(row["net_payable"])} {cur}</td></tr>
<tr><td>المدفوع Paid</td><td class='num'>{fmt(row["paid"])} {cur}</td></tr>
<tr><td>الباقي Outstanding</td>
<td class='num'>{fmt(row["outstanding"])} {cur}</td></tr>
<tr><td>المحتجز لسه المحتجَز Retention still held</td>
<td class='num'>{fmt(row["retention_held"])} {cur}</td></tr>
<tr><td>رصيد الدفعة المقدمة Advance balance</td>
<td class='num'>{fmt(row["advance_outstanding"])} {cur}</td></tr>
<tr><td>غرامة التأخير التراكمية Delay damages cumulative</td>
<td class='num'>{fmt(row["damages"])} {cur}</td></tr>
<tr><td>مكافأة الإنهاء المبكر التراكمية Early-completion bonus cumulative (GCC 52.1)</td>
<td class='num'>{fmt(row.get("bonus") or ZERO)} {cur}</td></tr>
</table>
<p>الهوية Identity: net certified {fmt(row["net_payable"])} =
paid + outstanding ({fmt(row["paid"])} + {fmt(row["outstanding"])}).
شرط صرف المحتجز من إعدادات العقد: {
                    esc(
                        RETENTION_RELEASE_MODES.get(
                            contract["retention_release_mode"], contract["retention_release_mode"]
                        )
                    )
                }.</p>
{defects_line}
</div>"""
            fa = items["final_account"]
            if fa["recorded_date"] and ("SPD" in contract["rule_set"] or "World Bank" in contract["rule_set"]):
                submitted = date.fromisoformat(fa["recorded_date"])
                due = submitted + timedelta(days=56)
                if fa["pm_response_date"]:
                    clock = (
                        f"رد مدير المشروع PM {esc(fa['pm_response_kind'])} "
                        f"{esc(fa['pm_response_date'])}؛ آخر ميعاد "
                        f"56-day deadline {due.isoformat()}"
                    )
                else:
                    left = (due - as_of_date).days
                    clock = (
                        f"ساعة 56 يوم SPD GCC 59: آخر ميعاد {due.isoformat()} — باقي {left} يوم ({left} days left)"
                        if left >= 0
                        else f"ساعة 56 يوم SPD GCC 59: آخر ميعاد "
                        f"{due.isoformat()} — متأخر {-left} يوم "
                        f"({-left} days overdue)"
                    )
                closing += f"<p class='warn'>{clock}</p>"
            if "SPD" in contract["rule_set"] or "World Bank" in contract["rule_set"]:
                # GCC 58.1: the employer takes over the Site and the
                # Works within seven days of the completion
                # certificate. The deadline is derived only from the
                # certificate date recorded on the certified final
                # claim; a recorded taking-over date past it is shown
                # named as late, never refused or rewritten.
                finals = [
                    c for c in self.store.list_claims(contract_id) if c["status"] == "certified" and c["is_final"] == 1
                ]
                cert = str(finals[-1].get("completion_certificate_date") or "") if finals else ""
                deadline = taking_over_deadline(cert)
                if deadline is None:
                    taking = (
                        "استلام المالك Taking over (GCC 58.1): آخر ميعاد "
                        "مش محسوب — تاريخ شهادة الإتمام مش مسجل على "
                        "ختامي معتمد، ومفيش تاريخ متخمّن (deadline not "
                        "computed; completion certificate date not "
                        "recorded on a certified final claim)."
                    )
                else:
                    item = items["taking_over"]
                    recorded = item["recorded_date"] if item["status"] == "done" else ""
                    if recorded:
                        late = (date.fromisoformat(recorded) - deadline).days
                        outcome = (
                            f"اتسجل الاستلام {recorded} متأخر {late} يوم (recorded {recorded}, late by {late} days)"
                            if late > 0
                            else f"اتسجل الاستلام {recorded} جوه السبعة أيام "
                            f"(recorded {recorded}, within the seven days)"
                        )
                    else:
                        left = (deadline - as_of_date).days
                        outcome = (
                            f"لسه ما اتسجلش استلام — باقي {left} يوم ({left} days left)"
                            if left >= 0
                            else f"لسه ما اتسجلش استلام — متأخر {-left} يوم ({-left} days overdue)"
                        )
                    taking = (
                        f"استلام المالك Taking over (GCC 58.1): شهادة "
                        f"الإتمام {cert}، آخر ميعاد {deadline.isoformat()} "
                        f"(completion certificate {cert}, deadline "
                        f"{deadline.isoformat()}); {outcome}."
                    )
                closing += f"<p class='warn'>{taking}</p>"
        blocks = []
        for key, ar, en in FINAL_CHECKLIST_ITEMS:
            r = items[key]
            state = {"open": "مفتوح open", "done": "تم done", "not_applicable": "لا ينطبق not applicable"}[r["status"]]
            pm_fields = ""
            if key == "final_account":
                pm_fields = f"""
<div><label>رد مدير المشروع PM response</label>
{
                    _select(
                        "pm_response_kind",
                        [("certificate", "شهادة certificate"), ("corrections", "جدول تصحيحات schedule of corrections")],
                    )
                }</div>
<div><label>تاريخ الرد PM response date</label>
<input name='pm_response_date' placeholder='YYYY-MM-DD'></div>"""
            item_blockers = "".join(
                f"<p class='warn'>مانع حي Live blocker: {esc(msg)}</p>" for msg in blockers.get(key, [])
            )
            blocks.append(f"""
<div class='card'><h2>{esc(ar)} — {esc(en)}</h2>
{item_blockers}
<p>الحالة Status: <strong>{state}</strong>
{f"| الدليل Evidence: {esc(r['evidence_ref'])}" if r["evidence_ref"] else ""}
{f"| التاريخ Date: {esc(r['recorded_date'])}" if r["recorded_date"] else ""}
{f"| السبب Reason: {esc(r['reason'])}" if r["reason"] else ""}
{f"| رد PM: {esc(r['pm_response_kind'])} {esc(r['pm_response_date'])}" if r["pm_response_kind"] else ""}
</p>
<form method='post' action='/contracts/{contract_id}/final-checklist/{key}'>
<div class='grid'>
<div><label>الحالة الجديدة New status *</label>
{
                _select(
                    "status",
                    [
                        ("done", "تم بدليل done with evidence"),
                        ("not_applicable", "لا ينطبق بسبب not applicable with reason"),
                        ("open", "إعادة فتح بسبب reopen with reason"),
                    ],
                )
            }</div>
<div><label>مرجع الدليل Evidence reference</label>
<input name='evidence_ref'></div>
<div><label>التاريخ المسجل Recorded date</label>
<input name='recorded_date' placeholder='YYYY-MM-DD'></div>
<div><label>السبب Reason</label><input name='reason'></div>
{pm_fields}
</div><button>سجل — Record</button></form>
{f"<p><small>{esc(r['history'])}</small></p>" if r["history"] else ""}
</div>""")
        body = f"""
<h1>قائمة الحساب الختامي — Final account checklist</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>مفيش حاجة متعلم عليها من الأول: كل بند يتم بدليل وتاريخ أو
لا ينطبق بسبب، وإعادة الفتح بسبب والتاريخ محفوظ. المصادر: SPD
GCC 59 (حساب ختامي تفصيلي قبل نهاية فترة الضمان؛ مدير المشروع
يصدق أو يجدول تصحيحات خلال 56 يوم) وGCC 58.1 (استلام المالك
خلال 7 أيام من شهادة الإتمام) وGCC 50/51/53، وFAR
52.232-5 (الدفع النهائي والإبراء). البرنامج مش بيقرر إن الحساب
اتقبل؛ بيوري اللي اتسجل واللي لسه مفتوح.</p>
<p><strong>{settled}/13</strong> بند محسوم settled
{"— القائمة كاملة checklist complete" if settled == 13 else "— لسه فيه بنود مفتوحة open items remain"}</p>
{blocker_html}
<form method='get' action='/contracts/{contract_id}/final-checklist'>
<label>تاريخ العرض As-of date *</label>
<input name='as_of' placeholder='YYYY-MM-DD' required>
<button>اعرض أرقام الإغلاق — Show closing numbers</button></form>
{closing}
{"".join(blocks)}"""
        return page("قائمة الحساب الختامي", body)

    def final_checklist_update(self, contract_id: int, item_key: str, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {
            k: _first(form, k)
            for k in ("status", "evidence_ref", "recorded_date", "reason", "pm_response_kind", "pm_response_date")
        }
        try:
            self.store.set_final_checklist_item(contract_id, item_key, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/final-checklist")
        return redirect(f"/contracts/{contract_id}/final-checklist")

    # -- portfolio / workload / owner payments ------------------------------

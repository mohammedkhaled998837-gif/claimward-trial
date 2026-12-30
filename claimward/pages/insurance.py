"""Insurance register page (SPD GCC 13.1)."""

from __future__ import annotations

import csv
import io
from datetime import date
from decimal import Decimal
from typing import Any

from ..money import ZERO, fmt
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect

EVENT_LABELS = {
    "works": "أعمال ومعدات ثابتة ومواد — Works, Plant and Materials",
    "equipment": "معدات — Equipment",
    "property": "ممتلكات أخرى — other property",
    "injury": "إصابة شخصية أو وفاة — personal injury or death",
    "other": "حدث آخر مسمى — other named event",
}


class InsuranceMixin(PageHost):
    def insurance_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_insurance_policies(contract_id)
        defects_end = self.store.insurance_defects_end(contract_id)
        as_of_raw = _first(query, "as_of").strip()
        as_of = None
        if as_of_raw:
            try:
                as_of = date.fromisoformat(as_of_raw)
            except ValueError:
                return error_page([f"as_of {as_of_raw} is not a YYYY-MM-DD date"], status=400)
        standing = [r for r in rows if r["status"] == "standing"]
        covered = {r["event_kind"] for r in standing}
        missing = [EVENT_LABELS[k] for k in ("works", "equipment", "property", "injury") if k not in covered]
        totals: dict[tuple[str, str], Decimal] = {}
        for r in standing:
            key = (r["event_kind"], r["currency"])
            totals[key] = totals.get(key, ZERO) + Decimal(r["amount"])
        totals_html = "".join(
            f"<tr><td>{esc(EVENT_LABELS[kind])}</td><td>{esc(currency)}</td><td class='num'>{fmt(total)}</td></tr>"
            for (kind, currency), total in sorted(totals.items())
        )
        if defects_end is None:
            defects_note = (
                "نهاية فترة ضمان العيوب مش محسوبة: no completion certificate "
                "date is recorded on a certified final claim, so nothing is assumed."
            )
        else:
            defects_note = (
                f"نهاية فترة ضمان العيوب Defects Liability Period ends {defects_end.isoformat()} "
                "(completion certificate + recorded defects period); GCC 13.1 cover runs to that date."
            )
        blocks = []
        for r in rows:
            notes = []
            if r["joint_names"] != "yes":
                notes.append("مش بأسماء مشتركة — not in joint names of Employer and Contractor")
            if r["delivered_date"] < r["start_date"]:
                notes.append("اتسلمت قبل تاريخ البدء — delivered before the Start Date")
            else:
                notes.append(
                    f"اتسلمت {r['delivered_date']} وتاريخ البدء {r['start_date']} — "
                    "delivered not before the Start Date (GCC 13.1: before the Start Date)"
                )
            if not r["approval_date"]:
                notes.append("لسه مش معتمدة من مدير المشروع — not yet approved by the Project Manager")
            elif r["approval_date"] < r["start_date"]:
                notes.append("اعتمدت قبل تاريخ البدء — approved before the Start Date")
            else:
                notes.append(
                    f"اعتمدت {r['approval_date']} وتاريخ البدء {r['start_date']} — approved not before the Start Date"
                )
            if defects_end is not None:
                cover_to = date.fromisoformat(r["cover_to"])
                if cover_to < defects_end:
                    notes.append(
                        f"التغطية تنتهي {r['cover_to']} قبل نهاية فترة العيوب {defects_end.isoformat()} "
                        f"بـ{(defects_end - cover_to).days} يوم — {(defects_end - cover_to).days} days short"
                    )
                else:
                    notes.append("التغطية واصلة لنهاية فترة العيوب — cover reaches the defects period end")
            if as_of is not None and r["status"] == "standing" and date.fromisoformat(r["cover_to"]) < as_of:
                notes.append(f"منتهية في {as_of.isoformat()} — expired as of {as_of.isoformat()}")
            status = "واقفة — standing" if r["status"] == "standing" else "ملغية بسبب — cancelled with reason"
            action = "cancel" if r["status"] == "standing" else "restore"
            action_label = "الغِ بسبب — Cancel" if action == "cancel" else "استرجع بسبب — Restore"
            event_label = EVENT_LABELS[r["event_kind"]]
            if r["other_event"]:
                event_label += f": {r['other_event']}"
            blocks.append(f"""
<div class='card'><h2>{esc(r["reference"])}</h2>
<p>{esc(event_label)} | شركة التأمين Insurer: {esc(r["insurer"])} |
الحالة Status: <strong>{status}</strong></p>
<p>مبلغ التأمين Amount: <span class='num'>{fmt(r["amount"])}</span> {esc(r["currency"])} |
التحمل Deductible: <span class='num'>{fmt(r["deductible"])}</span> |
التغطية Cover: {esc(r["cover_from"])} ← {esc(r["cover_to"])} |
التسليم Delivered: {esc(r["delivered_date"])} |
اعتماد مدير المشروع PM approval: {esc(r["approval_date"] or "—")} |
تاريخ البدء Start Date: {esc(r["start_date"])}</p>
<p>{"<br>".join(esc(n) for n in notes)}</p>
<form method='post' action='/insurance/{r["id"]}/correct'>
<div class='grid'>
<div><label>المبلغ Amount *</label><input name='amount' value='{esc(r["amount"])}' required></div>
<div><label>التحمل Deductible *</label><input name='deductible' value='{esc(r["deductible"])}' required></div>
<div><label>نهاية التغطية Cover to *</label><input name='cover_to' value='{esc(r["cover_to"])}' required></div>
<div><label>تاريخ الاعتماد Approval date</label><input name='approval_date' value='{esc(r["approval_date"])}'></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div><button class='secondary'>صحّح — Correct</button></form>
<form method='post' action='/insurance/{r["id"]}/{action}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(r["history"])}</small></p></div>""")
        missing_html = (
            "<p>أحداث GCC 13.1 من غير بوليصة واقفة — events with no standing policy: "
            + "؛ ".join(esc(m) for m in missing)
            + "</p>"
            if missing
            else "<p>الأحداث الأربعة في GCC 13.1 لها بوالص واقفة — all four GCC 13.1 events have standing policies.</p>"
        )
        claims = self.store.list_insurance_claims(contract_id)
        claim_totals = self.store.insurance_claim_totals(contract_id)
        policy_by_ref = {r["reference"]: r for r in rows}
        state_labels = {
            "open": "مفتوحة — open",
            "fully recovered": "مستردة بالكامل — fully recovered",
            "cancelled": "ملغية بسبب — cancelled with reason",
        }
        claim_blocks = []
        for c in claims:
            policy = policy_by_ref.get(c["policy_reference"], {})
            if c["status"] == "standing":
                forms = f"""
<form method='post' action='/insurance-claims/{c["id"]}/recovery'>
<input name='amount' placeholder='مبلغ الاسترداد Recovery amount' required>
<input name='recovery_date' placeholder='YYYY-MM-DD' required>
<button class='secondary'>سجل استرداد — Record recovery</button></form>
<form method='post' action='/insurance-claims/{c["id"]}/correct'>
<input name='claimed_amount' placeholder='مبلغ مطالبة مصحح' required>
<input name='reason' placeholder='سبب التصحيح' required>
<button class='secondary'>صحّح بسبب — Correct</button></form>
<form method='post' action='/insurance-claims/{c["id"]}/cancel'>
<input name='reason' placeholder='سبب الإلغاء' required>
<button class='secondary'>الغِ بسبب — Cancel</button></form>"""
            else:
                forms = f"""
<form method='post' action='/insurance-claims/{c["id"]}/restore'>
<input name='reason' placeholder='سبب الاسترجاع' required>
<button class='secondary'>استرجع بسبب — Restore</button></form>"""
            claim_blocks.append(f"""
<div class='card'><h3>{esc(c["reference"])}</h3>
<p>البوليصة Policy: {esc(c["policy_reference"])} |
الحادث Incident: {esc(c["incident_date"])} |
الإخطار Notified: {esc(c["notified_date"])} |
الحالة State: <strong>{esc(state_labels[c["state"]])}</strong></p>
<p>{esc(c["description"])}</p>
<p>المطالبة Claimed: <span class='num'>{fmt(c["claimed_amount"])}</span> {esc(c["currency"])} |
المسترد Recovered: <span class='num'>{fmt(c["recovered_amount"])}</span> |
المتبقي Outstanding: <span class='num'>{fmt(c["outstanding"])}</span> |
مبلغ البوليصة Policy amount: <span class='num'>{fmt(policy.get("amount", "0"))}</span> |
التحمل Deductible: <span class='num'>{fmt(policy.get("deductible", "0"))}</span></p>
{forms}
<p><small>{esc(c["history"])}</small></p></div>""")
        totals_rows = "".join(
            f"<tr><td>{esc(cur)}</td><td class='num'>{fmt(v['claimed'])}</td>"
            f"<td class='num'>{fmt(v['recovered'])}</td><td class='num'>{fmt(v['outstanding'])}</td>"
            f"<td>{esc(', '.join(v['open_refs']) or '—')}</td></tr>"
            for cur, v in sorted(claim_totals.items())
        )
        claims_html = f"""
<div class='card'><h2>مطالبات التأمين — Insurance claims</h2>
<p>كل مطالبة بتتسجل على بوليصة واقفة مسجلة، بعملة البوليصة،
والمسترد بيتسجل على دفعات كما وصل، والمتبقي = المطالبة −
المسترد. مفيش ميعاد إخطار ولا تطبيق تحمل ولا قاعدة تسوية
مخترعة: مبلغ البوليصة والتحمل باينين جنب المطالبة، واللي
الشركة تدفعه بيتسجل كما وصل. استرداد فوق المتبقي بيترفض
باسمه عشان الفلوس ما تتحسبش مرتين، وتصحيح المطالبة تحت
المسترد بيترفض باسمه. (Claims notified under a standing policy;
recoveries in parts; outstanding is claimed minus recovered.)</p>
<table><tr><th>العملة Currency</th><th>المطالبة Claimed</th><th>المسترد Recovered</th>
<th>المتبقي Outstanding</th><th>مفتوحة Open</th></tr>
{totals_rows or "<tr><td colspan='5'>لسه مفيش مطالبات واقفة — no standing claims yet</td></tr>"}</table>
<p><a href='/contracts/{contract_id}/insurance-claims.csv'>تصدير CSV — Export CSV</a></p>
{"".join(claim_blocks) or "<p>لسه مفيش مطالبات مسجلة — no claims recorded yet.</p>"}
<h3>مطالبة جديدة — New claim</h3>
<form method='post' action='/contracts/{contract_id}/insurance-claims'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>مرجع البوليصة Policy reference *</label><input name='policy_reference' required></div>
<div><label>تاريخ الحادث Incident date *</label><input name='incident_date' placeholder='YYYY-MM-DD' required></div>
<div><label>تاريخ الإخطار Notified date *</label><input name='notified_date' placeholder='YYYY-MM-DD' required></div>
<div><label>الوصف Description *</label><input name='description' required></div>
<div><label>مبلغ المطالبة Claimed amount *</label><input name='claimed_amount' required></div>
</div><button>سجل المطالبة — Record claim</button></form></div>"""
        options = "".join(f"<option value='{k}'>{esc(v)}</option>" for k, v in EVENT_LABELS.items())
        body = f"""
<h1>التأمين — Insurance</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>التأمين بأسماء مشتركة للمالك والمقاول من تاريخ البدء لنهاية فترة
ضمان العيوب، بالمبالغ والتحملات اللي في الشروط الخاصة، لأحداث
GCC 13.1 الأربعة، والبواليص والشهادات تتسلم لمدير المشروع لاعتمادها
قبل تاريخ البدء. سجّل كل بوليصة كما صدرت؛ التسليم أو الاعتماد في
تاريخ البدء أو بعده واقعة مسجلة بتتسمى، مش بتترفض ولا بتتأرخ
لورا. تعديل شروط التأمين من غير اعتماد مدير المشروع ممنوع
(GCC 13.3) — التصحيح هنا بسبب مكتوب والسجل محفوظ. المصدر: World
Bank SPD Small Works GCC 13.1-13.4
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(Joint-names cover Start Date to defects period end, PCC amounts
and deductibles, delivered for PM approval before the Start Date.)</p>
<p>{esc(defects_note)}</p>
{missing_html}
<div class='card'><h2>إجمالي الواقف — Standing totals</h2>
<table><tr><th>الحدث Event</th><th>العملة Currency</th><th>المبلغ Amount</th></tr>
{totals_html or "<tr><td colspan='3'>لسه مفيش بوالص واقفة — no standing policies yet</td></tr>"}</table>
<form method='get' action='/contracts/{contract_id}/insurance'>
<label>الانتهاء كما في تاريخ As of</label>
<input name='as_of' placeholder='YYYY-MM-DD' value='{esc(as_of_raw)}'>
<button class='secondary'>اعرض — Show</button></form></div>
{"".join(blocks) or "<p>لسه مفيش بوالص مسجلة — no policies recorded yet.</p>"}
{claims_html}
<div class='card'><h2>بوليصة جديدة — New policy</h2>
<form method='post' action='/contracts/{contract_id}/insurance'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>الحدث المؤمن Event *</label><select name='event_kind' required>
<option value=''>اختر — choose</option>{options}</select></div>
<div><label>حدث آخر Other event</label><input name='other_event'></div>
<div><label>شركة التأمين Insurer *</label><input name='insurer' required></div>
<div><label>أسماء مشتركة Joint names *</label><select name='joint_names' required>
<option value=''>اختر — choose</option><option value='yes'>أيوه — yes</option>
<option value='no'>لأ — no</option></select></div>
<div><label>مبلغ التأمين Amount *</label><input name='amount' required></div>
<div><label>التحمل Deductible * (اكتب 0 لو مفيش)</label><input name='deductible' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
<div><label>التغطية من Cover from *</label><input name='cover_from' placeholder='YYYY-MM-DD' required></div>
<div><label>التغطية إلى Cover to *</label><input name='cover_to' placeholder='YYYY-MM-DD' required></div>
<div><label>تاريخ التسليم Delivered *</label><input name='delivered_date' placeholder='YYYY-MM-DD' required></div>
<div><label>تاريخ اعتماد مدير المشروع PM approval</label><input name='approval_date' placeholder='YYYY-MM-DD'></div>
<div><label>تاريخ البدء Start Date *</label><input name='start_date' placeholder='YYYY-MM-DD' required></div>
</div><button>سجل البوليصة — Record policy</button></form></div>"""
        return page("التأمين", body)

    def create_insurance_policy(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        keys = (
            "reference",
            "event_kind",
            "other_event",
            "insurer",
            "joint_names",
            "amount",
            "deductible",
            "currency",
            "cover_from",
            "cover_to",
            "delivered_date",
            "approval_date",
            "start_date",
        )
        fields: dict[str, Any] = {k: _first(form, k) for k in keys}
        try:
            self.store.create_insurance_policy(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/insurance")
        self.store.audit(contract_id, "insurance_policy", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/insurance")

    def insurance_action(self, policy_id: int, form: Form, action: str) -> Response:
        row = self.store.get_insurance_policy(policy_id)
        if not row:
            return error_page(["insurance policy not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in ("amount", "deductible", "cover_to", "approval_date", "reason")}
                self.store.correct_insurance_policy(policy_id, fields)
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown insurance action {action}"], status=404)
                self.store.set_insurance_policy_status(policy_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/insurance")
        self.store.audit(row["contract_id"], f"insurance_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/insurance")

    def create_insurance_claim(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        keys = (
            "reference",
            "policy_reference",
            "incident_date",
            "notified_date",
            "description",
            "claimed_amount",
        )
        fields: dict[str, Any] = {k: _first(form, k) for k in keys}
        try:
            self.store.create_insurance_claim(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/insurance")
        self.store.audit(contract_id, "insurance_claim", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/insurance")

    def insurance_claim_action(self, claim_id: int, form: Form, action: str) -> Response:
        row = self.store.get_insurance_claim(claim_id)
        if not row:
            return error_page(["insurance claim not found"], status=404)
        try:
            if action == "recovery":
                fields = {k: _first(form, k) for k in ("amount", "recovery_date")}
                self.store.record_insurance_recovery(claim_id, fields)
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("claimed_amount", "reason")}
                self.store.correct_insurance_claim(claim_id, fields)
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown insurance claim action {action}"], status=404)
                self.store.set_insurance_claim_status(claim_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/insurance")
        self.store.audit(row["contract_id"], f"insurance_claim_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/insurance")

    def insurance_claims_csv(self, contract_id: int) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "reference",
                "policy_reference",
                "incident_date",
                "notified_date",
                "description",
                "claimed_amount",
                "recovered_amount",
                "outstanding",
                "currency",
                "state",
                "status",
            ]
        )
        for c in self.store.list_insurance_claims(contract_id):
            writer.writerow(
                [
                    _safe_csv_cell(c["reference"]),
                    _safe_csv_cell(c["policy_reference"]),
                    c["incident_date"],
                    c["notified_date"],
                    _safe_csv_cell(c["description"]),
                    c["claimed_amount"],
                    c["recovered_amount"],
                    str(c["outstanding"]),
                    _safe_csv_cell(c["currency"]),
                    c["state"],
                    c["status"],
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=insurance-claims-{contract_id}.csv"},
        )

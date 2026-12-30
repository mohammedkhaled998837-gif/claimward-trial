"""Split from web.py without behavior change."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from ..domain import (
    notice_statement,
    prolongation_totals,
)
from ..money import fmt
from .common import Form, PageHost, Response, _first, _select, error_page, esc, page, redirect


class ClaimEventsMixin(PageHost):
    def claim_events_page(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        blocks = []
        for ev in self.store.list_claim_events(contract_id):
            # A bad date already stored (legacy row) is a named error
            # on that card, never a crashed register.
            bad_dates = []
            for field in ("event_start", "event_end", "notice_date", "decision_date"):
                value = str(ev[field] or "").strip()
                if value:
                    try:
                        date.fromisoformat(value)
                    except ValueError:
                        bad_dates.append(f"{field}={value!r}")
            bad_html = (
                f"<p class='err'>invalid stored date(s) on "
                f"{esc(ev['number'])}: {esc(', '.join(bad_dates))} — "
                "shown as stored, the rest of the register is "
                "unaffected; correct the record, no figure is "
                "invented for it.</p>"
                if bad_dates
                else ""
            )
            try:
                totals = prolongation_totals(ev["lines"], contract["rounding_rule"])
                totals_html = (
                    f"مطلوب claimed <span class='num'>"
                    f"{fmt(totals['claimed'])}</span> | مقيّم assessed "
                    f"<span class='num'>{fmt(totals['assessed'])}</span>"
                    f" | الفرق difference <span class='num'>"
                    f"{fmt(totals['difference'])}</span> "
                    f"{esc(contract['currency'])}"
                )
            except Exception as exc:
                totals_html = f"invalid stored prolongation line on {esc(ev['number'])}: {esc(exc)}"
            notice = ""
            if ev["notice_date"] and ev["notice_window_days"] and not bad_dates:
                notice = notice_statement(
                    ev["event_start"], ev["notice_date"], ev["notice_window_days"], "elapsed-days"
                )

            def safe_fmt(value: Decimal | int | str | None) -> str:
                try:
                    return fmt(value)
                except Exception:
                    return f"{esc(value)} (invalid)"

            lines = "".join(
                f"<tr><td>{esc(line['description_ar'])} {esc(line['description_en'])}</td>"
                f"<td class='num'>{safe_fmt(line['quantity'])}</td>"
                f"<td class='num'>{safe_fmt(line['rate'])}</td>"
                f"<td class='num'>{safe_fmt(line['assessed_quantity'])}</td>"
                f"<td class='num'>{safe_fmt(line['assessed_rate'])}</td>"
                f"<td>{esc(line['assessed_basis'])}</td>"
                f"<td>{esc(line['evidence_reference'])}</td></tr>"
                for line in ev["lines"]
            )
            blocks.append(f"""
<div class='card'><h2>{esc(ev["number"])} — {esc(ev["title_ar"])}
{esc(ev["title_en"])}</h2>
{bad_html}
<p>السبب Cause: {esc(ev["cause"])} | الحدث Event:
{esc(ev["event_start"])} → {esc(ev["event_end"])}<br>
الإخطار Notice: {esc(ev["notice_date"])} ({esc(ev["notice_reference"])})
— {esc(notice)}<br>
مدة إضافية EOT: مطلوب claimed {esc(ev["eot_days_claimed"])} يوم،
معتمد granted {esc(ev["eot_days_granted"])} يوم |
الحالة Status: {esc(ev["status"])} {esc(ev["decision"])}
{esc(ev["decision_reference"])} |
تاريخ القرار Decision date: {esc(ev["decision_date"] or "—")}<br>
تكاليف إطالة Prolongation: {totals_html}
— الأعمدة ما بتندمجش، والمعتمد بس يدخل
فلوس المستخلص بسطر مسمى برقم المطالبة
(certified {esc(ev["certified_amount"] or "—")} in claim
{esc(ev["certified_in_claim"] or "—")}).</p>
<table><tr><th>البند Line</th><th>كمية Qty</th><th>فئة Rate</th>
<th>كمية مقيمة</th><th>فئة مقيمة</th><th>أساس التقييم</th>
<th>دليل Evidence</th></tr>{lines}</table>
<form method='post' action='/claim-events/{ev["id"]}/lines'>
<input name='description_ar' placeholder='بيان عربي' required>
<input name='description_en' placeholder='Description EN'>
<input name='quantity' placeholder='كمية' required>
<input name='rate' placeholder='فئة' required>
<input name='assessed_quantity' placeholder='كمية مقيمة' required>
<input name='assessed_rate' placeholder='فئة مقيمة' required>
<input name='assessed_basis' placeholder='أساس التقييم' required>
<input name='evidence_reference' placeholder='مرجع الدليل' required>
<label><input type='checkbox' name='confirm_sanity' value='1'>
أؤكد القيمة حتى لو أكبر من 10 أضعاف العقد — confirm over 10x</label>
<button>ضيف سطر إطالة — Add prolongation line</button></form>
<form method='post' action='/claim-events/{ev["id"]}/decide'>
{_select("decision", [("granted", "مقبولة granted"), ("partly", "جزئيًا partly"), ("rejected", "مرفوضة rejected")])}
<input name='eot_days_granted' placeholder='أيام معتمدة' required>
<input name='decision_date' placeholder='YYYY-MM-DD' required>
<input name='decision_reference' placeholder='مرجع القرار' required>
<input name='certified_amount' placeholder='مبلغ معتمد'>
<input name='certified_in_claim' placeholder='في مستخلص رقم'>
<input name='certified_override_reason'
 placeholder='سبب مسمى لو المعتمد أعلى من المقيم'>
<input name='eot_override_reason'
 placeholder='سبب مسمى لو الأيام المعتمدة أعلى من المطلوبة'>
<button>سجل القرار — Record decision</button></form>
<form method='post' action='/claim-events/{ev["id"]}/withdraw'>
<input name='reason' placeholder='سبب السحب' required>
<button class='secondary'>اسحب بسبب — Withdraw</button></form>
<form method='post' action='/claim-events/{ev["id"]}/reopen'>
<input name='reason' placeholder='حقيقة جديدة' required>
<button class='secondary'>افتح تاني — Reopen</button></form>
<p><small>{esc(ev["history"])}</small></p></div>""")
        body = f"""
<h1>سجل المطالبات والإطالة — Claims &amp; prolongation register</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>الإخطار وميعاده: البرنامج بيحسب الأيام المنقضية وبيقول في الميعاد
ولا متأخر، ومش بيقرر الاستحقاق. المصادر: SPD GCC 46/44.5/51
وFAR 52.249-10(b) (إخطار كتابي خلال 10 أيام في بند FAR — الرقم اللي
تدخله من عقدك هو اللي بيتحسب). حدود FAR لفروق الأسعار: 52.216-2
و52.216-4 الزيادة المجمعة حدها 10% من سعر الوحدة الأصلي، و52.216-4
مفيش تعديل لو صافي التغيير أقل من 3% من إجمالي قيمة العقد؛ الحد
بيتسمى لما يضرب.</p>
{"".join(blocks) or "<p>لسه مفيش مطالبات مسجلة.</p>"}
<div class='card'><h2>مطالبة جديدة — New claim event</h2>
<form method='post' action='/contracts/{contract_id}/claim-events'>
<div class='grid'>
<div><label>رقم المطالبة Number *</label><input name='number' required></div>
<div><label>العنوان عربي Title AR</label><input name='title_ar'></div>
<div><label>العنوان EN Title</label><input name='title_en'></div>
<div><label>السبب Cause (من قائمتك)</label><input name='cause'></div>
<div><label>بداية الحدث Event start *</label>
<input name='event_start' placeholder='YYYY-MM-DD' required></div>
<div><label>نهاية الحدث Event end</label>
<input name='event_end' placeholder='YYYY-MM-DD'></div>
<div><label>تاريخ الإخطار Notice date</label>
<input name='notice_date' placeholder='YYYY-MM-DD'></div>
<div><label>مرجع الإخطار Notice reference</label>
<input name='notice_reference'></div>
<div><label>ميعاد الإخطار بالأيام Window days (من عقدك)</label>
<input name='notice_window_days' inputmode='numeric'></div>
<div><label>مدة إضافية مطلوبة EOT days claimed</label>
<input name='eot_days_claimed' inputmode='numeric'></div>
<div><label>قاعدة مسماة لو الإخطار قبل الحدث
Notice-before-event rule (من عقدك)</label>
<input name='notice_before_event_rule'></div>
</div><button>سجل المطالبة — Record claim event</button></form></div>"""
        return page("المطالبات والإطالة", body)

    def create_claim_event(self, contract_id: int, form: Form) -> Response:
        fields: dict[str, Any] = {
            k: _first(form, k).strip()
            for k in (
                "number",
                "title_ar",
                "title_en",
                "cause",
                "event_start",
                "event_end",
                "notice_date",
                "notice_reference",
                "notice_before_event_rule",
            )
        }
        errors = []
        if not fields["number"]:
            errors.append("claim number is required")
        if not fields["event_start"]:
            errors.append("event start date is required")
        for k in ("notice_window_days", "eot_days_claimed"):
            v = _first(form, k).strip()
            fields[k] = int(v) if v.isdigit() else None
            if v and not v.isdigit():
                errors.append(f"{k}: whole days only")
        if errors:
            return error_page(errors, f"/contracts/{contract_id}/claim-events")
        try:
            self.store.create_claim_event(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/claim-events")
        return redirect(f"/contracts/{contract_id}/claim-events")

    def add_prolongation_line(self, event_id: int, form: Form) -> Response:
        ev = self.store.get_claim_event(event_id)
        if not ev:
            return error_page(["claim event not found"], status=404)
        fields = {
            k: _first(form, k).strip()
            for k in (
                "description_ar",
                "description_en",
                "quantity",
                "rate",
                "assessed_quantity",
                "assessed_rate",
                "assessed_basis",
                "evidence_reference",
                "confirm_sanity",
            )
        }
        contract = self.store.get_contract(ev["contract_id"])
        try:
            prolongation_totals([fields], contract["rounding_rule"])
        except Exception as exc:
            return error_page([str(exc)], f"/contracts/{ev['contract_id']}/claim-events")
        try:
            self.store.add_prolongation_line(event_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{ev['contract_id']}/claim-events")
        return redirect(f"/contracts/{ev['contract_id']}/claim-events")

    def decide_claim_event(self, event_id: int, form: Form) -> Response:
        ev = self.store.get_claim_event(event_id)
        if not ev:
            return error_page(["claim event not found"], status=404)
        fields: dict[str, Any] = {
            k: _first(form, k).strip()
            for k in (
                "decision",
                "decision_date",
                "decision_reference",
                "certified_amount",
                "certified_in_claim",
                "certified_override_reason",
                "eot_override_reason",
            )
        }
        granted = _first(form, "eot_days_granted").strip()
        if (
            fields["decision"] not in ("granted", "partly", "rejected")
            or not granted.isdigit()
            or not fields["decision_reference"]
        ):
            return error_page(
                ["decision, granted days and decision reference required"],
                f"/contracts/{ev['contract_id']}/claim-events",
            )
        fields["eot_days_granted"] = int(granted)
        fields["certified_amount"] = fields["certified_amount"] or None
        try:
            self.store.decide_claim_event(event_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{ev['contract_id']}/claim-events")
        return redirect(f"/contracts/{ev['contract_id']}/claim-events")

    def claim_event_status(self, event_id: int, form: Form, status: str) -> Response:
        ev = self.store.get_claim_event(event_id)
        if not ev:
            return error_page(["claim event not found"], status=404)
        try:
            self.store.set_claim_event_status(event_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{ev['contract_id']}/claim-events")
        return redirect(f"/contracts/{ev['contract_id']}/claim-events")

    # -- final account checklist -------------------------------------------

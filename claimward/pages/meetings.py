"""Management meeting register page (SPD GCC 34)."""

from __future__ import annotations

import csv
import io
from datetime import date
from typing import Any

from ..store_fields import iso_or_compact_date
from ..store_meetings import ENTRY_FIELDS
from .common import Form, PageHost, Query, Response, _first, _safe_csv_cell, error_page, esc, page, redirect
from .register import open_register_page

_REQUIRED_AR = {
    "project_manager": "طلبها مدير المشروع — required by the Project Manager",
    "contractor": "طلبها المقاول — required by the Contractor",
}
_RESPONSIBLE_AR = {
    "project_manager": "مدير المشروع — Project Manager",
    "contractor": "المقاول — Contractor",
    "employer": "المالك — Employer",
    "other_named": "طرف آخر مسمى في الفعل — other named party",
}
_FIELDS = ENTRY_FIELDS


class MeetingsMixin(PageHost):
    def meetings_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, as_of_raw, error = open_register_page(self.store, contract_id, query, "meetings")
        if error is not None:
            return error
        rows = self.store.list_meetings(contract_id)
        counts = self.store.meeting_action_counts(contract_id, as_of)
        owner_lines = "".join(
            f"<p>{esc(o['owner'])}: open {o['open']} | done {o['done']} | "
            + (f"overdue {o['overdue']} as of {as_of.isoformat()}" if as_of else "overdue not counted")
            + "</p>"
            for o in self.store.meeting_action_owner_counts(contract_id, as_of)
        )
        overdue = (
            f"overdue {counts['overdue']} as of {as_of.isoformat()}"
            if as_of is not None
            else "overdue not counted (choose an as-of date)"
        )
        blocks = [self._meeting_block(m, as_of) for m in rows]
        required_options = "".join(f"<option value='{k}'>{esc(v)}</option>" for k, v in _REQUIRED_AR.items())
        body = f"""
<h1>اجتماعات الإدارة — Management meetings</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>مدير المشروع أو المقاول يقدر يطلب من التاني حضور اجتماع إدارة،
وشغله مراجعة خطط الشغل اللي فاضل والتعامل مع الأمور المثارة بإجراء
الإنذار المبكر (GCC 34.1). ومدير المشروع يسجل شغل الاجتماعات
ويدي نسخ من السجل للحاضرين وللمالك، ومسؤولية الأطراف عن الأفعال
المطلوبة يقررها مدير المشروع في الاجتماع أو بعده ويقولها كتابة
لكل اللي حضروا (GCC 34.2). المصدر: SPD Small Works Sep 2025 GCC 34
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
مفيش اختيار افتراضي: اختر مين طلب الاجتماع ومين المسؤول عن كل فعل
وسجّل كل حاجة زي ما حصلت. كل فعل له مالك مسمى بالاسم تكتبه إنت،
ويمكن ربطه ببند مقايسة واحد من بنود العقد (كود مش موجود بيترفض
بالاسم، والفاضي معناه مش مربوط وبيتمسى كده). التأخير بيتحكم عليه
بس عند تاريخ عرض تكتبه، وتصدير CSV بيطلب التاريخ ده.</p>
<p>الأفعال Actions: open {counts["open"]} | done {counts["done"]} | {overdue}</p>
{owner_lines}
<p><a href='/contracts/{contract_id}/meetings.csv?as_of={esc(as_of_raw)}'>تصدير CSV — Export actions</a></p>
<form method='get' action='/contracts/{contract_id}/meetings'>
<label>الحالة بتاريخ As of</label>
<input name='as_of' value='{esc(as_of_raw)}' placeholder='YYYY-MM-DD'>
<button class='secondary'>اعرض — Show</button></form>
{"".join(blocks) or "<p>لسه مفيش اجتماعات مسجلة — no management meetings recorded yet.</p>"}
<div class='card'><h2>اجتماع جديد — New management meeting</h2>
<form method='post' action='/contracts/{contract_id}/meetings'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>مين طلبها Required by *</label>
<select name='required_by' required><option value=''>— اختر — choose —</option>{required_options}</select></div>
<div><label>تاريخ الاجتماع Meeting date *</label>
<input name='meeting_date' placeholder='YYYY-MM-DD' required></div>
<div><label>شغل الاجتماع Business *</label><input name='business' required></div>
</div><button>سجل الاجتماع — Record meeting</button></form></div>"""
        return page("اجتماعات الإدارة", body)

    def _meeting_block(self, m: dict[str, Any], as_of: date | None) -> str:
        standing = m["status"] == "standing"
        if m["record_provided_date"]:
            record = f"نسخة السجل اتسلمت للحاضرين والمالك record copy provided {esc(m['record_provided_date'])}"
        elif as_of is not None:
            waited = (as_of - date.fromisoformat(m["meeting_date"])).days
            record = f"مستني نسخة السجل awaiting record copy {waited} days as of {as_of.isoformat()}"
        else:
            record = "مستني نسخة السجل awaiting record copy (choose an as-of date to count the wait)"
        actions = "".join(self._meeting_action_block(a, as_of) for a in self.store.list_meeting_actions(m["id"]))
        responsible_options = "".join(f"<option value='{k}'>{esc(v)}</option>" for k, v in _RESPONSIBLE_AR.items())
        action = "cancel" if standing else "restore"
        label = "الغِ الاجتماع بسبب — Cancel meeting" if standing else "استرجع الاجتماع بسبب — Restore meeting"
        return f"""
<div class='card'><h2>{esc(m["reference"])}</h2>
<p>الحالة Status: <strong>{"واقف — standing" if standing else "ملغي بسبب — cancelled"}</strong><br>
{esc(_REQUIRED_AR.get(m["required_by"], m["required_by"]))} |
التاريخ Date: {esc(m["meeting_date"])}<br>
{esc(m["business"])}<br>{record}</p>
{actions}
<form method='post' action='/meetings/{m["id"]}/record'>
<input name='record_provided_date' placeholder='تاريخ تسليم نسخة السجل Record copy date YYYY-MM-DD' required>
<button class='secondary'>سجل تسليم النسخة — Record copy provided</button></form>
<form method='post' action='/meetings/{m["id"]}/withdraw-record'>
<input name='reason' placeholder='سبب سحب التسليم — withdrawal reason' required>
<button class='secondary'>اسحب التسليم — Withdraw record copy</button></form>
<form method='post' action='/meetings/{m["id"]}/actions'>
<input name='reference' placeholder='مرجع الفعل Action reference' required>
<input name='action' placeholder='الفعل المطلوب Action to be taken' required>
<select name='responsible' required><option value=''>— المسؤول — responsible —</option>{responsible_options}</select>
<input name='owner_name' placeholder='المالك بالاسم Owner (named person)' required>
<input name='boq_item_code' placeholder='كود بند المقايسة BOQ item code (blank = not linked)'>
<input name='decided_date' placeholder='تاريخ القرار كتابة Decided in writing YYYY-MM-DD' required>
<input name='due_date' placeholder='الميعاد Due date YYYY-MM-DD' required>
<button class='secondary'>سجل فعل — Record action</button></form>
<form method='post' action='/meetings/{m["id"]}/correct'>
<input name='business' value='{esc(m["business"])}' required>
<input name='reason' placeholder='سبب التصحيح — correction reason' required>
<button class='secondary'>صحّح الشغل — Correct business</button></form>
<form method='post' action='/meetings/{m["id"]}/{action}'>
<input name='reason' placeholder='سبب مكتوب — written reason' required>
<button class='secondary'>{label}</button></form>
<p><small>{esc(m["history"])}</small></p></div>"""

    def _meeting_action_block(self, a: dict[str, Any], as_of: date | None) -> str:
        standing = a["status"] == "standing"
        if a["done_date"]:
            state = f"اتعمل done {esc(a['done_date'])}"
        elif as_of is not None and a["due_date"] < as_of.isoformat():
            late = (as_of - date.fromisoformat(a["due_date"])).days
            state = f"مفتوح open — overdue by {late} day(s) as of {as_of.isoformat()}"
        else:
            state = "مفتوح open"
        action = "cancel" if standing else "restore"
        label = "الغِ الفعل بسبب — Cancel action" if standing else "استرجع الفعل بسبب — Restore action"
        return f"""
<div class='card'><h3>{esc(a["reference"])}</h3>
<p>{esc(a["action"])}<br>
المسؤول Responsible: {esc(_RESPONSIBLE_AR.get(a["responsible"], a["responsible"]))} |
المالك Owner: {esc(a["owner_name"] or "owner not recorded")} |
بند المقايسة BOQ item: {esc(a["boq_item_code"] or "not linked")} |
اتقرر كتابة Decided in writing: {esc(a["decided_date"])} |
الميعاد Due: {esc(a["due_date"])}<br>
الحالة Status: <strong>{"واقف — standing" if standing else "ملغي بسبب — cancelled"}</strong> | {state}</p>
<form method='post' action='/meeting-actions/{a["id"]}/correct'>
<input name='owner_name' value='{esc(a["owner_name"] or "")}' placeholder='المالك Owner' required>
<input name='boq_item_code' value='{esc(a["boq_item_code"] or "")}' placeholder='كود بند المقايسة BOQ item code (blank = not linked)'>
<input name='due_date' value='{esc(a["due_date"])}' placeholder='الميعاد Due YYYY-MM-DD' required>
<input name='reason' placeholder='سبب التصحيح — correction reason' required>
<button class='secondary'>صحّح المالك/البند/الميعاد — Correct owner/BOQ/due</button></form>
<form method='post' action='/meeting-actions/{a["id"]}/done'>
<input name='done_date' placeholder='تاريخ الإتمام Done date YYYY-MM-DD' required>
<button class='secondary'>سجل الإتمام — Mark done</button></form>
<form method='post' action='/meeting-actions/{a["id"]}/withdraw-done'>
<input name='reason' placeholder='سبب سحب الإتمام — withdrawal reason' required>
<button class='secondary'>اسحب الإتمام — Withdraw done</button></form>
<form method='post' action='/meeting-actions/{a["id"]}/{action}'>
<input name='reason' placeholder='سبب مكتوب — written reason' required>
<button class='secondary'>{label}</button></form>
<p><small>{esc(a["history"])}</small></p></div>"""

    def create_meeting(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_meeting(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/meetings")
        self.store.audit(contract_id, "meeting", fields["reference"])
        return redirect(f"/contracts/{contract_id}/meetings")

    def meeting_action(self, meeting_id: int, form: Form, action: str) -> Response:
        row = self.store.get_meeting(meeting_id)
        if not row:
            return error_page(["meeting not found"], status=404)
        try:
            if action == "record":
                self.store.record_meeting_record(
                    meeting_id, {"record_provided_date": _first(form, "record_provided_date")}
                )
            elif action == "withdraw-record":
                self.store.withdraw_meeting_record(meeting_id, {"reason": _first(form, "reason")})
            elif action == "actions":
                fields = {
                    k: _first(form, k)
                    for k in (
                        "reference",
                        "action",
                        "responsible",
                        "owner_name",
                        "boq_item_code",
                        "decided_date",
                        "due_date",
                    )
                }
                self.store.create_meeting_action(meeting_id, fields)
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("business", "reason")}
                self.store.correct_meeting(meeting_id, fields)
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown meeting action {action}"], status=404)
                self.store.set_meeting_status(meeting_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/meetings")
        self.store.audit(row["contract_id"], f"meeting_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/meetings")

    def meeting_action_item(self, action_id: int, form: Form, action: str) -> Response:
        row = self.store.get_meeting_action(action_id)
        if not row:
            return error_page(["meeting action not found"], status=404)
        meeting = self.store.get_meeting(row["meeting_id"])
        contract_id = meeting["contract_id"] if meeting else 0
        try:
            if action == "done":
                self.store.mark_meeting_action_done(action_id, {"done_date": _first(form, "done_date")})
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("owner_name", "boq_item_code", "due_date", "reason")}
                self.store.correct_meeting_action(action_id, fields)
            elif action == "withdraw-done":
                self.store.withdraw_meeting_action_done(action_id, {"reason": _first(form, "reason")})
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown meeting action {action}"], status=404)
                self.store.set_meeting_action_status(action_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/meetings")
        self.store.audit(contract_id, f"meeting_action_{action}", row["reference"])
        return redirect(f"/contracts/{contract_id}/meetings")

    def meetings_csv(self, contract_id: int, query: Query) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        as_of_raw = str(query.get("as_of") or "").strip()
        if not as_of_raw:
            return error_page(
                ["as_of is required: declare the date overdue is judged at (YYYY-MM-DD) — nothing was exported"],
                status=400,
            )
        try:
            as_of = iso_or_compact_date(as_of_raw)
        except ValueError:
            return error_page([f"as_of {as_of_raw!r} is not a YYYY-MM-DD date — refused"], status=400)
        as_of_raw = as_of.isoformat()  # compact 20270112 judges/writes as 2027-01-12
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "meeting_reference",
                "meeting_date",
                "action_reference",
                "action",
                "responsible",
                "owner_name",
                "boq_item_code",
                "decided_date",
                "due_date",
                "done_date",
                "state",
                "days_overdue",
                "as_of",
                "status",
            ]
        )
        for m in self.store.list_meetings(contract_id):
            for a in self.store.list_meeting_actions(m["id"]):
                if a["done_date"]:
                    state, overdue_days = "done", ""
                elif m["status"] == "standing" and a["status"] == "standing" and a["due_date"] < as_of_raw:
                    state = "overdue"
                    overdue_days = str((as_of - date.fromisoformat(a["due_date"])).days)
                else:
                    state, overdue_days = "open", ""
                writer.writerow(
                    [
                        _safe_csv_cell(m["reference"]),
                        m["meeting_date"],
                        _safe_csv_cell(a["reference"]),
                        _safe_csv_cell(a["action"]),
                        a["responsible"],
                        _safe_csv_cell(a["owner_name"] or ""),
                        _safe_csv_cell(a["boq_item_code"] or ""),
                        a["decided_date"],
                        a["due_date"],
                        a["done_date"] or "",
                        state,
                        overdue_days,
                        as_of_raw,
                        a["status"],
                    ]
                )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=meeting-actions-{contract_id}.csv"},
        )

"""Site diary page: labor, equipment, weather, links."""

from __future__ import annotations

import csv
import io
from typing import Any

from ..importing_table import _decode_csv
from ..store_site_diary_import import SITE_DIARY_IMPORT_COLUMNS
from .common import (
    Files,
    Form,
    PageHost,
    Response,
    _encoding_select,
    _first,
    _safe_csv_cell,
    csv_attachment,
    error_page,
    esc,
    page,
    redirect,
)
from .five_nav import five_nav
from .search import filter_rows, hidden_search, kept_search, search_box

_FIELDS = ("diary_date", "weather", "stopped_hours", "work_done", "resources")
_CORRECT_FIELDS = _FIELDS[1:]


def _entry_inputs() -> str:
    return """
<div><label>الطقس Weather *</label><input name='weather' required></div>
<div><label>ساعات توقف الشغل Work stopped hours *</label>
<input name='stopped_hours' required inputmode='decimal' dir='ltr'></div>
<div><label>الشغل اللي اتعمل Work done *</label>
<input name='work_done' required></div>
<div><label>عمالة ومعدات Labor and equipment *
<small>سطر لكل بند: kind|name|count|hours_each|idle_hours
والخامل إجمالي السطر كله — one line each, kind is labor or
equipment, idle is the total for the whole line</small></label>
<textarea name='resources' rows='5' required></textarea></div>"""


class SiteDiaryMixin(PageHost):
    def site_diary_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["العقد مش موجود — contract not found"], status=404)
        rows = self.store.list_site_diary(contract_id)
        totals = self.store.site_diary_totals(contract_id)
        q = query.get("q", "")
        shown = filter_rows(
            rows,
            q,
            lambda r: (
                r["diary_date"],
                r["weather"],
                r["work_done"],
                r["status"],
                r["history"],
                *(f"{x['kind']} {x['name']}" for x in r["resources"]),
            ),
        )
        blocks = [self._site_diary_block(row, q) for row in shown]
        search = search_box(
            f"/contracts/{contract_id}/site-diary",
            q,
            len(shown),
            len(rows),
            cancelled=sum(1 for r in rows if r["status"] == "cancelled"),
        )
        nav = five_nav(
            contract_id,
            "site-diary",
            "تنقل شاشة يومية الموقع — Site diary screen navigation",
            (f"/contracts/{contract_id}/site-diary.csv", "تصدير CSV — Export CSV"),
        )
        body = f"""
<h1>يومية الموقع — Site diary</h1>
{nav}
<p>كل يوم سجل واحد: الطقس زي ما اتكتب، ساعات توقف الشغل،
الشغل اللي اتعمل، ومين وإيه كان في الموقع — عمالة (حرفة،
عدد، ساعات كل واحد، ساعات خاملة) ومعدات (اسم، عدد، ساعات،
خامل). اليوم بيتربط بكشوف الحصر اللي بتثبت الكميات وبسجلات
التأخير (أحداث مطالبة أو تأخير بأمر) اللي بيدعمها، فاليوم
الممطر والونش الخامل وحدث الإطالة يبقوا أثر واحد. مفيش حد
طقس ولا طول يوم قياسي ولا معدل إنتاجية مخترع: البرنامج
بيضرب العدد في الساعات ويطرح الخامل بس، والخامل هو
إجمالي الخامل للسطر كله مش لكل واحد: 12 عامل × 8 ساعات
وخامل 6 يعني منتج 90.
(Idle is the total idle for the whole line, not per person.) السجلات والتفتيش
من شغل العقد (SPD GCC 22.1 وتقارير التقدم GCC 30)، وأحداث
التعويض GCC 46 والتأخير بأمر GCC 33.
المصدر: World Bank SPD Small Works
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(One entry per day: weather as written, stopped hours, work done,
labor and equipment with idle hours; days link to measurement
sheets and delay records. No threshold is invented.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>أيام Days</th><th>توقف Stopped</th>
<th>عمالة إجمالي Labor gross</th><th>عمالة منتجة Productive</th>
<th>عمالة خاملة Idle</th><th>معدات إجمالي Equipment gross</th>
<th>معدات منتجة Productive</th><th>معدات خاملة Idle</th></tr>
<tr><td class='num total'>{totals["days"]}</td>
<td class='num total'>{totals["stopped_hours"]}</td>
<td class='num total'>{totals["labor_gross"]}</td>
<td class='num total'>{totals["labor_productive"]}</td>
<td class='num total'>{totals["labor_idle"]}</td>
<td class='num total'>{totals["equipment_gross"]}</td>
<td class='num total'>{totals["equipment_productive"]}</td>
<td class='num total'>{totals["equipment_idle"]}</td></tr></table></div>
{search}
{"".join(blocks) or ("<p>لسه مفيش يوميات — no site diary entries yet.</p>" if not rows else "")}
<div class='card noprint'><h2>يوم جديد — New diary day</h2>
<form method='post' action='/contracts/{contract_id}/site-diary'>
{hidden_search(q)}
<div class='grid'>
<div><label>التاريخ Diary date *</label>
<input name='diary_date' placeholder='YYYY-MM-DD' required dir='ltr'></div>
{_entry_inputs()}
</div>
<button>سجل اليوم — Record diary day</button></form></div>
<div class='card noprint'><h2>استيراد CSV — Import CSV</h2>
<p>سطر لكل بند عمالة/معدات وحقول اليوم بتتكرر ولازم تتفق:
diary_date,weather,stopped_hours,work_done,resource_kind,
resource_name,count,hours_each,idle_hours — الفاصل , أو ;
بيتقرا وبيتسمّى، وكل غلطة برقم سطرها، وأي غلطة تعني
0 imported. (One row per resource line; delimiter , or ;
is read and named; any error imports 0.)</p>
<form method='post' enctype='multipart/form-data'
action='/contracts/{contract_id}/site-diary/import'>
{hidden_search(q)}
<div class='grid'><div>{_encoding_select()}</div>
<div><label>ملف اليومية Diary file *</label>
<input type='file' name='diary_file' accept='.csv,text/csv' required></div></div>
<button>استورد — Import diary</button></form></div>"""
        return page(f"يومية الموقع — Site diary — {contract['name']}", body)

    def _site_diary_block(self, row: dict[str, Any], q: str) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "الغِ اليوم بسبب — Cancel day" if action_name == "cancel" else "استرجع اليوم بسبب — Restore day"
        resources = "".join(
            f"<tr><td>{esc(r['kind'])}</td><td>{esc(r['name'])}</td>"
            f"<td class='num'>{r['count']}</td><td class='num'>{esc(r['hours_each'])}</td>"
            f"<td class='num'>{r['gross_hours']}</td><td class='num'>{esc(r['idle_hours'])}</td>"
            f"<td class='num'>{r['productive_hours']}</td></tr>"
            for r in row["resources"]
        )
        sheets = "".join(
            f"<li>كشف حصر measurement sheet {link['sheet_id']} — item {esc(link['item_code'])}, "
            f"{esc(link['location'])}, qty {esc(link['quantity'])}, {esc(link['measured_on'])} "
            f"<form method='post' action='/site-diary/{row['id']}/unlink-measurement'>"
            f"{hidden_search(q)}"
            f"<input type='hidden' name='measurement_sheet_id' value='{link['sheet_id']}'>"
            "<input name='reason' placeholder='السبب Reason' required>"
            "<button class='secondary'>فك الربط — Unlink</button></form></li>"
            for link in row["measurement_links"]
        )
        delays = "".join(
            f"<li>تأخير delay {esc(link['event_number'] or link['delay_reference'] or '')} "
            f"<form method='post' action='/site-diary/{row['id']}/unlink-delay'>"
            f"{hidden_search(q)}"
            f"<input type='hidden' name='delay_kind' "
            f"value='{'claim_event' if link['claim_event_id'] else 'ordered_delay'}'>"
            f"<input type='hidden' name='delay_id' "
            f"value='{link['claim_event_id'] or link['ordered_delay_id']}'>"
            "<input name='reason' placeholder='السبب Reason' required>"
            "<button class='secondary'>فك الربط — Unlink</button></form></li>"
            for link in row["delay_links"]
        )
        return f"""
<div class='card'><h2>{esc(row["diary_date"])} — {esc(row["weather"])}</h2>
<p>الحالة Status: <strong>{esc(row["status"])}</strong><br>
توقف Stopped hours: <span class='num'>{esc(row["stopped_hours"])}</span><br>
الشغل Work done: {esc(row["work_done"])}</p>
<table><tr><th>النوع Kind</th><th>الاسم Name</th><th>عدد Count</th>
<th>ساعات/واحد Hours each</th><th>إجمالي Gross</th>
<th>خامل Idle</th><th>منتج Productive</th></tr>{resources}</table>
<p>كشوف مرتبطة Linked measurement sheets:</p><ul>{sheets}</ul>
<form method='post' action='/site-diary/{row["id"]}/link-measurement'>
{hidden_search(q)}
<label>رقم كشف الحصر Measurement sheet id</label>
<input name='measurement_sheet_id' required dir='ltr'>
<button class='secondary'>اربط كشف — Link sheet</button></form>
<p>تأخيرات مرتبطة Linked delays:</p><ul>{delays}</ul>
<form method='post' action='/site-diary/{row["id"]}/link-delay'>
{hidden_search(q)}
<label>نوع التأخير Delay kind</label>
<select name='delay_kind' required>
<option value=''>اختر — choose</option>
<option value='claim_event'>حدث مطالبة — claim event</option>
<option value='ordered_delay'>تأخير بأمر — ordered delay</option>
</select>
<label>رقم سجل التأخير Delay record id</label>
<input name='delay_id' required dir='ltr'>
<button class='secondary'>اربط تأخير — Link delay</button></form>
<form method='post' action='/site-diary/{row["id"]}/correct'>
{hidden_search(q)}
<div class='grid'>
{_entry_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح اليوم — Correct diary day</button></form>
<form method='post' action='/site-diary/{row["id"]}/{action_name}'>
{hidden_search(q)}
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_site_diary(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["العقد مش موجود — contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_site_diary(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/site-diary{kept_search(form)}")
        self.store.audit(contract_id, "site_diary", str(fields["diary_date"]))
        return redirect(f"/contracts/{contract_id}/site-diary{kept_search(form)}")

    def site_diary_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_site_diary(entry_id)
        if not row:
            return error_page(["يومية الموقع مش موجودة — site diary entry not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_site_diary(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_site_diary_status(entry_id, status, _first(form, "reason"))
            elif action == "link-measurement":
                self.store.link_diary_measurement(entry_id, int(_first(form, "measurement_sheet_id") or 0))
            elif action == "unlink-measurement":
                self.store.unlink_diary_measurement(
                    entry_id, int(_first(form, "measurement_sheet_id") or 0), _first(form, "reason")
                )
            elif action == "link-delay":
                self.store.link_diary_delay(entry_id, _first(form, "delay_kind"), int(_first(form, "delay_id") or 0))
            elif action == "unlink-delay":
                self.store.unlink_diary_delay(
                    entry_id,
                    _first(form, "delay_kind"),
                    int(_first(form, "delay_id") or 0),
                    _first(form, "reason"),
                )
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"إجراء يومية مش معروف {action} — unknown site diary action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/site-diary{kept_search(form)}")
        self.store.audit(row["contract_id"], f"site_diary_{action}", row["diary_date"])
        return redirect(f"/contracts/{row['contract_id']}/site-diary{kept_search(form)}")

    def import_site_diary(self, contract_id: int, files: Files, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["العقد مش موجود — contract not found"], status=404)
        encoding = _first(form, "encoding")
        if encoding not in ("utf-8", "windows-1256"):
            return error_page(
                ["encoding must be chosen explicitly as utf-8 or windows-1256 — 0 imported"],
                f"/contracts/{contract_id}/site-diary{kept_search(form)}",
            )
        upload = files.get("diary_file")
        if not upload:
            return error_page(
                ["diary_file is required — 0 imported"],
                f"/contracts/{contract_id}/site-diary{kept_search(form)}",
            )
        try:
            text = _decode_csv(upload[1], encoding)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/site-diary{kept_search(form)}")
        try:
            imported, errors, delimiter = self.store.import_site_diary(contract_id, text)
        except ValueError as exc:
            return error_page([str(exc), "0 imported"], f"/contracts/{contract_id}/site-diary{kept_search(form)}")
        if errors:
            body = (
                "<h1>استيراد يومية الموقع — Site diary import</h1>"
                f"<p>الفاصل Delimiter: {esc(delimiter)}</p>"
                "<p><strong>0 imported</strong> — ما دخلش حاجة:</p><ul>"
                + "".join(f"<li>{esc(e)}</li>" for e in errors)
                + f"</ul><p><a href='/contracts/{contract_id}/site-diary{kept_search(form)}'>← يومية الموقع Site diary</a></p>"
            )
            return page("استيراد يومية الموقع", body)
        self.store.audit(contract_id, "site_diary_import", f"{imported} days")
        body = (
            "<h1>استيراد يومية الموقع — Site diary import</h1>"
            f"<p>الفاصل Delimiter: {esc(delimiter)}</p>"
            f"<p><strong>{imported} imported</strong> — أيام دخلت.</p>"
            f"<p><a href='/contracts/{contract_id}/site-diary{kept_search(form)}'>← يومية الموقع Site diary</a></p>"
        )
        return page("استيراد يومية الموقع", body)

    def site_diary_csv(self, contract_id: int) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["العقد مش موجود — contract not found"], status=404)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                *SITE_DIARY_IMPORT_COLUMNS,
                "status",
                "gross_hours",
                "productive_hours",
                "measurement_sheets",
                "delays",
            ]
        )
        for row in self.store.list_site_diary(contract_id):
            sheets = ";".join(str(link["sheet_id"]) for link in row["measurement_links"])
            delays = ";".join(str(link["event_number"] or link["delay_reference"] or "") for link in row["delay_links"])
            for r in row["resources"]:
                writer.writerow(
                    [
                        _safe_csv_cell(v)
                        for v in [
                            row["diary_date"],
                            row["weather"],
                            row["stopped_hours"],
                            row["work_done"],
                            r["kind"],
                            r["name"],
                            r["count"],
                            r["hours_each"],
                            r["idle_hours"],
                            row["status"],
                            str(r["gross_hours"]),
                            str(r["productive_hours"]),
                            sheets,
                            delays,
                        ]
                    ]
                )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            csv_attachment("site-diary", contract_id),
        )

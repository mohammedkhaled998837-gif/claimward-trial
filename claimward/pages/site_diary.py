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
<div><label>Weather *</label><input name='weather' required></div>
<div><label>Work stopped hours *</label>
<input name='stopped_hours' required inputmode='decimal' dir='ltr'></div>
<div><label>Work done *</label>
<input name='work_done' required></div>
<div><label>Labor and equipment *
<small>One line per item: kind|name|count|hours_each|idle_hours
— kind is labor or equipment, and idle is the total for the
whole line</small></label>
<textarea name='resources' rows='5' required></textarea></div>"""


class SiteDiaryMixin(PageHost):
    def site_diary_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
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
            "Site diary screen navigation",
            (f"/contracts/{contract_id}/site-diary.csv", "Export CSV"),
        )
        body = f"""
<h1>Site diary</h1>
{nav}
<p>One entry per day: the weather as written, work stopped
hours, the work done, and who and what was on site — labor
(trade, count, hours each, idle hours) and equipment (name,
count, hours, idle). The day links to the measurement sheets
that prove the quantities and to the delay records (claim
events or ordered delays) it supports, so the rainy day, the
idle crane, and the extension event form one trail. No weather
threshold, standard day length, or productivity rate is
invented: the program only multiplies count by hours and
subtracts idle, and idle is the total idle for the whole line,
not per person: 12 workers × 8 hours with idle 6 means
productive 90. Records and inspection come from the contract
work (SPD GCC 22.1 and progress reports GCC 30), compensation
events GCC 46, and ordered delay GCC 33.
Source: World Bank SPD Small Works
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Days</th><th>Stopped</th>
<th>Labor gross</th><th>Labor productive</th>
<th>Labor idle</th><th>Equipment gross</th>
<th>Equipment productive</th><th>Equipment idle</th></tr>
<tr><td class='num total'>{totals["days"]}</td>
<td class='num total'>{totals["stopped_hours"]}</td>
<td class='num total'>{totals["labor_gross"]}</td>
<td class='num total'>{totals["labor_productive"]}</td>
<td class='num total'>{totals["labor_idle"]}</td>
<td class='num total'>{totals["equipment_gross"]}</td>
<td class='num total'>{totals["equipment_productive"]}</td>
<td class='num total'>{totals["equipment_idle"]}</td></tr></table></div>
{search}
{"".join(blocks) or ("<p>No site diary entries yet.</p>" if not rows else "")}
<div class='card noprint'><h2>New diary day</h2>
<form method='post' action='/contracts/{contract_id}/site-diary'>
{hidden_search(q)}
<div class='grid'>
<div><label>Diary date *</label>
<input name='diary_date' placeholder='YYYY-MM-DD' required dir='ltr'></div>
{_entry_inputs()}
</div>
<button>Record diary day</button></form></div>
<div class='card noprint'><h2>Import CSV</h2>
<p>One row per labor/equipment item, with the day fields
repeated and required to agree:
diary_date,weather,stopped_hours,work_done,resource_kind,
resource_name,count,hours_each,idle_hours — the delimiter , or ;
is read and named, every error carries its line number, and
any error means 0 imported.</p>
<form method='post' enctype='multipart/form-data'
action='/contracts/{contract_id}/site-diary/import'>
{hidden_search(q)}
<div class='grid'><div>{_encoding_select()}</div>
<div><label>Diary file *</label>
<input type='file' name='diary_file' accept='.csv,text/csv' required></div></div>
<button>Import diary</button></form></div>"""
        return page(f"Site diary — {contract['name']}", body)

    def _site_diary_block(self, row: dict[str, Any], q: str) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel day with reason" if action_name == "cancel" else "Restore day with reason"
        resources = "".join(
            f"<tr><td>{esc(r['kind'])}</td><td>{esc(r['name'])}</td>"
            f"<td class='num'>{r['count']}</td><td class='num'>{esc(r['hours_each'])}</td>"
            f"<td class='num'>{r['gross_hours']}</td><td class='num'>{esc(r['idle_hours'])}</td>"
            f"<td class='num'>{r['productive_hours']}</td></tr>"
            for r in row["resources"]
        )
        sheets = "".join(
            f"<li>Measurement sheet {link['sheet_id']} — item {esc(link['item_code'])}, "
            f"{esc(link['location'])}, qty {esc(link['quantity'])}, {esc(link['measured_on'])} "
            f"<form method='post' action='/site-diary/{row['id']}/unlink-measurement'>"
            f"{hidden_search(q)}"
            f"<input type='hidden' name='measurement_sheet_id' value='{link['sheet_id']}'>"
            "<input name='reason' placeholder='Reason' required>"
            "<button class='secondary'>Unlink</button></form></li>"
            for link in row["measurement_links"]
        )
        delays = "".join(
            f"<li>Delay {esc(link['event_number'] or link['delay_reference'] or '')} "
            f"<form method='post' action='/site-diary/{row['id']}/unlink-delay'>"
            f"{hidden_search(q)}"
            f"<input type='hidden' name='delay_kind' "
            f"value='{'claim_event' if link['claim_event_id'] else 'ordered_delay'}'>"
            f"<input type='hidden' name='delay_id' "
            f"value='{link['claim_event_id'] or link['ordered_delay_id']}'>"
            "<input name='reason' placeholder='Reason' required>"
            "<button class='secondary'>Unlink</button></form></li>"
            for link in row["delay_links"]
        )
        return f"""
<div class='card'><h2>{esc(row["diary_date"])} — {esc(row["weather"])}</h2>
<p>Status: <strong>{esc(row["status"])}</strong><br>
Stopped hours: <span class='num'>{esc(row["stopped_hours"])}</span><br>
Work done: {esc(row["work_done"])}</p>
<table><tr><th>Kind</th><th>Name</th><th>Count</th>
<th>Hours each</th><th>Gross</th>
<th>Idle</th><th>Productive</th></tr>{resources}</table>
<p>Linked measurement sheets:</p><ul>{sheets}</ul>
<form method='post' action='/site-diary/{row["id"]}/link-measurement'>
{hidden_search(q)}
<label>Measurement sheet id</label>
<input name='measurement_sheet_id' required dir='ltr'>
<button class='secondary'>Link sheet</button></form>
<p>Linked delays:</p><ul>{delays}</ul>
<form method='post' action='/site-diary/{row["id"]}/link-delay'>
{hidden_search(q)}
<label>Delay kind</label>
<select name='delay_kind' required>
<option value=''>choose</option>
<option value='claim_event'>claim event</option>
<option value='ordered_delay'>ordered delay</option>
</select>
<label>Delay record id</label>
<input name='delay_id' required dir='ltr'>
<button class='secondary'>Link delay</button></form>
<form method='post' action='/site-diary/{row["id"]}/correct'>
{hidden_search(q)}
<div class='grid'>
{_entry_inputs()}
<div><label>Correction reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct diary day</button></form>
<form method='post' action='/site-diary/{row["id"]}/{action_name}'>
{hidden_search(q)}
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_site_diary(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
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
            return error_page(["site diary entry not found"], status=404)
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
                return error_page([f"unknown site diary action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/site-diary{kept_search(form)}")
        self.store.audit(row["contract_id"], f"site_diary_{action}", row["diary_date"])
        return redirect(f"/contracts/{row['contract_id']}/site-diary{kept_search(form)}")

    def import_site_diary(self, contract_id: int, files: Files, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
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
                "<h1>Site diary import</h1>"
                f"<p>Delimiter: {esc(delimiter)}</p>"
                "<p><strong>0 imported</strong> — nothing was imported:</p><ul>"
                + "".join(f"<li>{esc(e)}</li>" for e in errors)
                + f"</ul><p><a href='/contracts/{contract_id}/site-diary{kept_search(form)}'>← Site diary</a></p>"
            )
            return page("Site diary import", body)
        self.store.audit(contract_id, "site_diary_import", f"{imported} days")
        body = (
            "<h1>Site diary import</h1>"
            f"<p>Delimiter: {esc(delimiter)}</p>"
            f"<p><strong>{imported} imported</strong> — days imported.</p>"
            f"<p><a href='/contracts/{contract_id}/site-diary{kept_search(form)}'>← Site diary</a></p>"
        )
        return page("Site diary import", body)

    def site_diary_csv(self, contract_id: int) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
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

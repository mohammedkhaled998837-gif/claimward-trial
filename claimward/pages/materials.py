"""Materials on site page: delivery, installation, claim value."""

from __future__ import annotations

import csv
import io
from typing import Any

from ..importing_table import header_width, read_table_with_lines, value_beyond_header
from ..money import Rounding, fmt, fmt_exact, fmt_qty
from ..store_materials import material_position
from .common import Form, PageHost, Response, _first, _safe_csv_cell, csv_attachment, error_page, esc, page, redirect
from .five_nav import five_nav
from .search import filter_rows, hidden_search, kept_search, search_box

_FIELDS = (
    "reference",
    "name",
    "boq_code",
    "unit",
    "delivered_qty",
    "installed_qty",
    "unit_value",
    "contract_pct",
    "recorded_on",
)
_CORRECT_FIELDS = _FIELDS[1:]


def _inputs() -> str:
    return """
<div><label>اسم المادة Material name *</label><input name='name' required></div>
<div><label>بند المقايسة BOQ item code *</label><input name='boq_code' required autocapitalize='off' spellcheck='false' autocorrect='off' dir='ltr'></div>
<div><label>الوحدة Unit *</label><input name='unit' required></div>
<div><label>الكمية المستلمة Delivered qty *</label><input name='delivered_qty' required inputmode='decimal' dir='ltr'></div>
<div><label>الكمية المركبة Installed qty *</label><input name='installed_qty' required inputmode='decimal' dir='ltr'></div>
<div><label>قيمة الوحدة Unit value *</label><input name='unit_value' required inputmode='decimal' dir='ltr'></div>
<div><label>نسبة العقد % Contract percentage *</label><input name='contract_pct' required inputmode='decimal' dir='ltr'></div>
<div><label>تاريخ التسجيل Recorded on *</label>
<input name='recorded_on' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required dir='ltr'></div>"""


class MaterialsMixin(PageHost):
    def materials_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["رفض — مواد الموقع: العقد مش موجود. contract not found"], status=404)
        rows = self.store.list_materials(contract_id)
        totals = self.store.materials_totals(contract_id)
        rounding = Rounding(contract["rounding_rule"])
        q = query.get("q", "")
        shown = filter_rows(
            rows,
            q,
            lambda r: (r["reference"], r["name"], r["boq_code"], r["unit"], r["status"], r["history"]),
        )
        blocks = [self._material_block(row, rounding, q) for row in shown]
        search = search_box(
            f"/contracts/{contract_id}/materials",
            q,
            len(shown),
            len(rows),
            cancelled=sum(1 for r in rows if r["status"] == "cancelled"),
        )
        nav = five_nav(
            contract_id,
            "materials",
            "تنقل شاشة المواد — Materials screen navigation",
            (f"/contracts/{contract_id}/materials.csv", "تصدير CSV — Export"),
        )
        body = f"""
<h1>المواد في الموقع — Materials on site</h1>
{nav}
<p>المادة اللي وصلت الموقع ولسه ما اتركبتش تدخل المستخلص
بالنسبة اللي العقد بيقولها وانت تكتبها في كل سجل — مفيش
نسبة افتراضية. قيمة المواد في المستخلص تراكمية: اللي في
الموقع (المستلم ناقص المركب) × قيمة الوحدة × نسبة العقد.
لما المادة تتركب قيمتها تخرج من بند المواد والشغل
المقاس في المقايسة هو اللي يحملها، فما تتحسبش مرتين.
النسبة بتتكتب رقم النسبة نفسه: اكتب 75 لو العقد بيقول 75%،
مش 0.75. (Write the percentage itself: write 75 for 75%,
not 0.75.)
(Materials delivered but not yet installed enter the claim
at the percentage the contract states, written by you on
each record — no default. The claim position is cumulative:
on-site quantity x unit value x contract percentage. Once
installed, the value leaves the materials position and the
measured BOQ work carries it, so it is never counted twice.)</p>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>سجلات Records</th><th>مستلم Delivered</th>
<th>مركب Installed</th><th>في الموقع On site</th>
<th>قيمة المواد في المستخلص Materials in claim (cumulative)</th></tr>
<tr><td class='num total'>{totals["standing"]}</td>
<td class='num total'>{fmt_qty(totals["delivered_qty"])}</td>
<td class='num total'>{fmt_qty(totals["installed_qty"])}</td>
<td class='num total'>{fmt_qty(totals["on_site_qty"])}</td>
<td class='num total'>{fmt_exact(totals["claim_cum"])}</td></tr></table></div>
{search}
{"".join(blocks) or ("<p>لسه مفيش مواد مسجلة — no materials recorded yet.</p>" if not rows else "")}
<div class='card noprint'><h2>مادة جديدة — New material</h2>
<form method='post' action='/contracts/{contract_id}/materials'>
{hidden_search(q)}
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required autocapitalize='off' spellcheck='false' autocorrect='off' dir='ltr'></div>
{_inputs()}
</div>
<button>سجل — Record material</button></form></div>
<div class='card noprint'><h2>استيراد CSV — Import</h2>
<p>الأعمدة Columns: {", ".join(_FIELDS)}. أي سطر غلط يعني
0 imported وكل الغلطات بأرقام سطورها.</p>
<form method='post' enctype='multipart/form-data'
action='/contracts/{contract_id}/materials/import'>
{hidden_search(q)}
<div><label>الترميز Encoding *</label>
<select name='encoding' required><option value=''>اختر — choose</option>
<option value='utf-8'>UTF-8</option>
<option value='windows-1256'>Windows-1256</option></select></div>
<input type='file' name='materials_file' accept='.csv,text/csv' required>
<button>استورد — Import materials</button></form></div>"""
        return page(f"المواد في الموقع — Materials on site — {contract['name']}", body)

    def _material_block(self, row: dict[str, Any], rounding: Rounding, q: str) -> str:
        pos = material_position(row, rounding)
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "الغِ بسبب — Cancel" if action_name == "cancel" else "استرجع بسبب — Restore"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["name"])}</h2>
<p>بند المقايسة BOQ item: {esc(row["boq_code"])} |
الوحدة Unit: {esc(row["unit"])} |
الحالة Status: <strong>{esc(row["status"])}</strong><br>
مستلم Delivered: <span class='num'>{fmt_qty(pos["delivered_qty"])}</span> |
مركب Installed: <span class='num'>{fmt_qty(pos["installed_qty"])}</span> |
في الموقع On site: <span class='num'>{fmt_qty(pos["on_site_qty"])}</span> |
قيمة الوحدة Unit value: <span class='num'>{fmt(row["unit_value"])}</span> |
نسبة العقد Contract %: <span class='num'>{esc(row["contract_pct"])}</span> |
في المستخلص In claim: <strong class='num'>{fmt_exact(pos["claim_cum"])}</strong></p>
<form method='post' action='/materials/{row["id"]}/correct'>
{hidden_search(q)}
<div class='grid'>{_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح — Correct material</button></form>
<form method='post' action='/materials/{row["id"]}/{action_name}'>
{hidden_search(q)}
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_material(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["رفض — مواد الموقع: العقد مش موجود. contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_material(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/materials{kept_search(form)}")
        self.store.audit(contract_id, "material", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/materials{kept_search(form)}")

    def material_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_material(entry_id)
        if not row:
            return error_page(["رفض — مواد الموقع: سجل المادة مش موجود. material record not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_material(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_material_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page(
                    [f"رفض — مواد الموقع: إجراء المادة {action} مش معروف. unknown material action {action}"], status=404
                )
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/materials{kept_search(form)}")
        self.store.audit(row["contract_id"], f"material_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/materials{kept_search(form)}")

    def materials_csv(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["رفض — مواد الموقع: العقد مش موجود. contract not found"], status=404)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow([*_FIELDS, "on_site_qty", "claim_cum", "status"])
        for row in self.store.list_materials(contract_id):
            pos = material_position(row, Rounding(contract["rounding_rule"]))
            writer.writerow(
                [_safe_csv_cell(row[k]) for k in _FIELDS]
                + [str(pos["on_site_qty"]), str(pos["claim_cum"]), row["status"]]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            csv_attachment("materials", contract_id),
        )

    def import_materials(self, contract_id: int, form: Form, files: Any) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["رفض — مواد الموقع: العقد مش موجود. contract not found"], status=404)
        upload = (files or {}).get("materials_file")
        if not upload:
            return error_page(
                ["choose a materials CSV file — 0 imported"],
                f"/contracts/{contract_id}/materials{kept_search(form)}",
            )
        filename, data = upload
        encoding = _first(form, "encoding")
        if encoding not in ("utf-8", "windows-1256"):
            return error_page(
                ["encoding must be chosen explicitly as utf-8 or windows-1256 — 0 imported"],
                f"/contracts/{contract_id}/materials{kept_search(form)}",
            )
        try:
            table, _delimiter, starts = read_table_with_lines(filename, data, encoding)
            if not table:
                raise ValueError("رفض — مواد الموقع: الملف فاضي — 0 اتستورد. empty file — 0 imported")
            header = [str(c or "").strip() for c in table[0]]
            width = header_width(header)
            for index, raw in zip(starts[1:], table[1:], strict=True):
                stray = value_beyond_header(raw, width)
                if stray is not None:
                    raise ValueError(
                        f"رفض — مواد الموقع: سطر {index}: القيمة {stray!r} في عمود من غير عنوان (خانات أكتر من {width} عمود عنوان) — 0 اتستورد. line {index}: value {stray!r} sits in a column with no header "
                        f"(more fields than the {width} header columns) — 0 imported"
                    )
            header = header[:width]
            if header[: len(_FIELDS)] != list(_FIELDS):
                raise ValueError(
                    f"رفض — مواد الموقع: العنوان لازم يكون {','.join(_FIELDS)} — 0 اتستورد. header must be {','.join(_FIELDS)} — 0 imported"
                )
            extra = header[len(_FIELDS) :]
            if any(col not in ("on_site_qty", "claim_cum", "status") for col in extra):
                raise ValueError(
                    "رفض — مواد الموقع: الأعمدة الزيادة لازم تكون المصدّرة on_site_qty,claim_cum,status — 0 اتستورد. extra columns must be the exported on_site_qty,claim_cum,status — 0 imported"
                )
            status_at = header.index("status") if "status" in header else None
            rows = []
            for index, raw in zip(starts[1:], table[1:], strict=True):
                if not any(str(c or "").strip() for c in raw):
                    continue
                if any(str(c or "").strip() for c in raw[len(header) :]):
                    raise ValueError(
                        f"رفض — مواد الموقع: سطر {index}: خانات أكتر من {len(header)} عمود عنوان — 0 اتستورد. line {index}: more fields than the {len(header)} header columns — 0 imported"
                    )
                row: dict[str, Any] = {
                    k: ("" if i >= len(raw) or raw[i] is None else str(raw[i])) for i, k in enumerate(_FIELDS)
                }
                if status_at is not None:
                    row["status"] = "" if status_at >= len(raw) or raw[status_at] is None else str(raw[status_at])
                row["_line"] = index
                rows.append(row)
            count = self.store.import_materials(contract_id, rows)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/materials{kept_search(form)}")
        self.store.audit(contract_id, "materials_import", str(count))
        return redirect(f"/contracts/{contract_id}/materials{kept_search(form)}")

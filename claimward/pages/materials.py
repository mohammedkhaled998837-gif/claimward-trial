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
<div><label>Material name *</label><input name='name' required></div>
<div><label>BOQ item code *</label><input name='boq_code' required autocapitalize='off' spellcheck='false' autocorrect='off' dir='ltr'></div>
<div><label>Unit *</label><input name='unit' required></div>
<div><label>Delivered qty *</label><input name='delivered_qty' required inputmode='decimal' dir='ltr'></div>
<div><label>Installed qty *</label><input name='installed_qty' required inputmode='decimal' dir='ltr'></div>
<div><label>Unit value *</label><input name='unit_value' required inputmode='decimal' dir='ltr'></div>
<div><label>Contract percentage % *</label><input name='contract_pct' required inputmode='decimal' dir='ltr'></div>
<div><label>Recorded on *</label>
<input name='recorded_on' placeholder='YYYY-MM-DD or DD/MM/YYYY' required dir='ltr'></div>"""


class MaterialsMixin(PageHost):
    def materials_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["Refused — materials on site: contract not found."], status=404)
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
            "Materials screen navigation",
            (f"/contracts/{contract_id}/materials.csv", "Export CSV"),
        )
        body = f"""
<h1>Materials on site</h1>
{nav}
<p>Materials that have reached the site and are not yet
installed enter the claim at the percentage the contract
states, which you write on each record — there is no default
percentage. The materials value in the claim is cumulative:
what is on site (delivered minus installed) × unit value ×
contract percentage. Once a material is installed, its value
leaves the materials line and the measured BOQ work carries
it, so it is never counted twice. Write the percentage itself:
write 75 if the contract says 75%, not 0.75.</p>
<div class='card'><h2>Totals</h2>
<table><tr><th>Records</th><th>Delivered</th>
<th>Installed</th><th>On site</th>
<th>Materials in claim (cumulative)</th></tr>
<tr><td class='num total'>{totals["standing"]}</td>
<td class='num total'>{fmt_qty(totals["delivered_qty"])}</td>
<td class='num total'>{fmt_qty(totals["installed_qty"])}</td>
<td class='num total'>{fmt_qty(totals["on_site_qty"])}</td>
<td class='num total'>{fmt_exact(totals["claim_cum"])}</td></tr></table></div>
{search}
{"".join(blocks) or ("<p>No materials recorded yet.</p>" if not rows else "")}
<div class='card noprint'><h2>New material</h2>
<form method='post' action='/contracts/{contract_id}/materials'>
{hidden_search(q)}
<div class='grid'>
<div><label>Reference *</label><input name='reference' required autocapitalize='off' spellcheck='false' autocorrect='off' dir='ltr'></div>
{_inputs()}
</div>
<button>Record material</button></form></div>
<div class='card noprint'><h2>Import CSV</h2>
<p>Columns: {", ".join(_FIELDS)}. Any wrong line means
0 imported, with every error carrying its line number.</p>
<form method='post' enctype='multipart/form-data'
action='/contracts/{contract_id}/materials/import'>
{hidden_search(q)}
<div><label>Encoding *</label>
<select name='encoding' required><option value=''>choose</option>
<option value='utf-8'>UTF-8</option>
<option value='windows-1256'>Windows-1256</option></select></div>
<input type='file' name='materials_file' accept='.csv,text/csv' required>
<button>Import materials</button></form></div>"""
        return page(f"Materials on site — {contract['name']}", body)

    def _material_block(self, row: dict[str, Any], rounding: Rounding, q: str) -> str:
        pos = material_position(row, rounding)
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel with reason" if action_name == "cancel" else "Restore with reason"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["name"])}</h2>
<p>BOQ item: {esc(row["boq_code"])} |
Unit: {esc(row["unit"])} |
Status: <strong>{esc(row["status"])}</strong><br>
Delivered: <span class='num'>{fmt_qty(pos["delivered_qty"])}</span> |
Installed: <span class='num'>{fmt_qty(pos["installed_qty"])}</span> |
On site: <span class='num'>{fmt_qty(pos["on_site_qty"])}</span> |
Unit value: <span class='num'>{fmt(row["unit_value"])}</span> |
Contract %: <span class='num'>{esc(row["contract_pct"])}</span> |
In claim: <strong class='num'>{fmt_exact(pos["claim_cum"])}</strong></p>
<form method='post' action='/materials/{row["id"]}/correct'>
{hidden_search(q)}
<div class='grid'>{_inputs()}
<div><label>Correction reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct material</button></form>
<form method='post' action='/materials/{row["id"]}/{action_name}'>
{hidden_search(q)}
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_material(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["Refused — materials on site: contract not found."], status=404)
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
            return error_page(["Refused — materials on site: material record not found."], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_material(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_material_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"Refused — materials on site: unknown material action {action}."], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/materials{kept_search(form)}")
        self.store.audit(row["contract_id"], f"material_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/materials{kept_search(form)}")

    def materials_csv(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["Refused — materials on site: contract not found."], status=404)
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
            return error_page(["Refused — materials on site: contract not found."], status=404)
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
                raise ValueError("Refused — materials on site: empty file — 0 imported")
            header = [str(c or "").strip() for c in table[0]]
            width = header_width(header)
            for index, raw in zip(starts[1:], table[1:], strict=True):
                stray = value_beyond_header(raw, width)
                if stray is not None:
                    raise ValueError(
                        f"Refused — materials on site: line {index}: value {stray!r} sits in a column with no header "
                        f"(more fields than the {width} header columns) — 0 imported"
                    )
            header = header[:width]
            if header[: len(_FIELDS)] != list(_FIELDS):
                raise ValueError(f"Refused — materials on site: header must be {','.join(_FIELDS)} — 0 imported")
            extra = header[len(_FIELDS) :]
            if any(col not in ("on_site_qty", "claim_cum", "status") for col in extra):
                raise ValueError(
                    "Refused — materials on site: extra columns must be the exported on_site_qty,claim_cum,status — 0 imported"
                )
            status_at = header.index("status") if "status" in header else None
            rows = []
            for index, raw in zip(starts[1:], table[1:], strict=True):
                if not any(str(c or "").strip() for c in raw):
                    continue
                if any(str(c or "").strip() for c in raw[len(header) :]):
                    raise ValueError(
                        f"Refused — materials on site: line {index}: more fields than the {len(header)} header columns — 0 imported"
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

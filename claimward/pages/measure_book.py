"""Measurement book page: dimensional lines and the claim check."""

from __future__ import annotations

import csv
import io
from typing import Any

from ..money import fmt_plain, fmt_qty
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect

_FIELDS = (
    "reference",
    "item_code",
    "kind",
    "location",
    "sketch_ref",
    "measured_on",
    "measured_by",
    "length",
    "width",
    "depth",
    "count",
)
_CORRECT_FIELDS = _FIELDS[1:]


def _inputs() -> str:
    return """
<div><label>Item code *</label><input name='item_code' required></div>
<div><label>Kind *</label><select name='kind' required>
<option value=''>— Choose —</option>
<option value='add'>Add</option>
<option value='deduct'>Deduct</option></select></div>
<div><label>Location *</label><input name='location' required></div>
<div><label>Sketch reference *</label><input name='sketch_ref' required></div>
<div><label>Measured on (YYYY-MM-DD) *</label><input name='measured_on' required></div>
<div><label>Measured by *</label><input name='measured_by' required></div>
<div><label>Length *</label><input name='length' required></div>
<div><label>Width *</label><input name='width' required></div>
<div><label>Depth *</label><input name='depth' required></div>
<div><label>Count *</label><input name='count' required></div>"""


class MeasureBookMixin(PageHost):
    def measure_book_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_measure_book(contract_id)
        check = self.store.measure_book_check(contract_id)
        check_rows = "".join(
            f"<tr><td class='code'>{esc(c['code'])}</td><td>{esc(c['description'])}</td>"
            f"<td>{esc(c['unit'])}</td><td class='num'>{fmt_qty(c['boq_qty'])}</td>"
            f"<td class='num'>{fmt_qty(c['book_qty'])}</td>"
            f"<td class='num'>{c['book_lines']}</td>"
            f"<td class='num'>"
            + (fmt_qty(c["claim_qty"]) if c["claim_qty"] is not None else "no claim line yet")
            + f"</td><td class='num'>{fmt_qty(c['difference'])}</td>"
            + ("<td><strong>book over BOQ</strong></td>" if c["over_boq"] else "<td></td>")
            + "</tr>"
            for c in check
        )
        blocks = [self._measure_book_block(row) for row in rows]
        body = f"""
<h1>Measurement book</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a> |
<a href='/contracts/{contract_id}/measure-book.csv'>Export</a></p>
<p>Each measurement line with its dimensions: length × width ×
depth × count for a BOQ item, with the sketch reference it was
measured from, add or deduct by explicit choice. You write the
four dimensions — write 1 where a dimension does not apply, and
no dimension is assumed. The book total for each item is
compared with the BOQ quantity and with the latest cumulative
quantity in the claims, and the difference is named: book ahead
of the claim means measured work not yet entered, and claim
ahead of the book means a quantity with no dimensional
measurement behind it.
(Each line is length x width x depth x count for a BOQ item
with its sketch reference, add or deduct chosen explicitly.
Write 1 where a dimension does not apply. The book total per
item is checked against the BOQ quantity and the latest claim
cumulative quantity, and the difference is named.)</p>
<div class='card'><h2>Quantity check</h2>
<table><tr><th>Item</th><th>Description</th><th>Unit</th>
<th>BOQ</th><th>Book</th><th>Lines</th>
<th>Latest claim</th><th>Difference</th><th></th></tr>
{check_rows}</table></div>
{"".join(blocks) or "<p>no measurement book lines yet.</p>"}
<div class='card'><h2>New line</h2>
<form method='post' action='/contracts/{contract_id}/measure-book'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
{_inputs()}
</div>
<button>Record line</button></form></div>"""
        return page("Measurement book", body)

    def _measure_book_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "Cancel" if action_name == "cancel" else "Restore"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["item_code"])} ({esc(row["kind"])})</h2>
<p>Location: {esc(row["location"])} |
Sketch: {esc(row["sketch_ref"])} |
Status: <strong>{esc(row["status"])}</strong><br>
Measured: {esc(row["measured_on"])} by {esc(row["measured_by"])}<br>
{fmt_qty(row["length"])} × {fmt_qty(row["width"])} × {fmt_qty(row["depth"])}
× {fmt_plain(row["count"])} = <strong>{fmt_qty(row["quantity"])}</strong></p>
<form method='post' action='/measure-book/{row["id"]}/correct'>
<div class='grid'>{_inputs()}
<div><label>Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>Correct line</button></form>
<form method='post' action='/measure-book/{row["id"]}/{action_name}'>
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_measure_book(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_measure_book(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/measure-book")
        self.store.audit(contract_id, "measure_book", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/measure-book")

    def measure_book_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_measure_book(entry_id)
        if not row:
            return error_page(["measurement book line not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_measure_book(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_measure_book_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown measurement book action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/measure-book")
        self.store.audit(row["contract_id"], f"measure_book_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/measure-book")

    def measure_book_csv(self, contract_id: int) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow([*_FIELDS, "quantity", "status"])
        for row in self.store.list_measure_book(contract_id):
            writer.writerow([_safe_csv_cell(row[k]) for k in _FIELDS] + [row["quantity"], row["status"]])
        writer.writerow([])
        writer.writerow(["item_code", "unit", "boq_qty", "book_qty", "claim_qty", "difference"])
        for c in self.store.measure_book_check(contract_id):
            writer.writerow(
                [
                    _safe_csv_cell(c["code"]),
                    _safe_csv_cell(c["unit"]),
                    str(c["boq_qty"]),
                    str(c["book_qty"]),
                    "" if c["claim_qty"] is None else str(c["claim_qty"]),
                    str(c["difference"]),
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode(),
            {"Content-Disposition": "attachment; filename=measure-book.csv"},
        )

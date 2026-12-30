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
<div><label>كود البند Item code *</label><input name='item_code' required></div>
<div><label>النوع Kind *</label><select name='kind' required>
<option value=''>— اختر Choose —</option>
<option value='add'>إضافة Add</option>
<option value='deduct'>خصم Deduct</option></select></div>
<div><label>الموقع Location *</label><input name='location' required></div>
<div><label>مرجع الكروكي Sketch reference *</label><input name='sketch_ref' required></div>
<div><label>تاريخ القياس Measured on (YYYY-MM-DD) *</label><input name='measured_on' required></div>
<div><label>قاسه Measured by *</label><input name='measured_by' required></div>
<div><label>الطول Length *</label><input name='length' required></div>
<div><label>العرض Width *</label><input name='width' required></div>
<div><label>العمق Depth *</label><input name='depth' required></div>
<div><label>العدد Count *</label><input name='count' required></div>"""


class MeasureBookMixin(PageHost):
    def measure_book_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["العقد مش موجود — contract not found"], status=404)
        rows = self.store.list_measure_book(contract_id)
        check = self.store.measure_book_check(contract_id)
        check_rows = "".join(
            f"<tr><td class='code'>{esc(c['code'])}</td><td>{esc(c['description'])}</td>"
            f"<td>{esc(c['unit'])}</td><td class='num'>{fmt_qty(c['boq_qty'])}</td>"
            f"<td class='num'>{fmt_qty(c['book_qty'])}</td>"
            f"<td class='num'>{c['book_lines']}</td>"
            f"<td class='num'>"
            + (fmt_qty(c["claim_qty"]) if c["claim_qty"] is not None else "لسه مفيش سطر مستخلص — no claim line yet")
            + f"</td><td class='num'>{fmt_qty(c['difference'])}</td>"
            + ("<td><strong>الدفتر عدّى المقايسة — book over BOQ</strong></td>" if c["over_boq"] else "<td></td>")
            + "</tr>"
            for c in check
        )
        blocks = [self._measure_book_block(row) for row in rows]
        body = f"""
<h1>دفتر الحصر — Measurement book</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a> |
<a href='/contracts/{contract_id}/measure-book.csv'>تصدير CSV — Export</a></p>
<p>كل سطر حصر بأبعاده: الطول × العرض × العمق × العدد لبند
من المقايسة، بمرجع الكروكي اللي اتقاس منه، إضافة أو خصم
باختيار صريح. الأبعاد الأربعة انت تكتبها — اكتب 1 لو البعد
مش منطبق، ومفيش بعد بيُفترض. إجمالي الدفتر لكل بند بيقارن
بكمية المقايسة وبآخر كمية تراكمية في المستخلصات، والفرق
بيتسمّى: دفتر قدام المستخلص يعني شغل متقاس لسه ما دخلش،
ومستخلص قدام الدفتر يعني كمية من غير حصر أبعاد وراها.
(Each line is length x width x depth x count for a BOQ item
with its sketch reference, add or deduct chosen explicitly.
Write 1 where a dimension does not apply. The book total per
item is checked against the BOQ quantity and the latest claim
cumulative quantity, and the difference is named.)</p>
<div class='card'><h2>فحص الكميات — Quantity check</h2>
<table><tr><th>البند Item</th><th>الوصف Description</th><th>الوحدة Unit</th>
<th>المقايسة BOQ</th><th>الدفتر Book</th><th>سطور Lines</th>
<th>آخر مستخلص Latest claim</th><th>الفرق Difference</th><th></th></tr>
{check_rows}</table></div>
{"".join(blocks) or "<p>لسه مفيش سطور حصر — no measurement book lines yet.</p>"}
<div class='card'><h2>سطر حصر جديد — New line</h2>
<form method='post' action='/contracts/{contract_id}/measure-book'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
{_inputs()}
</div>
<button>سجل — Record line</button></form></div>"""
        return page("دفتر الحصر", body)

    def _measure_book_block(self, row: dict[str, Any]) -> str:
        action_name = "cancel" if row["status"] == "standing" else "restore"
        action_label = "الغِ بسبب — Cancel" if action_name == "cancel" else "استرجع بسبب — Restore"
        return f"""
<div class='card'><h2>{esc(row["reference"])} — {esc(row["item_code"])} ({esc(row["kind"])})</h2>
<p>الموقع Location: {esc(row["location"])} |
الكروكي Sketch: {esc(row["sketch_ref"])} |
الحالة Status: <strong>{esc(row["status"])}</strong><br>
اتقاس Measured: {esc(row["measured_on"])} بواسطة by {esc(row["measured_by"])}<br>
{fmt_qty(row["length"])} × {fmt_qty(row["width"])} × {fmt_qty(row["depth"])}
× {fmt_plain(row["count"])} = <strong>{fmt_qty(row["quantity"])}</strong></p>
<form method='post' action='/measure-book/{row["id"]}/correct'>
<div class='grid'>{_inputs()}
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح — Correct line</button></form>
<form method='post' action='/measure-book/{row["id"]}/{action_name}'>
<input name='reason' placeholder='السبب Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>"""

    def create_measure_book(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["العقد مش موجود — contract not found"], status=404)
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
            return error_page(["سطر دفتر الحصر مش موجود — measurement book line not found"], status=404)
        try:
            if action == "correct":
                fields = {k: _first(form, k) for k in (*_CORRECT_FIELDS, "reason")}
                self.store.correct_measure_book(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_measure_book_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page(
                    [f"إجراء دفتر حصر مش معروف {action} — unknown measurement book action {action}"], status=404
                )
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/measure-book")
        self.store.audit(row["contract_id"], f"measure_book_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/measure-book")

    def measure_book_csv(self, contract_id: int) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["العقد مش موجود — contract not found"], status=404)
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

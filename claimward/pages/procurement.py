"""Long-lead procurement screen: required-on-site vs order + lead."""

from __future__ import annotations

import csv
import io
from typing import Any

from ..store_procurement import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect
from .register import open_as_of_text_page

_FIELDS = ENTRY_FIELDS


def _float_text(row: dict[str, Any]) -> str:
    if row["delivered_on"]:
        late = row["delivered_late_days"]
        if late > 0:
            return f"delivered {late} days late"
        if late < 0:
            return f"delivered {-late} days early"
        return "delivered on time"
    if row["float_days"] is None:
        return "not ordered yet"
    if row["float_days"] < 0:
        return f"late arrival, float {row['float_days']} days"
    return f"float {row['float_days']} days"


class ProcurementMixin(PageHost):
    def procurement_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, error = open_as_of_text_page(self.store, contract_id, query)
        if error is not None:
            return error
        rows = self.store.list_procurement(contract_id)
        totals = self.store.procurement_totals(contract_id, as_of or None)
        blocks = []
        for r in rows:
            if r["status"] == "standing":
                forms = f"""
<form method='post' action='/procurement/{r["id"]}/correct'>
<input name='item' value='{esc(r["item"])}' required>
<input name='supplier' value='{esc(r["supplier"])}' required>
<input name='required_on_site' value='{esc(r["required_on_site"])}' required>
<input name='lead_weeks' value='{r["lead_weeks"]}' required>
<input name='order_date' value='{esc(r["order_date"] or "")}'
 placeholder='Order date YYYY-MM-DD'>
<input name='delivered_on' value='{esc(r["delivered_on"] or "")}'
 placeholder='Delivered YYYY-MM-DD'>
<input name='reason' placeholder='correction reason' required>
<button class='secondary'>Correct</button></form>
<form method='post' action='/procurement/{r["id"]}/cancel'>
<input name='reason' placeholder='cancellation reason' required>
<button class='secondary'>Cancel</button></form>"""
            else:
                forms = f"""
<form method='post' action='/procurement/{r["id"]}/restore'>
<input name='reason' placeholder='restoration reason' required>
<button class='secondary'>Restore</button></form>"""
            blocks.append(f"""
<div class='card'><h2>{esc(r["reference"])} — {esc(r["item"])}</h2>
<p>{f"({esc(r['status'])})<br>" if r["status"] != "standing" else ""}
Supplier: {esc(r["supplier"])} |
Required on site: {esc(r["required_on_site"])} |
Lead: {r["lead_weeks"]} weeks<br>
Latest order: {esc(r["latest_order_date"])} |
Ordered: {esc(r["order_date"] or "—")} |
Expected arrival: {esc(r["expected_arrival"] or "—")} |
Delivered: {esc(r["delivered_on"] or "—")}<br>
{_float_text(r)}</p>
{forms}
<p><small>{esc(r["history"])}</small></p></div>""")
        if as_of:
            overdue = (
                ", ".join(f"{esc(ref)} overdue to order by {d} days" for ref, d in totals["overdue_to_order"])
                or "none overdue to order"
            )
            overdue_line = f"Overdue to order as of {esc(as_of)}: {overdue}"
        else:
            overdue_line = "enter an as-of date to judge overdue orders"
        late = ", ".join(esc(ref) for ref in totals["late_arrival"]) or "—"
        next_latest = totals["next_latest_order"]
        next_line = f"{esc(next_latest[0])} latest order {esc(next_latest[1])}" if next_latest else "—"
        body = f"""
<h1>Long-lead procurement</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a> |
<a href='/contracts/{contract_id}/procurement.csv'>CSV — Export</a></p>
<p>Equipment and materials whose manufacture or shipping takes
weeks must be ordered a lead time before they are needed on
site. For every item the engineer writes its required-on-site
date and the lead time in weeks from the supplier's quotation
himself: the program invents no lead time and a blank field is
rejected by name. The latest order date is the required date
minus the lead time, and after the order date is recorded the
expected arrival is the order date plus the lead time, and the
float is the required date minus the expected arrival, so a
negative float is a named late arrival. An item not yet ordered
is judged for overdue ordering only at an as-of date written by
the user, and a blank delivery means it has not yet been
delivered. Correcting, cancelling and restoring are done with a
reason, and the history is kept. (The engineer writes the
required-on-site date and the lead time in weeks from the
supplier's quotation for every item; latest order is required
minus lead, expected arrival is order plus lead, float is
required minus arrival, and overdue-to-order is judged only at a
user-entered as-of date.)</p>
<form method='get' action='/contracts/{contract_id}/procurement'>
<label>As of <input name='as_of' placeholder='YYYY-MM-DD'
value='{esc(as_of)}' required></label>
<button class='secondary'>Judge overdue orders</button></form>
<p>Standing items: {totals["standing"]} |
Ordered: {totals["ordered"]} |
Not ordered: {totals["not_ordered"]} |
Delivered: {totals["delivered"]} |
Cancelled: {totals["cancelled"]}<br>
Late arrival: {late} |
Next latest order: {next_line}<br>{overdue_line}</p>
{"".join(blocks) or "<p>No long-lead procurement items recorded yet.</p>"}
<div class='card'><h2>New item</h2>
<form method='post' action='/contracts/{contract_id}/procurement'>
<div class='grid'>
<div><label>Reference *</label>
<input name='reference' required></div>
<div><label>Item *</label>
<input name='item' required></div>
<div><label>Supplier *</label>
<input name='supplier' required></div>
<div><label>Required on site *</label>
<input name='required_on_site' placeholder='YYYY-MM-DD' required></div>
<div><label>Lead weeks *</label>
<input name='lead_weeks' required></div>
<div><label>Order date</label>
<input name='order_date' placeholder='YYYY-MM-DD'></div>
<div><label>Delivered on</label>
<input name='delivered_on' placeholder='YYYY-MM-DD'></div>
</div><button>Record</button></form></div>"""
        return page("Long-lead procurement", body)

    def create_procurement(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_procurement(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/procurement")
        self.store.audit(contract_id, "procurement", fields["reference"])
        return redirect(f"/contracts/{contract_id}/procurement")

    def procurement_action(self, record_id: int, form: Form, action: str) -> Response:
        record = self.store.get_procurement(record_id)
        if not record:
            return error_page(["procurement item not found"], status=404)
        back = f"/contracts/{record['contract_id']}/procurement"
        try:
            if action == "correct":
                self.store.correct_procurement(
                    record_id,
                    {k: _first(form, k) for k in (*_FIELDS[1:], "reason")},
                )
            elif action == "cancel":
                self.store.set_procurement_status(record_id, "cancelled", _first(form, "reason"))
            elif action == "restore":
                self.store.set_procurement_status(record_id, "standing", _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown procurement action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], back)
        self.store.audit(record["contract_id"], f"procurement_{action}", record["reference"])
        return redirect(back)

    def procurement_csv(self, contract_id: int) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "reference",
                "item",
                "supplier",
                "required_on_site",
                "lead_weeks",
                "latest_order_date",
                "order_date",
                "expected_arrival",
                "float_days",
                "delivered_on",
                "delivered_late_days",
                "status",
            ]
        )
        for r in self.store.list_procurement(contract_id):
            writer.writerow(
                [
                    _safe_csv_cell(r["reference"]),
                    _safe_csv_cell(r["item"]),
                    _safe_csv_cell(r["supplier"]),
                    r["required_on_site"],
                    r["lead_weeks"],
                    r["latest_order_date"],
                    r["order_date"] or "",
                    r["expected_arrival"] or "",
                    "" if r["float_days"] is None else r["float_days"],
                    r["delivered_on"] or "",
                    "" if r["delivered_late_days"] is None else r["delivered_late_days"],
                    r["status"],
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=procurement-{contract_id}.csv"},
        )

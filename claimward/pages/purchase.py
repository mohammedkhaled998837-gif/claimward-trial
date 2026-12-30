"""Purchase orders, delivery notes, supplier invoices page."""

from __future__ import annotations

import csv
import io
from typing import Any

from ..importing_table import header_width, open_table, value_beyond_header
from ..money import fmt, fmt_exact, fmt_qty, parse_decimal
from .common import (
    Files,
    Form,
    PageHost,
    Response,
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


def _fields(form: Form, names: tuple[str, ...]) -> dict[str, str]:
    return {name: _first(form, name) for name in names}


def _qty_fields(form: Form, lines: list[dict[str, Any]], with_price: bool = False) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in lines:
        fields[f"qty_{line['id']}"] = _first(form, f"qty_{line['id']}")
        if with_price:
            fields[f"price_{line['id']}"] = _first(form, f"price_{line['id']}")
    return fields


class PurchaseMixin(PageHost):
    def purchase_orders_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found; nothing was saved"], status=404)
        orders = self.store.list_purchase_orders(contract_id)
        q = query.get("q", "")
        # Delivery/invoice references and dates are shown in each
        # order block, so search reads them too; matches computed
        # for filtering are reused by the blocks below.
        matches = {int(o["id"]): self.store.purchase_match(int(o["id"])) for o in orders} if q.strip() else {}
        shown = filter_rows(
            orders,
            q,
            lambda o: (
                o["reference"],
                o["supplier"],
                o["status"],
                o["ordered_on"],
                o["history"],
                *(f"{line['description']} {line['unit']}" for line in o["lines"]),
                *(
                    f"{child['reference']} {child.get('delivered_on') or child.get('invoiced_on') or ''} "
                    f"{child.get('due_on') or ''} {child['status']} {child.get('history') or ''}"
                    for child in matches.get(int(o["id"]), {}).get("deliveries", [])
                    + matches.get(int(o["id"]), {}).get("invoices", [])
                ),
            ),
        )
        blocks = [self._purchase_block(order, q, matches.get(int(order["id"]))) for order in shown]
        search = search_box(
            f"/contracts/{contract_id}/purchase-orders",
            q,
            len(shown),
            len(orders),
            cancelled=sum(1 for o in orders if o["status"] == "cancelled"),
        )
        nav = five_nav(
            contract_id,
            "purchase-orders",
            "Purchase orders screen navigation",
        )
        body = f"""
<h1>Purchase orders, deliveries, supplier invoices</h1>
{nav}
<p>Three-way match: what is payable to the supplier is the
smallest of the ordered quantity, the received quantity (on
standing delivery notes) and the invoiced quantity, at the
purchase order price, allocated invoice by invoice in order
so the total never exceeds the order value. Price variance
and any invoiced quantity above what was ordered or received
are named not payable and are never paid silently. Partial
delivery and delivery over the ordered quantity are shown by
quantity. Payment terms in days are entered by the user on
the order from their agreement with the supplier; the program
does not invent terms. An invoice due date is its date plus
the written terms days. In a delivery or invoice a
blank quantity line means that line is not in this document;
at least one quantity is required in the document.</p>
{search}
{"".join(blocks) or ("<p>no purchase orders yet.</p>" if not orders else "")}
<div class='card noprint'><h2>New purchase order</h2>
<form method='post' action='/contracts/{contract_id}/purchase-orders'>
{hidden_search(q)}
<div class='grid'>
<div><label>Reference *</label><input name='reference' required autocapitalize='off' spellcheck='false' autocorrect='off' dir='ltr'></div>
<div><label>Supplier *</label><input name='supplier' required></div>
<div><label>Ordered on *</label>
<input name='ordered_on' required placeholder='YYYY-MM-DD or DD/MM/YYYY' dir='ltr'></div>
<div><label>Payment terms days *</label>
<input name='payment_terms_days' required inputmode='numeric' dir='ltr'></div>
</div><button>Record purchase order</button></form></div>"""
        return page(
            f"Purchase orders, deliveries, supplier invoices — {contract['name']}",
            body,
        )

    def _purchase_block(self, order: dict[str, Any], q: str, match: dict[str, Any] | None = None) -> str:
        if match is None:
            match = self.store.purchase_match(int(order["id"]))
        rows = "".join(
            "<tr>"
            f"<td>{esc(row['description'])}</td><td>{esc(row['unit'])}</td>"
            f"<td class='num'>{fmt_qty(row['qty_ordered_dec'])}</td>"
            f"<td class='num'>{fmt(row['unit_price_dec'])}</td>"
            f"<td class='num'>{fmt_qty(row['received'])}</td>"
            f"<td class='num'>{fmt_qty(row['invoiced'])}</td>"
            f"<td class='num'>{fmt_qty(row['still_to_deliver'])}</td>"
            f"<td class='num'>{fmt_qty(row['over_delivered'])}</td>"
            f"<td class='num'>{fmt_qty(row['received_not_invoiced'])}</td></tr>"
            for row in match["lines"]
        )
        invoices = "".join(
            "<tr>"
            f"<td>{esc(inv['reference'])}</td><td>{esc(inv['invoiced_on'])}</td>"
            f"<td>{esc(inv['due_on'])}</td><td>{esc(inv['status'])}</td>"
            f"<td class='num'>{fmt_exact(inv['invoiced_total'])}</td>"
            f"<td class='num'>{fmt_exact(inv['payable'])}</td>"
            f"<td class='num'>{fmt_exact(inv['not_payable'])}</td>"
            f"<td>{self._status_form('supplier-invoices', inv, q)}</td></tr>"
            for inv in match["invoices"]
        )
        deliveries = "".join(
            "<tr>"
            f"<td>{esc(dn['reference'])}</td><td>{esc(dn['delivered_on'])}</td>"
            f"<td>{esc(dn['status'])}</td>"
            f"<td>{self._status_form('deliveries', dn, q)}</td></tr>"
            for dn in match["deliveries"]
        )
        qty_inputs = "".join(
            f"<div><label>{esc(line['description'])} ({esc(line['unit'])})</label><input name='qty_{line['id']}' inputmode='decimal' dir='ltr'></div>"
            for line in order["lines"]
        )
        invoice_inputs = "".join(
            f"<div><label>{esc(line['description'])} Qty</label>"
            f"<input name='qty_{line['id']}' inputmode='decimal' dir='ltr'></div>"
            f"<div><label>{esc(line['description'])} Invoice price</label>"
            f"<input name='price_{line['id']}' inputmode='decimal' dir='ltr'></div>"
            for line in order["lines"]
        )
        po_id = order["id"]
        return f"""
<div class='card'><h2>{esc(order["reference"])} — {esc(order["supplier"])}</h2>
<p>Ordered: {esc(order["ordered_on"])} ·
Terms: {esc(order["payment_terms_days"])} days ·
Status: <strong>{esc(order["status"])}</strong><br>
PO total: <strong class='num total'>{fmt_exact(match["po_total"])}</strong> ·
Invoiced: <span class='num total'>{fmt_exact(match["invoiced_total"])}</span> ·
Payable: <strong class='num total'>{fmt_exact(match["payable_total"])}</strong> ·
Not payable: <span class='num total'>{fmt_exact(match["not_payable_total"])}</span><span class='noprint'> ·
<a href='/purchase-orders/{po_id}/match.csv'>match statement CSV</a></span></p>
<table><tr><th>Line</th><th>Unit</th><th>Ordered</th>
<th>PO price</th><th>Received</th><th>Invoiced</th>
<th>To deliver</th><th>Over</th>
<th>Received not invoiced</th></tr>{rows}</table>
<h3>Delivery notes</h3>
<table><tr><th>Reference</th><th>Date</th><th>Status</th><th></th></tr>{deliveries}</table>
<h3>Supplier invoices</h3>
<table><tr><th>Reference</th><th>Date</th><th>Due</th><th>Status</th>
<th>Invoiced</th><th>Payable</th><th>Not payable</th><th></th></tr>{invoices}</table>
<form method='post' action='/purchase-orders/{po_id}/lines'>{hidden_search(q)}<div class='grid'>
<div><label>Description *</label><input name='description' required></div>
<div><label>Unit *</label><input name='unit' required></div>
<div><label>Qty ordered *</label><input name='qty_ordered' required inputmode='decimal' dir='ltr'></div>
<div><label>Unit price *</label><input name='unit_price' required inputmode='decimal' dir='ltr'></div>
</div><button class='secondary'>Add line</button></form>
<form method='post' enctype='multipart/form-data'
action='/purchase-orders/{po_id}/import-lines'>
{hidden_search(q)}
<label>Import lines CSV (description,unit,qty_ordered,unit_price)</label>
<input type='file' name='lines_file' accept='.csv,text/csv' required>
<select name='encoding' required><option value=''>Choose encoding</option>
<option value='utf-8'>UTF-8</option>
<option value='windows-1256'>Windows-1256</option></select>
<button class='secondary'>Import</button></form>
<form method='post' action='/purchase-orders/{po_id}/deliveries'>{hidden_search(q)}<div class='grid'>
<div><label>Delivery reference *</label><input name='reference' required autocapitalize='off' spellcheck='false' autocorrect='off' dir='ltr'></div>
<div><label>Delivered on *</label>
<input name='delivered_on' required placeholder='YYYY-MM-DD or DD/MM/YYYY' dir='ltr'></div>
{qty_inputs}</div>
<button class='secondary'>Record delivery</button></form>
<form method='post' action='/purchase-orders/{po_id}/invoices'>{hidden_search(q)}<div class='grid'>
<div><label>Invoice reference *</label><input name='reference' required autocapitalize='off' spellcheck='false' autocorrect='off' dir='ltr'></div>
<div><label>Invoiced on *</label>
<input name='invoiced_on' required placeholder='YYYY-MM-DD or DD/MM/YYYY' dir='ltr'></div>
{invoice_inputs}</div>
<button class='secondary'>Record invoice</button></form>
<form method='post' action='/purchase-orders/{po_id}/correct'>{hidden_search(q)}<div class='grid'>
<div><label>Corrected terms days *</label>
<input name='payment_terms_days' required inputmode='numeric' dir='ltr'></div>
<div><label>Reason *</label><input name='reason' required></div></div>
<button class='secondary'>Correct terms</button></form>
{self._status_form("purchase-orders", order, q)}
<p><small>{esc(order["history"])}</small></p></div>"""

    def _status_form(self, kind: str, row: dict[str, Any], q: str) -> str:
        action = "cancel" if row["status"] == "standing" else "restore"
        label = "Cancel" if action == "cancel" else "Restore"
        return (
            f"<form method='post' action='/{kind}/{row['id']}/{action}'>"
            f"{hidden_search(q)}"
            "<input name='reason' placeholder='Reason' required>"
            f"<button class='secondary'>{label}</button></form>"
        )

    def _back(self, po_id: int) -> str:
        orders = self.store.conn.execute("SELECT contract_id FROM purchase_orders WHERE id=?", (po_id,)).fetchone()
        return f"/contracts/{orders[0]}/purchase-orders" if orders else "/"

    def _audit_purchase(self, po_id: int, action: str, detail: str = "") -> None:
        row = self.store.conn.execute(
            "SELECT contract_id, reference FROM purchase_orders WHERE id=?", (po_id,)
        ).fetchone()
        if row:
            self.store.audit(int(row[0]), action, detail or str(row[1]))

    def create_purchase_order(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found; nothing was saved"], status=404)
        fields = _fields(form, ("reference", "supplier", "ordered_on", "payment_terms_days"))
        try:
            self.store.create_purchase_order(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/purchase-orders{kept_search(form)}")
        self.store.audit(contract_id, "purchase_order", fields["reference"])
        return redirect(f"/contracts/{contract_id}/purchase-orders{kept_search(form)}")

    def purchase_order_action(self, po_id: int, form: Form, action: str, files: Files) -> Response:
        back = self._back(po_id) + kept_search(form)
        audit_action = ""
        audit_detail = ""
        try:
            if action == "lines":
                fields = _fields(form, ("description", "unit", "qty_ordered", "unit_price"))
                self.store.add_purchase_line(po_id, fields)
                audit_action, audit_detail = "purchase_order_line", fields["description"]
            elif action == "import-lines":
                return self._import_lines(po_id, form, files, back)
            elif action in ("deliveries", "invoices"):
                lines = self.store.purchase_match(po_id)["lines"]
                fields = _fields(
                    form,
                    ("reference", "delivered_on" if action == "deliveries" else "invoiced_on"),
                )
                fields.update(_qty_fields(form, lines, with_price=action == "invoices"))
                if action == "deliveries":
                    self.store.record_delivery(po_id, fields)
                    audit_action = "purchase_delivery"
                else:
                    self.store.record_supplier_invoice(po_id, fields)
                    audit_action = "purchase_invoice"
                audit_detail = fields["reference"]
            elif action == "correct":
                self.store.correct_purchase_terms(po_id, _fields(form, ("payment_terms_days", "reason")))
                audit_action = "purchase_order_correct"
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_purchase_order_status(po_id, status, _first(form, "reason"))
                audit_action = f"purchase_order_{action}"
            else:
                return error_page(
                    [f"unknown purchase action {action}; nothing was saved"],
                    status=404,
                )
        except ValueError as exc:
            return error_page([str(exc)], back)
        self._audit_purchase(po_id, audit_action, audit_detail)
        return redirect(back)

    def _import_lines(self, po_id: int, form: Form, files: Files, back: str) -> Response:
        uploaded = files.get("lines_file")
        if not uploaded:
            return error_page(["choose the lines file — 0 imported"], back)
        filename, data = uploaded
        table, mapping, info, errors = open_table(filename, data, _first(form, "encoding"))
        if errors:
            return error_page([f"0 imported: {e['message']}" for e in errors], back)
        # The match statement this screen exports imports back
        # unchanged: its line rows are the order lines, and the
        # invoice and totals sections after them are a report,
        # never lines. A formula-escaped description ('=...)
        # returns to the text that was entered.
        header = [str(cell or "").strip().lower() for cell in table[0]]
        starts = info.get("line_starts") or list(range(1, len(table) + 1))
        match_export = header[:6] == ["purchase_order", "supplier", "line", "unit", "ordered", "po_price"]
        if match_export:
            mapping = {"description": 2, "unit": 3, "qty": 4, "rate": 5}
            end = next(
                (
                    i
                    for i, row in enumerate(table)
                    if i and row and str(row[0] or "").strip().lower() in ("invoice", "totals", "po_total")
                ),
                len(table),
            )
            table = table[:end]
            starts = starts[:end]
        missing = [name for name in ("description", "unit", "qty", "rate") if name not in mapping]
        if missing:
            return error_page(
                [f"0 imported: missing column(s) {', '.join(missing)} (description,unit,qty_ordered,unit_price)"],
                back,
            )
        rows: list[dict[str, Any]] = []
        problems: list[str] = []
        width = header_width(header)
        for index, row in zip(starts[1:], table[1:], strict=True):
            stray = value_beyond_header(row, width)
            if stray is not None:
                problems.append(
                    f"line {index}: value {stray!r} sits in a column with no header "
                    f"(more fields than the {width} header columns)"
                )
                continue
            if not any(str(cell or "").strip() for cell in row):
                continue
            if any(str(cell or "").strip() for cell in row[len(table[0]) :]):
                problems.append(f"line {index}: more fields than the {len(table[0])} header columns")
                continue
            cells = {
                "description": row[mapping["description"]] if mapping["description"] < len(row) else "",
                "unit": row[mapping["unit"]] if mapping["unit"] < len(row) else "",
                "qty_ordered": row[mapping["qty"]] if mapping["qty"] < len(row) else "",
                "unit_price": row[mapping["rate"]] if mapping["rate"] < len(row) else "",
            }
            if match_export and isinstance(cells["description"], str):
                text = cells["description"]
                if text[:1] == "'" and text[1:2] in ("=", "+", "-", "@"):
                    cells["description"] = text[1:]
            for name in ("description", "unit", "qty_ordered", "unit_price"):
                if not str(cells[name] or "").strip():
                    problems.append(f"line {index}: {name} is empty")
            for name in ("qty_ordered", "unit_price"):
                if str(cells[name] or "").strip():
                    try:
                        value = parse_decimal(cells[name], name)
                        if value <= 0 and name == "qty_ordered":
                            problems.append(f"line {index}: {name} must be more than zero")
                        if value < 0:
                            problems.append(f"line {index}: {name} must not be negative")
                    except ValueError as exc:
                        problems.append(f"line {index}: {exc}")
            rows.append(cells)
        if problems or not rows:
            return error_page(
                ["0 imported — nothing was stored"] + (problems or ["no data rows; 0 imported"]),
                back,
            )
        try:
            self.store.import_purchase_lines(po_id, rows)
        except ValueError as exc:
            return error_page([f"0 imported: {exc}"], back)
        self._audit_purchase(po_id, "purchase_order_lines_import", str(len(rows)))
        return redirect(back)

    def delivery_action(self, delivery_id: int, form: Form, action: str) -> Response:
        row = self.store.conn.execute(
            "SELECT po_id, reference FROM delivery_notes WHERE id=?", (delivery_id,)
        ).fetchone()
        if not row:
            return error_page(["delivery note not found; nothing changed"], status=404)
        back = self._back(int(row[0])) + kept_search(form)
        try:
            status = "cancelled" if action == "cancel" else "standing"
            self.store.set_delivery_status(delivery_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], back)
        self._audit_purchase(int(row[0]), f"purchase_delivery_{action}", str(row[1]))
        return redirect(back)

    def supplier_invoice_action(self, invoice_id: int, form: Form, action: str) -> Response:
        row = self.store.conn.execute(
            "SELECT po_id, reference FROM supplier_invoices WHERE id=?", (invoice_id,)
        ).fetchone()
        if not row:
            return error_page(["supplier invoice not found; nothing changed"], status=404)
        back = self._back(int(row[0])) + kept_search(form)
        try:
            status = "cancelled" if action == "cancel" else "standing"
            self.store.set_supplier_invoice_status(invoice_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], back)
        self._audit_purchase(int(row[0]), f"purchase_invoice_{action}", str(row[1]))
        return redirect(back)

    def purchase_match_csv(self, po_id: int) -> Response:
        try:
            match = self.store.purchase_match(po_id)
        except ValueError as exc:
            return error_page([str(exc)], status=404)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "purchase_order",
                "supplier",
                "line",
                "unit",
                "ordered",
                "po_price",
                "received",
                "invoiced",
                "still_to_deliver",
                "over_delivered",
                "received_not_invoiced",
            ]
        )
        for row in match["lines"]:
            writer.writerow(
                [
                    _safe_csv_cell(match["po"]["reference"]),
                    _safe_csv_cell(match["po"]["supplier"]),
                    _safe_csv_cell(row["description"]),
                    _safe_csv_cell(row["unit"]),
                    row["qty_ordered_dec"],
                    row["unit_price_dec"],
                    row["received"],
                    row["invoiced"],
                    row["still_to_deliver"],
                    row["over_delivered"],
                    row["received_not_invoiced"],
                ]
            )
        writer.writerow(["invoice", "invoiced_on", "due_on", "status", "invoiced_total", "payable", "not_payable"])
        for inv in match["invoices"]:
            writer.writerow(
                [
                    _safe_csv_cell(inv["reference"]),
                    inv["invoiced_on"],
                    inv["due_on"],
                    inv["status"],
                    inv["invoiced_total"],
                    inv["payable"],
                    inv["not_payable"],
                ]
            )
        writer.writerow(
            ["totals", "", "", "", match["invoiced_total"], match["payable_total"], match["not_payable_total"]]
        )
        writer.writerow(["po_total", match["po_total"]])
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            csv_attachment("purchase-match", int(match["po"]["contract_id"]), po_id),
        )

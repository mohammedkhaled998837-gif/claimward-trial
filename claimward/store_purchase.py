"""Purchase orders, delivery notes and supplier invoices.

Three-way match: what is payable on a supplier invoice is the
smallest of ordered, received (standing delivery notes) and
invoiced quantity, at the purchase-order price, allocated invoice
by invoice in recorded order so the payable total never passes
the order total. Price variance and quantities invoiced beyond
what was ordered or received are named not-payable, never paid
silently. Payment terms in days are entered by the user on the
order; the program invents no terms. Money and quantities are
Decimal stored as TEXT.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .money import Rounding, parse_decimal
from .store_fields import reason_text, required_field
from .store_identity import field_date, identity_key
from .store_register import update_entry

if TYPE_CHECKING:
    from .store import Store

ZERO = Decimal(0)

_LABEL_AR = {
    "purchase order": "أمر الشراء",
    "delivery note": "إذن التسليم",
    "supplier invoice": "فاتورة المورد",
}


_required = required_field


_reason = partial(reason_text, ascii_comma=True)


def _positive(fields: dict[str, Any], name: str, *, allow_zero: bool = False) -> Decimal:
    value = parse_decimal(fields.get(name), name)
    if value < ZERO or (value == ZERO and not allow_zero):
        bound = "zero or more" if allow_zero else "more than zero"
        bound_ar = "صفر أو أكتر" if allow_zero else "أكتر من صفر"
        raise ValueError(
            f"رفض — {name} لازم تكون {bound_ar} ومفيش حاجة اتحفظت. {name} must be {bound} — refused, nothing stored"
        )
    return value


def _terms(fields: dict[str, Any]) -> int:
    raw = str(fields.get("payment_terms_days") or "").strip()
    if not raw:
        raise ValueError(
            "رفض — مدة شروط الدفع payment_terms_days مطلوبة: اكتب شروط المورد "
            "من أمر الشراء بالأيام — البرنامج ما بيخترعش شروط ومفيش حاجة اتحفظت. "
            "payment_terms_days is required: write the supplier terms "
            "from the order (days) — the program invents no terms; "
            "refused, nothing stored"
        )
    try:
        parsed = parse_decimal(raw, "payment_terms_days")
    except ValueError:
        raise ValueError(
            f"رفض — مدة شروط الدفع payment_terms_days {raw!r} مش عدد أيام صحيح ومفيش حاجة اتحفظت. "
            f"payment_terms_days {raw!r} is not a whole number of days — refused, nothing stored"
        ) from None
    if parsed != parsed.to_integral_value():
        raise ValueError(
            f"رفض — مدة شروط الدفع payment_terms_days {raw!r} مش عدد أيام صحيح ومفيش حاجة اتحفظت. "
            f"payment_terms_days {raw!r} is not a whole number of days — refused, nothing stored"
        )
    days = int(parsed)
    if days < 0 or days > 3650:
        raise ValueError(
            "رفض — مدة شروط الدفع payment_terms_days لازم تكون بين 0 و3650 يوم ومفيش حاجة اتحفظت. "
            "payment_terms_days must be between 0 and 3650 days — refused, nothing stored"
        )
    return days


def _po_row(self: Store, po_id: int) -> dict[str, Any]:
    row = self.conn.execute("SELECT * FROM purchase_orders WHERE id=?", (po_id,)).fetchone()
    if not row:
        raise ValueError("رفض — أمر الشراء مش موجود ومفيش حاجة اتغيرت. purchase order not found — nothing changed")
    return dict(row)


def _standing_po(self: Store, po_id: int) -> dict[str, Any]:
    row = _po_row(self, po_id)
    if row["status"] != "standing":
        raise ValueError(
            f"رفض — أمر الشراء {row['reference']} حالته {row['status']} ومفيش حاجة اتغيرت. "
            f"purchase order {row['reference']} is {row['status']} — nothing changed"
        )
    return row


def _lines(self: Store, po_id: int) -> list[dict[str, Any]]:
    return [
        dict(r) for r in self.conn.execute("SELECT * FROM purchase_order_lines WHERE po_id=? ORDER BY id", (po_id,))
    ]


def _create_purchase_order(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        supplier = _required(fields, "supplier")
        ordered_on = field_date(fields, "ordered_on", required=True)
        assert ordered_on is not None
        terms = _terms(fields)
        for row in self.conn.execute("SELECT reference FROM purchase_orders WHERE contract_id=?", (contract_id,)):
            if identity_key(row[0]) == identity_key(reference):
                raise ValueError(
                    f"رفض — أمر الشراء {reference} هو نفس الأمر المسجل "
                    f"{row[0]}؛ نفس المرجع مرتين مرفوض ومفيش حاجة اتحفظت. "
                    f"purchase order {reference} is the same order as recorded "
                    f"{row[0]} — same reference twice refused, nothing stored"
                )
        cur = self.conn.execute(
            "INSERT INTO purchase_orders (contract_id, reference, supplier, "
            "ordered_on, payment_terms_days, history) VALUES (?, ?, ?, ?, ?, ?)",
            (contract_id, reference, supplier, ordered_on.isoformat(), terms, "standing"),
        )
        self.conn.commit()
        return cur.lastrowid


def _add_purchase_line(self: Store, po_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        _standing_po(self, po_id)
        description = _required(fields, "description")
        unit = _required(fields, "unit")
        qty = _positive(fields, "qty_ordered")
        price = _positive(fields, "unit_price", allow_zero=True)
        for row in self.conn.execute("SELECT description, unit FROM purchase_order_lines WHERE po_id=?", (po_id,)):
            if (identity_key(row[0]), identity_key(row[1])) == (identity_key(description), identity_key(unit)):
                raise ValueError(
                    f"رفض — سطر الشراء {description} ({unit}) هو نفس السطر المسجل "
                    f"{row[0]} في أمر الشراء ده؛ نفس السطر مرتين مرفوض ومفيش حاجة اتحفظت. "
                    f"purchase line {description} ({unit}) is the same line as "
                    f"recorded {row[0]} on this order — same line twice "
                    "refused, nothing stored"
                )
        cur = self.conn.execute(
            "INSERT INTO purchase_order_lines (po_id, description, unit, "
            "qty_ordered, unit_price) VALUES (?, ?, ?, ?, ?)",
            (po_id, description, unit, str(qty), str(price)),
        )
        self.conn.commit()
        return cur.lastrowid


def _import_purchase_lines(self: Store, po_id: int, rows: list[dict[str, Any]]) -> int:
    """All rows or none; the page collects every line error first."""
    with self.immediate():
        _standing_po(self, po_id)
        cleaned = []
        for row in rows:
            cleaned.append(
                (
                    _required(row, "description"),
                    _required(row, "unit"),
                    str(_positive(row, "qty_ordered")),
                    str(_positive(row, "unit_price", allow_zero=True)),
                )
            )
        seen = {
            (identity_key(row[0]), identity_key(row[1])): row[0]
            for row in self.conn.execute("SELECT description, unit FROM purchase_order_lines WHERE po_id=?", (po_id,))
        }
        for description, unit, _qty, _price in cleaned:
            key = (identity_key(description), identity_key(unit))
            if key in seen:
                raise ValueError(
                    f"رفض — سطر الشراء {description} ({unit}) هو نفس السطر المسجل "
                    f"{seen[key]} في أمر الشراء ده؛ نفس السطر مرتين مرفوض و0 اتستورد ومفيش حاجة اتحفظت. "
                    f"purchase line {description} ({unit}) is the same line as "
                    f"recorded {seen[key]} on this order — same line twice "
                    "refused, 0 imported, nothing stored"
                )
            seen[key] = description
        self.conn.executemany(
            "INSERT INTO purchase_order_lines (po_id, description, unit, "
            "qty_ordered, unit_price) VALUES (?, ?, ?, ?, ?)",
            [(po_id, *row) for row in cleaned],
        )
        self.conn.commit()
        return len(cleaned)


def _quantities(fields: dict[str, Any], lines: list[dict[str, Any]], prefix: str) -> dict[int, Decimal]:
    out: dict[int, Decimal] = {}
    for line in lines:
        raw = str(fields.get(f"{prefix}_{line['id']}") or "").strip()
        if not raw:
            continue
        qty = parse_decimal(raw, f"{prefix} for {line['description']}")
        if qty <= ZERO:
            raise ValueError(
                f"رفض — كمية {line['description']} لازم تكون أكتر من صفر ومفيش حاجة اتحفظت. "
                f"quantity for {line['description']} must be more than zero — refused, nothing stored"
            )
        out[int(line["id"])] = qty
    if not out:
        raise ValueError(
            "رفض — مفيش كمية متدخلة في أي سطر؛ دخّل كمية التوريد/التسليم في سطر على الأقل ومفيش حاجة اتحفظت. "
            "no quantity entered on any line — refused, nothing stored"
        )
    return out


def _check_reference(self: Store, table: str, po_id: int, reference: str, label: str) -> None:
    for row in self.conn.execute(f"SELECT reference FROM {table} WHERE po_id=?", (po_id,)):
        if identity_key(row[0]) == identity_key(reference):
            label_ar = _LABEL_AR.get(label, label)
            raise ValueError(
                f"رفض — {label_ar} {reference} هو نفس المستند المسجل {row[0]}؛ "
                "نفس المرجع مرتين مرفوض ومفيش حاجة اتحفظت. "
                f"{label} {reference} is the same document as recorded {row[0]} "
                "— same reference twice refused, nothing stored"
            )


def _record_delivery(self: Store, po_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        _standing_po(self, po_id)
        reference = _required(fields, "reference")
        delivered_on = field_date(fields, "delivered_on", required=True)
        assert delivered_on is not None
        quantities = _quantities(fields, _lines(self, po_id), "qty")
        _check_reference(self, "delivery_notes", po_id, reference, "delivery note")
        cur = self.conn.execute(
            "INSERT INTO delivery_notes (po_id, reference, delivered_on, history) VALUES (?, ?, ?, 'standing')",
            (po_id, reference, delivered_on.isoformat()),
        )
        delivery_id = cur.lastrowid
        self.conn.executemany(
            "INSERT INTO delivery_lines (delivery_id, po_line_id, qty_received) VALUES (?, ?, ?)",
            [(delivery_id, line_id, str(qty)) for line_id, qty in quantities.items()],
        )
        self.conn.commit()
        return delivery_id


def _record_supplier_invoice(self: Store, po_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        _standing_po(self, po_id)
        reference = _required(fields, "reference")
        invoiced_on = field_date(fields, "invoiced_on", required=True)
        assert invoiced_on is not None
        lines = _lines(self, po_id)
        quantities = _quantities(fields, lines, "qty")
        prices: dict[int, Decimal] = {}
        for line in lines:
            if int(line["id"]) not in quantities:
                continue
            prices[int(line["id"])] = _positive({"price": fields.get(f"price_{line['id']}")}, "price", allow_zero=True)
        _check_reference(self, "supplier_invoices", po_id, reference, "supplier invoice")
        cur = self.conn.execute(
            "INSERT INTO supplier_invoices (po_id, reference, invoiced_on, history) VALUES (?, ?, ?, 'standing')",
            (po_id, reference, invoiced_on.isoformat()),
        )
        invoice_id = cur.lastrowid
        self.conn.executemany(
            "INSERT INTO invoice_lines (invoice_id, po_line_id, qty_invoiced, unit_price) VALUES (?, ?, ?, ?)",
            [(invoice_id, line_id, str(qty), str(prices[line_id])) for line_id, qty in quantities.items()],
        )
        self.conn.commit()
        return invoice_id


def _set_status(self: Store, table: str, entry_id: int, status: str, reason: str, label: str) -> None:
    with self.immediate():
        row = self.conn.execute(f"SELECT * FROM {table} WHERE id=?", (entry_id,)).fetchone()
        if not row:
            label_ar = _LABEL_AR.get(label, label)
            raise ValueError(f"رفض — {label_ar} مش موجود ومفيش حاجة اتغيرت. {label} not found — nothing changed")
        row = dict(row)
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            label_ar = _LABEL_AR.get(label, label)
            raise ValueError(
                f"رفض — {label_ar} {row['reference']} حالته {row['status']}؛ ما ينفعش يتنقل "
                f"لـ{status} من الحالة دي ومفيش حاجة اتغيرت. "
                f"{label} {row['reference']} is {row['status']}; it cannot move "
                f"to {status} from there — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        self.conn.execute(f"UPDATE {table} SET status=?, history=? WHERE id=?", (status, history, entry_id))
        self.conn.commit()


def _set_purchase_order_status(self: Store, po_id: int, status: str, reason: str) -> None:
    _set_status(self, "purchase_orders", po_id, status, reason, "purchase order")


def _set_delivery_status(self: Store, delivery_id: int, status: str, reason: str) -> None:
    _set_status(self, "delivery_notes", delivery_id, status, reason, "delivery note")


def _set_supplier_invoice_status(self: Store, invoice_id: int, status: str, reason: str) -> None:
    _set_status(self, "supplier_invoices", invoice_id, status, reason, "supplier invoice")


def _correct_purchase_terms(self: Store, po_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_po(self, po_id)
        terms = _terms(fields)
        if terms == int(row["payment_terms_days"]):
            raise ValueError(
                f"رفض — أمر الشراء {row['reference']} شروط دفعه {terms} يوم أصلًا؛ "
                "نفس التصحيح مرتين مرفوض ومفيش حاجة اتغيرت. "
                f"purchase order {row['reference']} already stands at {terms} days "
                "payment terms — same correction twice refused, nothing changed"
            )
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\nterms corrected {row['payment_terms_days']} -> {terms} days: {reason}").strip()
        update_entry(self.conn, "purchase_orders", ("payment_terms_days", "history"), (terms, history), po_id)


def _list_purchase_orders(self: Store, contract_id: int) -> list[dict[str, Any]]:
    orders = [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM purchase_orders WHERE contract_id=? ORDER BY reference, id",
            (contract_id,),
        )
    ]
    for order in orders:
        order["lines"] = _lines(self, int(order["id"]))
    return orders


def _purchase_match(self: Store, po_id: int) -> dict[str, Any]:
    po = _po_row(self, po_id)
    contract = self.get_contract(int(po["contract_id"]))
    rounding = Rounding(contract["rounding_rule"]) if contract else None

    def money(amount: Decimal) -> Decimal:
        return rounding.money(amount) if rounding is not None else amount

    lines = _lines(self, po_id)
    deliveries = [
        dict(r)
        for r in self.conn.execute("SELECT * FROM delivery_notes WHERE po_id=? ORDER BY delivered_on, id", (po_id,))
    ]
    received: dict[int, Decimal] = {int(line["id"]): ZERO for line in lines}
    for delivery in deliveries:
        delivery["lines"] = [
            dict(r) for r in self.conn.execute("SELECT * FROM delivery_lines WHERE delivery_id=?", (delivery["id"],))
        ]
        if delivery["status"] == "standing":
            for entry in delivery["lines"]:
                received[int(entry["po_line_id"])] += Decimal(entry["qty_received"])
    invoices = [
        dict(r)
        for r in self.conn.execute("SELECT * FROM supplier_invoices WHERE po_id=? ORDER BY invoiced_on, id", (po_id,))
    ]
    # Capacity each line can still pay for: ordered and received.
    capacity = {int(line["id"]): min(Decimal(line["qty_ordered"]), received[int(line["id"])]) for line in lines}
    invoiced_qty: dict[int, Decimal] = {int(line["id"]): ZERO for line in lines}
    payable_total = ZERO
    invoiced_total = ZERO
    for invoice in invoices:
        entries = [
            dict(r)
            for r in self.conn.execute("SELECT * FROM invoice_lines WHERE invoice_id=? ORDER BY id", (invoice["id"],))
        ]
        invoice["lines"] = entries
        total = money(sum((Decimal(e["qty_invoiced"]) * Decimal(e["unit_price"]) for e in entries), ZERO))
        # A cancelled invoice (or order) reads zero invoiced and
        # not-payable on screen and in the export, so summing those
        # columns never counts it against the standing totals.
        standing = invoice["status"] == "standing" and po["status"] == "standing"
        invoice["invoiced_total"] = total if standing else ZERO
        due = date.fromisoformat(invoice["invoiced_on"]) + timedelta(days=int(po["payment_terms_days"]))
        invoice["due_on"] = due.isoformat()
        payable = ZERO
        if invoice["status"] == "standing" and po["status"] == "standing":
            invoiced_total += total
            for entry in entries:
                line_id = int(entry["po_line_id"])
                qty = Decimal(entry["qty_invoiced"])
                invoiced_qty[line_id] += qty
                line = next(item for item in lines if int(item["id"]) == line_id)
                matched = min(qty, capacity[line_id])
                capacity[line_id] -= matched
                payable += matched * Decimal(line["unit_price"])
            payable = money(payable)
            payable_total += payable
        invoice["payable"] = payable
        invoice["not_payable"] = total - payable if standing else ZERO
    match_lines = []
    for line in lines:
        line_id = int(line["id"])
        ordered = Decimal(line["qty_ordered"])
        match_lines.append(
            {
                **line,
                "qty_ordered_dec": ordered,
                "unit_price_dec": Decimal(line["unit_price"]),
                "ordered_amount": rounding.line_amount(ordered, line["unit_price"])
                if rounding
                else ordered * Decimal(line["unit_price"]),
                "received": received[line_id],
                "invoiced": invoiced_qty[line_id],
                "over_delivered": max(ZERO, received[line_id] - ordered),
                "received_not_invoiced": received[line_id] - invoiced_qty[line_id],
                "still_to_deliver": max(ZERO, ordered - received[line_id]),
            }
        )
    return {
        "po": po,
        "lines": match_lines,
        "deliveries": deliveries,
        "invoices": invoices,
        "po_total": money(sum((row["ordered_amount"] for row in match_lines), ZERO)),
        "invoiced_total": invoiced_total,
        "payable_total": payable_total,
        "not_payable_total": invoiced_total - payable_total,
    }

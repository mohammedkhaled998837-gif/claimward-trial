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
            return f"اتسلّم متأخر {late} يوم — delivered {late} days late"
        if late < 0:
            return f"اتسلّم بدري {-late} يوم — delivered {-late} days early"
        return "اتسلّم في ميعاده — delivered on time"
    if row["float_days"] is None:
        return "لسه ما اتطلبش — not ordered yet"
    if row["float_days"] < 0:
        return f"وصول متأخر {-row['float_days']} يوم — late arrival, float {row['float_days']} days"
    return f"هامش {row['float_days']} يوم — float {row['float_days']} days"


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
 placeholder='تاريخ الطلب YYYY-MM-DD'>
<input name='delivered_on' value='{esc(r["delivered_on"] or "")}'
 placeholder='تاريخ التسليم YYYY-MM-DD'>
<input name='reason' placeholder='سبب التصحيح' required>
<button class='secondary'>صحّح بسبب — Correct</button></form>
<form method='post' action='/procurement/{r["id"]}/cancel'>
<input name='reason' placeholder='سبب الإلغاء' required>
<button class='secondary'>الغي بسبب — Cancel</button></form>"""
            else:
                forms = f"""
<form method='post' action='/procurement/{r["id"]}/restore'>
<input name='reason' placeholder='سبب الاسترجاع' required>
<button class='secondary'>استرجع بسبب — Restore</button></form>"""
            blocks.append(f"""
<div class='card'><h2>{esc(r["reference"])} — {esc(r["item"])}</h2>
<p>{f"(ملغي — {esc(r['status'])})<br>" if r["status"] != "standing" else ""}
المورد Supplier: {esc(r["supplier"])} |
مطلوب في الموقع Required on site: {esc(r["required_on_site"])} |
مدة التوريد Lead: {r["lead_weeks"]} أسبوع weeks<br>
آخر ميعاد للطلب Latest order: {esc(r["latest_order_date"])} |
تاريخ الطلب Ordered: {esc(r["order_date"] or "—")} |
الوصول المتوقع Expected arrival: {esc(r["expected_arrival"] or "—")} |
التسليم Delivered: {esc(r["delivered_on"] or "—")}<br>
{_float_text(r)}</p>
{forms}
<p><small>{esc(r["history"])}</small></p></div>""")
        if as_of:
            overdue = (
                "، ".join(f"{esc(ref)} متأخر طلبها {d} يوم" for ref, d in totals["overdue_to_order"])
                or "مفيش بند متأخر طلبه — none overdue to order"
            )
            overdue_line = f"المتأخر طلبه حتى {esc(as_of)} Overdue to order: {overdue}"
        else:
            overdue_line = "اكتب تاريخ as-of عشان تأخير الطلب يتحكم — enter an as-of date to judge overdue orders"
        late = "، ".join(esc(ref) for ref in totals["late_arrival"]) or "—"
        next_latest = totals["next_latest_order"]
        next_line = f"{esc(next_latest[0])} آخر طلب {esc(next_latest[1])}" if next_latest else "—"
        body = f"""
<h1>المشتريات طويلة الأجل — Long-lead procurement</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a> |
<a href='/contracts/{contract_id}/procurement.csv'>تصدير CSV — Export</a></p>
<p>المعدات والمواد اللي تصنيعها أو شحنها بياخد أسابيع لازم تتطلب
قبل ما تتحتاج في الموقع بمدة التوريد. لكل بند المهندس بيكتب تاريخ
احتياجه في الموقع ومدة التوريد بالأسابيع من عرض المورد بنفسه:
البرنامج ما بيخترعش مدة والخانة الفاضية بتترفض باسمها. آخر ميعاد
للطلب هو تاريخ الاحتياج ناقص مدة التوريد، وبعد تسجيل تاريخ الطلب
الوصول المتوقع هو تاريخ الطلب زائد مدة التوريد، والهامش هو تاريخ
الاحتياج ناقص الوصول المتوقع فالهامش السالب وصول متأخر مسمّى.
البند اللي لسه ما اتطلبش بيتحكم على تأخير طلبه بس عند تاريخ
as-of يكتبه المستخدم، والتسليم الفاضي معناه لسه ما اتسلّمش.
تصحيح وإلغاء واسترجاع بسبب والتاريخ محفوظ.
(The engineer writes the required-on-site date and the lead time in
weeks from the supplier's quotation for every item; latest order is
required minus lead, expected arrival is order plus lead, float is
required minus arrival, and overdue-to-order is judged only at a
user-entered as-of date.)</p>
<form method='get' action='/contracts/{contract_id}/procurement'>
<label>حتى تاريخ As of <input name='as_of' placeholder='YYYY-MM-DD'
value='{esc(as_of)}' required></label>
<button class='secondary'>احكم على تأخير الطلب — Judge overdue orders</button></form>
<p>بنود واقفة Standing items: {totals["standing"]} |
اتطلبت Ordered: {totals["ordered"]} |
لسه ما اتطلبتش Not ordered: {totals["not_ordered"]} |
اتسلّمت Delivered: {totals["delivered"]} |
ملغية Cancelled: {totals["cancelled"]}<br>
وصول متأخر Late arrival: {late} |
أقرب آخر ميعاد طلب Next latest order: {next_line}<br>{overdue_line}</p>
{"".join(blocks) or "<p>لسه مفيش بنود مشتريات طويلة الأجل مسجلة.</p>"}
<div class='card'><h2>بند جديد — New item</h2>
<form method='post' action='/contracts/{contract_id}/procurement'>
<div class='grid'>
<div><label>المرجع Reference *</label>
<input name='reference' required></div>
<div><label>البند Item *</label>
<input name='item' required></div>
<div><label>المورد Supplier *</label>
<input name='supplier' required></div>
<div><label>مطلوب في الموقع Required on site *</label>
<input name='required_on_site' placeholder='YYYY-MM-DD' required></div>
<div><label>مدة التوريد بالأسابيع Lead weeks *</label>
<input name='lead_weeks' required></div>
<div><label>تاريخ الطلب Order date</label>
<input name='order_date' placeholder='YYYY-MM-DD'></div>
<div><label>تاريخ التسليم Delivered on</label>
<input name='delivered_on' placeholder='YYYY-MM-DD'></div>
</div><button>سجل البند — Record</button></form></div>"""
        return page("المشتريات طويلة الأجل", body)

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

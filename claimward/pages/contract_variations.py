"""Variation-order blocks for the contract detail page."""

from __future__ import annotations

from typing import Any

from ..money import fmt, fmt_qty
from .common import esc


def variation_blocks(variations: list[dict[str, Any]], contract: dict[str, Any]) -> list[str]:
    vo_blocks = []
    for vo in variations:
        lines = "".join(
            f"<tr><td class='code'>{esc(line['code'])}</td><td>{esc(line['description'])}</td>"
            f"<td>{esc(line['unit'])}</td>"
            f"<td class='num'>{fmt_qty(line['qty_delta'])}</td>"
            f"<td class='num'>{fmt(line['rate']) if line['rate'] else '—'}</td></tr>"
            for line in vo["lines"]
        )
        withdrawn = bool(vo.get("withdrawn"))
        if withdrawn:
            status_label = (
                "مسحوب ومستبدَل — withdrawn / superseded: kept visible with its lines and value, out of the money"
            )
        elif vo["approved"]:
            status_label = "معتمد approved"
        else:
            status_label = "غير معتمد بعد — برّه الفلوس لحد ما يتسجل اعتماده / not approved: kept out of the money"
        approve_form = ""
        if not vo["approved"] and not withdrawn:
            approve_form = f"""
<form method='post' action='/variations/{vo["id"]}/approve'>
<label>تاريخ الاعتماد Approval date</label>
<input name='approval_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY'>
<label>مرجع الاعتماد Approval reference</label>
<input name='approval_ref'>
<label>لو أمر التغيير استخدم كود بند موجود بفئة مختلفة — VO reused code at a different rate</label>
<select name='vo_resolution'>
<option value=''>— اسألني / ask me (قرار مطلوب) —</option>
<option value='additional_qty_boq_rate'>كمية إضافية من البند الحالي بفئة المقايسة</option>
<option value='rate_change'>تغيير فئة معتمد من دلوقتي — الكميات المعتمدة قبل كده بفئتها القديمة</option>
<option value='rate_change_includes_certified'>تغيير فئة معتمد يشمل الكميات المعتمدة قبل كده — الفرق سطر مسمّى في المستخلص الجاي</option>
</select>
<label><input type='checkbox' name='confirm_sanity' value='1'> أؤكد قيمة أمر التغيير حتى لو أكبر من 10 أضعاف قيمة العقد الأصلية — confirm VO value over 10x contract amount</label>
<button class='secondary' type='submit'>تسجيل الاعتماد — Record approval</button>
</form>"""
        amend_form = ""
        withdraw_form = ""
        if not withdrawn:
            line_inputs = "".join(
                f"<div><label>{esc(line['code'])} — تغيّر الكمية qty_delta (0 = تغيير فئة بس) *</label>"
                f"<input name='line_qty_{line['id']}' "
                f"value='{esc(line['qty_delta'])}' required>"
                f"<label>{esc(line['code'])} — الفئة rate</label>"
                f"<input name='line_rate_{line['id']}' "
                f"value='{esc(line['rate'] or '')}'></div>"
                for line in vo["lines"]
            )
            amend_form = f"""
<form method='post' action='/variations/{vo["id"]}/amend' class='noprint'>
<label>العنوان Title</label><input name='title' value='{esc(vo["title"])}'>
<label>تاريخ الاعتماد</label>
<input name='approval_date' value='{esc(vo["approval_date"])}'>
<label>مرجع الاعتماد</label>
<input name='approval_ref' value='{esc(vo["approval_ref"])}'>
<p><small>صحّح كمية وفئة كل سطر؛ القيمة والقيمة المعدّلة للعقد بيتحسبوا
من جديد، والقديم والجديد بيتسجلوا في سجل التعديلات. سيب الفئة فاضية بس لو
كانت فاضية أصلًا (الفئة ما تتغيرش)؛ خانة كمية فاضية غلطة ومش هتتخمّن.
Correct each line's quantity and rate; the VO value and revised contract
sum are recomputed and old -> new is audited. A blank quantity is an
error, never filled in.</small></p>
{line_inputs}
<label><input type='checkbox' name='confirm_sanity' value='1'> أؤكد قيمة أمر التغيير حتى لو أكبر من 10 أضعاف قيمة العقد الأصلية — confirm VO value over 10x contract amount</label>
<button class='secondary' type='submit'>تعديل أمر التغيير — Amend</button>
</form>"""
            withdraw_form = f"""
<form method='post' action='/variations/{vo["id"]}/withdraw' class='noprint'>
<label>سبب السحب — Withdrawal reason *</label>
<input name='withdraw_reason' required>
<button class='secondary' type='submit'>سحب أمر التغيير وعكس أثره —
Withdraw variation and reverse its effect</button>
<small>الأمر المسحوب بيبقى باين بسطوره وقيمته وسبب سحبه، برّه الفلوس —
a withdrawn VO stays visible as superseded, out of the money.</small>
</form>"""
        reason_line = (
            f"<p>سبب السحب — withdrawal reason: {esc(vo.get('withdrawn_reason') or '')}</p>" if withdrawn else ""
        )
        vo_blocks.append(f"""
<div class='card'><strong>أمر تغيير {esc(vo["number"])}</strong>
{esc(vo["title"])} —
{status_label}
{f"— القيمة {fmt(vo['value'])} {esc(contract['currency'])}" if vo["approved"] or withdrawn else ""}
<table><tr><th>البند</th><th>البيان</th><th>الوحدة</th><th>تغيّر الكمية</th>
<th>الفئة</th></tr>{lines}</table>{reason_line}{approve_form}
{amend_form}{withdraw_form}</div>""")
    return vo_blocks

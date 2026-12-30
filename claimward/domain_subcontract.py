"""Subcontractor claim arithmetic.

Certified gross is measured gross minus certification deductions;
net then takes retention, advance recovery, back-charges, tax and
delay damages, and the subcontract's named negative-net rule.
"""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal
from typing import Any

from .money import ZERO, Rounding, pct_of


def compute_sub_claim(
    sub: dict[str, Any],
    lines: Sequence[dict[str, Any]],
    deductions: Sequence[dict[str, Any]],
    back_charges: Sequence[dict[str, Any]],
    previous: dict[str, Any],
    delay_damages_amount: Decimal = ZERO,
) -> dict[str, Any]:
    """One subcontractor claim. Lines: measured qty + rate per item.

    Certified gross = measured gross - certification deductions.
    Net = certified - retention - advance recovery - back-charges,
    then the subcontract's named negative-net rule applies.
    previous: retention_held_cum, advance_recovered_cum,
    carried_forward_cum, certified_gross_cum.
    """
    rnd = Rounding(sub["rounding_rule"])
    out = []
    for line in lines:
        measured_qty = Decimal(line["measured_qty"])
        ded_qty = sum((Decimal(d["qty"]) for d in deductions if d.get("item_code") == line["code"]), ZERO)
        if ded_qty > measured_qty:
            raise ValueError(
                f"رفض — كمية الخصم {ded_qty} بتعدّي الكمية المقاسة {measured_qty} على البند {line['code']} "
                "ومفيش حاجة اتحفظت. "
                f"deduction quantity {ded_qty} exceeds measured quantity {measured_qty} on item {line['code']}; "
                "nothing was saved"
            )
        out.append(
            {
                **line,
                "measured_qty": measured_qty,
                "certified_qty": measured_qty - ded_qty,
                "measured_amount": rnd.line_amount(measured_qty, line["rate"]),
            }
        )
    measured_gross = rnd.total([line["measured_amount"] for line in out])
    deduction_total = rnd.total([Decimal(d["amount"]) for d in deductions])
    certified_gross = measured_gross - deduction_total
    retention = rnd.money(pct_of(sub["retention_pct"], certified_gross))
    advance_total_sub = Decimal(sub["advance_amount"])
    recovered_prev = Decimal(previous["advance_recovered_cum"])
    recovery = rnd.money(pct_of(sub["advance_recovery_pct"], certified_gross))
    recovery = max(ZERO, min(advance_total_sub - recovered_prev, recovery))
    back_total = rnd.total([Decimal(b["amount"]) for b in back_charges])
    tax = rnd.money(pct_of(sub.get("tax_pct") or ZERO, certified_gross))
    # Penalty belongs to the claim month it is written on, never to
    # the subcontract: a fixed subcontract amount would deduct again
    # every month. New claims start at zero.
    delay_damages = Decimal(delay_damages_amount or ZERO)
    computed_net = certified_gross - retention - recovery - back_total - tax - delay_damages
    carried_prev = Decimal(previous["carried_forward_cum"])
    rule = sub["negative_net_rule"]
    if rule not in ("negative_payable", "refuse_certification", "carry_forward_excess"):
        raise ValueError(
            "رفض — قاعدة الصافي السالب negative-net rule لازم صاحب الشغل يختارها ومفيش حاجة اتحفظت. "
            "negative-net rule must be chosen by the owner; nothing was saved"
        )
    if computed_net < 0 and rule == "refuse_certification":
        raise ValueError(
            f"رفض — الصافي المستحق هيبقى {computed_net}؛ قاعدة تعاقد الباطن ده بترفض اعتماد صافي سالب "
            "ومفيش حاجة اتحفظت. "
            f"net payable would be {computed_net}; this subcontract's rule refuses certification of a negative net; "
            "nothing was saved"
        )
    if rule == "carry_forward_excess":
        payable = max(ZERO, computed_net - carried_prev)
        carried = carried_prev + max(ZERO, -computed_net) - min(carried_prev, max(ZERO, computed_net))
    else:
        payable = computed_net - carried_prev
        carried = ZERO
    overpaid_cum = Decimal(previous.get("overpaid_cum") or ZERO)
    offset = ZERO
    if sub.get("overpayment_rule") == "offset_next_claim" and payable > 0:
        offset = min(overpaid_cum, payable)
    summary = {
        "measured_gross": measured_gross,
        "certification_deductions": deduction_total,
        "certified_gross": certified_gross,
        "retention_withheld": retention,
        "retention_held_cum": Decimal(previous["retention_held_cum"]) + retention,
        "advance_recovery": recovery,
        "advance_recovered_cum": recovered_prev + recovery,
        "advance_balance": advance_total_sub - recovered_prev - recovery,
        "back_charges": back_total,
        "tax_withholding": tax,
        "delay_damages": delay_damages,
        "computed_net": computed_net,
        "carried_forward_prev": carried_prev,
        "carried_forward_cum": carried,
        "payable_before_offset": payable,
        "overpayment_offset": offset,
        "overpaid_carried_cum": overpaid_cum - offset,
        "net_payable": payable - offset,
        "certified_gross_cum": Decimal(previous["certified_gross_cum"]) + certified_gross,
    }
    return {"lines": out, "summary": summary}

"""Contract-page blocks (split page module for the contract screen)."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from ..money import fmt
from .common import Row, esc


def boq_reconciliation_block(contract: Row, boq_total: Decimal, boq_item_count: int) -> str:
    """Name BOQ total vs original contract amount; change neither figure.

    The engineer imports the BOQ after recording the signed contract
    amount; a short or over BOQ (missing section, wrong file, amount
    typed from another contract) must be named before the first claim,
    with the percentage denominator printed.  Correction stays on
    screen: reverse/delete BOQ items or correct contract settings.
    Before any BOQ import there is no difference to compute -- never
    a guessed -100%.
    """
    amount = Decimal(str(contract["contract_amount"]))
    currency = esc(contract["currency"])
    head = "مطابقة المقايسة مع قيمة العقد — BOQ vs contract amount: "
    if not boq_item_count:
        return f"<br>{head}لسه مفيش مقايسة مستوردة — no BOQ imported yet; difference not computed."
    difference = Decimal(str(boq_total)) - amount
    pct = (difference * Decimal("100") / amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    if difference == 0:
        verdict = (
            "إجمالي المقايسة يطابق قيمة العقد الأصلية بالضبط — BOQ total matches the original contract amount exactly"
        )
    else:
        verdict = (
            "إجمالي المقايسة لا يطابق قيمة العقد الأصلية — "
            "BOQ total does not match the original contract amount; "
            "check the imported file and the recorded amount. "
            "البرنامج مش بيغيّر أي رقم منهم — the program does "
            "not change either figure; correct it on screen "
            "(reverse/delete BOQ items, or correct contract "
            "settings)"
        )
    return (
        f"<br>{head}{verdict}. "
        f"الفرق Difference (BOQ − contract): "
        f"{fmt(difference)} {currency} "
        f"({pct:.2f}% of the original contract amount)."
    )

"""Claim arithmetic: previous / current / cumulative, retention, advance
recovery, delay damages, consultant deductions and the final claim.

Semantics (printed on every claim, so the consultant checks the same
figures the engineer sees):

* "Previous" is always the last **certified** position, never the last
  claimed one.  A quantity the consultant deducted does not reappear as
  previous; if the work is rectified it is entered again as current work.
* Cumulative amount per line = cumulative quantity × rate, rounded by
  the contract's rule; current amount = cumulative amount − previous
  certified amount.  The previous certified amount is frozen exactly as
  certified and never recomputed, so a piastre left by an older
  per-claim rounding surfaces once, in the next claim's current, and is
  then gone -- it is never lost or duplicated across months.
* If an item's rate changed, each rate has its own part: the cumulative
  amount is the sum of the parts (quantity at each rate × that rate),
  each part rounded by the contract's rule separately.  Quantities
  certified before the change stay at the old rate unless the approved
  amendment decision explicitly includes them; then the difference on
  the previously certified quantity is a named line in the next claim.
  A quantity reduction comes off the most recent rate part first.
* Retention withheld this claim = ``retention % × this claim's
  certified gross`` (World Bank SPD GCC 50.1: the PCC proportion
  retained from each payment), rounded by the rule.  In a final claim
  under the half-at-completion mode no new retention is withheld and
  half the amount held is released (GCC 50.2).
* Advance recovery by percentage = that percentage of this claim's
  certified gross, capped at the balance still outstanding (GCC 53.3
  proportionate deduction, as the contract chose it), never more than
  the advance paid.  In the final claim the recovery is exactly the
  remaining balance.
* Delay damages target ``min(cap, delay days to date × rate per day)``
  cumulatively, so damages are never deducted twice; if an extension of
  time reduces the days, the movement comes back as a credit.
* Early-completion bonus (GCC 52.1) targets
  ``min(cap, (early days - paid acceleration days) x rate per day)``
  cumulatively, separate from gross, so it is never paid twice and a
  corrected intended/certificate date moves only the difference.
* Consultant amount-deductions (with a written reason) reduce the net
  payable of the claim they are recorded against.
* Withholding for an unperformed obligation (GCC 44.7-44.9, or a named
  other obligation) is held from the certificate it is recorded on and
  credited back in the later certificate that releases it, so the held
  balance is carried in the certified position until release -- it is
  never a permanent deduction and never released twice.

All values are Decimal.  Percentages, rates, caps and the currency come
from the contract settings the user entered; nothing here invents them.

The implementation is split by job -- this module keeps the core
claim computation, ``domain_price`` holds price adjustment,
``domain_claim_events`` notices and prolongation,
``domain_subcontract`` subcontractor claims, ``domain_final`` the
final-account checklist, ``domain_terms`` contract-term arithmetic
(advance, delay damages, bonus, interest) and ``domain_snapshot``
snapshot storage -- and every name is re-exported here so existing
callers are unchanged.
"""

from __future__ import annotations

from collections.abc import Sequence
from decimal import Decimal
from typing import Any

from .domain_claim_events import notice_statement, prolongation_totals
from .domain_final import FINAL_CHECKLIST_ITEMS, FINAL_CHECKLIST_KEYS, defects_period_end, defects_period_label
from .domain_price import (
    PRICE_ADJUSTMENT_BASES,
    _price_value,
    far_epa_check,
    index_correction_delta,
    index_month,
    price_adjustment,
    price_factor,
    price_inputs_of,
    stale_price_index_errors,
)
from .domain_rate_parts import adjust_rate_parts, cumulative_line_amount, rate_parts_for
from .domain_snapshot import ZERO_PREVIOUS, from_jsonable, to_jsonable
from .domain_subcontract import compute_sub_claim
from .domain_terms import (
    ADVANCE_RECOVERY_METHODS,
    RETENTION_RELEASE_MODES,
    WITHHOLDING_KINDS,
    _canonical_money,
    _rerate_flag,
    advance_due,
    advance_total,
    bonus_cap,
    bonus_rate_per_day,
    debt_layers,
    delay_damages_cap,
    delay_damages_rate_per_day,
    late_interest,
    payment_interest,
)
from .money import ZERO, Rounding, parse_decimal, pct_of

__all__ = [
    "ADVANCE_RECOVERY_METHODS",
    "FINAL_CHECKLIST_ITEMS",
    "FINAL_CHECKLIST_KEYS",
    "PRICE_ADJUSTMENT_BASES",
    "RETENTION_RELEASE_MODES",
    "WITHHOLDING_KINDS",
    "ZERO",
    "ZERO_PREVIOUS",
    "_price_value",
    "_rerate_flag",
    "adjust_rate_parts",
    "advance_due",
    "advance_total",
    "compute_claim",
    "cumulative_line_amount",
    "rate_parts_for",
    "compute_sub_claim",
    "Decimal",
    "defects_period_end",
    "defects_period_label",
    "bonus_cap",
    "bonus_rate_per_day",
    "debt_layers",
    "delay_damages_cap",
    "delay_damages_rate_per_day",
    "far_epa_check",
    "from_jsonable",
    "index_correction_delta",
    "index_month",
    "late_interest",
    "payment_interest",
    "notice_statement",
    "parse_decimal",
    "pct_of",
    "price_adjustment",
    "price_factor",
    "price_inputs_of",
    "prolongation_totals",
    "Rounding",
    "stale_price_index_errors",
    "to_jsonable",
]


def compute_claim(
    contract: dict[str, Any],
    lines: Sequence[dict[str, Any]],
    previous: dict[str, Any],
    *,
    delay_days_cumulative: Decimal = ZERO,
    early_days_cumulative: Decimal = ZERO,
    acceleration_days_paid: Decimal | None = None,
    is_final: bool | str = False,
    retention_release_manual: Decimal = ZERO,
    advance_recovery_manual: Decimal = ZERO,
    other_deductions: Decimal = ZERO,
    withholding_withheld: Decimal = ZERO,
    withholding_released: Decimal = ZERO,
    price_adjustment_manual: Decimal = ZERO,
    claim_index: int = 1,
    revised_contract_value: Decimal | None = None,
    period_to: str | None = None,
    materials_on_site_cum: Decimal = ZERO,
) -> dict[str, Any]:
    """Compute one claim.

    ``lines``: list of dicts with code, description, unit, rate,
    boq_qty (effective, including approved variations), prev_cum_qty,
    prev_amount (certified), cum_qty (claimed or certified, depending on
    which position is being computed).  Optional: prev_rate_parts
    (certified quantity split by rate), rate_change_includes_certified
    and rate_change_label (the approved amendment decision).
    ``previous``: summary dict of the last certified claim (or zeros):
    gross_cum, retention_held_cum, retention_released_cum,
    advance_recovered_cum, ld_deducted_cum, net_paid_cum.
    """
    rnd = Rounding(contract["rounding_rule"])
    if revised_contract_value is None:
        revised_contract_value = Decimal(contract["contract_amount"])

    out_lines = []
    for line in lines:
        rate = Decimal(line["rate"])
        prev_qty = Decimal(line["prev_cum_qty"])
        cum_qty = Decimal(line["cum_qty"])
        prev_amount = Decimal(line["prev_amount"])
        current_qty = cum_qty - prev_qty
        # Cumulative first, current as the movement from the frozen
        # previously certified amount: rounding never accumulates
        # month to month, and a certified claim is never recomputed.
        parts = rate_parts_for(line, cum_qty)
        cum_amount = sum((rnd.line_amount(part["qty"], part["rate"]) for part in parts), ZERO)
        current_amount = cum_amount - prev_amount
        # An amendment that explicitly includes the certified
        # quantities reprices them at the new rate; that difference is
        # a named line inside this claim's current, never a silent
        # rewrite of the certified claim.  It is stated once: a line
        # already carrying frozen parts (certifying the claimed
        # snapshot) keeps the difference it was submitted with.
        if line.get("rate_parts"):
            rate_change_difference = Decimal(line.get("rate_change_difference") or ZERO)
            rate_change_label = str(line.get("rate_change_label") or "")
        elif line.get("rate_change_includes_certified") and prev_qty != 0:
            rate_change_difference = rnd.line_amount(prev_qty, rate) - prev_amount
            rate_change_label = str(line.get("rate_change_label") or "")
        else:
            rate_change_difference = ZERO
            rate_change_label = ""
        boq_qty = Decimal(line["boq_qty"])
        over_qty = cum_qty - boq_qty if cum_qty > boq_qty else ZERO
        over_pct = (over_qty / boq_qty * 100) if boq_qty > 0 and over_qty > 0 else ZERO
        out_lines.append(
            {
                **line,
                "rate": rate,
                "boq_qty": boq_qty,
                "prev_cum_qty": prev_qty,
                "cum_qty": cum_qty,
                "current_qty": current_qty,
                "prev_amount": prev_amount,
                "cum_amount": cum_amount,
                "current_amount": current_amount,
                "rate_parts": [{**part, "amount": rnd.line_amount(part["qty"], part["rate"])} for part in parts],
                "rate_change_difference": rate_change_difference,
                "rate_change_label": rate_change_label,
                "over_boq_qty": over_qty,
                "over_boq_pct": over_pct,
                # Re-rating rule from the user's contract (GCC 41.1 in the
                # World Bank rule set): the rate is adjusted only if the
                # final quantity differs from the BOQ by more than the
                # contract's quantity threshold AND the change exceeds the
                # contract's value threshold of the initial contract price.
                # Mid-project only an overrun past the threshold is flagged
                # (as a projection); an item simply not started yet is not
                # a "final quantity" difference.  In the final claim the
                # quantity is final, so under-runs flag too.  Flagged for
                # the user's adjusted-rate decision, never repriced.
                "gcc41_flag": _rerate_flag(contract, boq_qty, cum_qty, rate, bool(is_final)),
                "gcc41_final": bool(is_final),
            }
        )

    gross_prev = Decimal(previous["gross_cum"])
    gross_before_adjustment = rnd.total([line["current_amount"] for line in out_lines])
    _inputs = price_inputs_of(contract)
    _price = price_adjustment(contract, gross_before_adjustment, contract.get("price_fixed_a"), _inputs)
    price_manual = rnd.money(Decimal(price_adjustment_manual or ZERO))
    price_adj_total = _price["adjustment"] + price_manual
    price_prev = Decimal(previous.get("price_adjustment_cum") or ZERO)
    materials_prev = Decimal(previous.get("materials_on_site_cum") or ZERO)
    materials_cum = rnd.money(Decimal(materials_on_site_cum or ZERO))
    materials_current = materials_cum - materials_prev
    gross_current = gross_before_adjustment + price_adj_total + materials_current
    gross_cum = gross_prev + gross_current

    # --- retention -------------------------------------------------------
    retention_pct = Decimal(contract["retention_pct"])
    released_prev = Decimal(previous["retention_released_cum"])
    held_prev = Decimal(previous["retention_held_cum"])
    release_mode = contract["retention_release_mode"]
    manual_release_requested = Decimal(retention_release_manual or ZERO)
    if is_final == "retention_release":
        # Second half after the defects liability period (GCC 50.2):
        # release everything still held, withhold nothing new.
        retention_withheld = ZERO
        retention_released = held_prev
    elif is_final and release_mode == "half_at_completion":
        # GCC 50.2: half the total retained is repaid on the completion
        # certificate; no new retention is withheld from the final claim.
        retention_withheld = ZERO
        retention_released = rnd.money(held_prev / 2)
    elif is_final and release_mode == "full_at_final":
        retention_withheld = rnd.money(
            pct_of(
                retention_pct,
                gross_before_adjustment if contract.get("price_retention_base") == "unadjusted" else gross_current,
            )
        )
        retention_released = held_prev + retention_withheld
    else:
        retention_withheld = rnd.money(
            pct_of(
                retention_pct,
                gross_before_adjustment if contract.get("price_retention_base") == "unadjusted" else gross_current,
            )
        )
        # A manual release exists only in manual mode and can never
        # exceed what is actually held (opening held + withheld now):
        # releasing more would create money from nothing.  The screen
        # refuses an over-release naming the held amount; this cap is
        # the last defence if settings changed under a draft, and the
        # requested/capped amounts stay in the summary so the pack
        # states it instead of silently changing the figure.
        if release_mode == "manual":
            retention_released = min(manual_release_requested, held_prev + retention_withheld)
            retention_released = max(ZERO, retention_released)
        else:
            retention_released = ZERO
    # Canonical money scale for every retention figure frozen into the
    # summary: a release of a bare opening balance, a zero release and
    # the cumulative totals print like the withheld figure (7500.00 /
    # 0.00 under a 2-decimal rule), never as bare integers.
    retention_withheld = _canonical_money(rnd, retention_withheld)
    retention_released = _canonical_money(rnd, retention_released)
    released_cum = _canonical_money(rnd, released_prev + retention_released)
    retention_held_cum = _canonical_money(rnd, held_prev + retention_withheld - retention_released)

    # --- advance recovery --------------------------------------------------
    adv_due, adv_later = advance_due(contract, period_to)
    adv_total = rnd.money(adv_due)
    adv_scheduled_later = rnd.money(adv_later)
    adv_scheduled_total = adv_total + adv_scheduled_later
    recovered_prev = Decimal(previous["advance_recovered_cum"])
    method = contract["advance_recovery_method"]
    if adv_total == 0:
        recovered_target = ZERO
    elif is_final:
        recovered_target = adv_total if is_final is True else recovered_prev
    elif method == "percent_of_gross":
        # Percentage of *this claim's* certified gross, capped at the
        # balance outstanding (hand-calculation claim 2/3 semantics).
        recovered_target = recovered_prev + rnd.money(pct_of(contract["advance_recovery_value"], gross_current))
        recovered_target = max(ZERO, min(adv_total, recovered_target))
    elif method == "proportional":
        if contract.get("advance_instalments"):
            pct = (
                adv_scheduled_total / Decimal(contract["contract_amount"]) * 100
                if Decimal(contract["contract_amount"])
                else ZERO
            )
        elif contract["advance_kind"] == "percent":
            pct = Decimal(contract["advance_value"])
        else:
            pct = (
                adv_total / Decimal(contract["contract_amount"]) * 100 if Decimal(contract["contract_amount"]) else ZERO
            )
        recovered_target = recovered_prev + rnd.money(pct_of(pct, gross_current))
        recovered_target = max(ZERO, min(adv_total, recovered_target))
    elif method == "equal_installments":
        count = Decimal(contract["advance_recovery_value"])
        per_claim = adv_scheduled_total / count if count else ZERO
        recovered_target = min(adv_total, rnd.money(per_claim * claim_index))
    elif method == "manual":
        recovered_target = min(
            adv_total,
            recovered_prev + Decimal(advance_recovery_manual or ZERO),
        )
    else:
        raise ValueError(f"unknown advance recovery method: {method!r}")
    advance_recovery = recovered_target - recovered_prev
    advance_balance = adv_total - recovered_target

    # --- delay damages -----------------------------------------------------
    rate_per_day = delay_damages_rate_per_day(contract, revised_contract_value)
    cap = delay_damages_cap(contract, revised_contract_value)
    ld_raw = rnd.money(Decimal(delay_days_cumulative or ZERO) * rate_per_day)
    ld_target = min(ld_raw, rnd.money(cap)) if cap is not None else ld_raw
    ld_prev = Decimal(previous["ld_deducted_cum"])
    ld_this = ld_target - ld_prev

    # --- early-completion bonus (GCC 52.1) -------------------------------
    early_days = Decimal(early_days_cumulative or ZERO)
    acceleration_days = Decimal(acceleration_days_paid or ZERO)
    if early_days < 0 or early_days != early_days.to_integral_value():
        raise ValueError("early completion days must be a whole number of calendar days")
    if acceleration_days < 0 or acceleration_days != acceleration_days.to_integral_value():
        raise ValueError("acceleration days paid must be a whole number; write 0 if none")
    if acceleration_days > early_days:
        raise ValueError(
            f"acceleration days paid {acceleration_days} exceed early completion days {early_days}; "
            "correct acceleration_days_paid, nothing was saved"
        )
    bonus_eligible_days = early_days - acceleration_days
    bonus_rate = bonus_rate_per_day(contract, revised_contract_value)
    bonus_cap_value = bonus_cap(contract, revised_contract_value)
    bonus_raw = rnd.money(bonus_eligible_days * bonus_rate)
    bonus_target = min(bonus_raw, rnd.money(bonus_cap_value)) if bonus_cap_value is not None else bonus_raw
    bonus_prev = Decimal(previous.get("bonus_paid_cum") or ZERO)
    bonus_this = bonus_target - bonus_prev

    other = Decimal(other_deductions or ZERO)
    # Withholding (GCC 44.7-44.9): held from this certificate, credited
    # back in the certificate that releases it.  The held balance is
    # part of the certified position, so a release can never exceed
    # what was held and the money is tracked until it comes back.
    withheld_now = _canonical_money(rnd, Decimal(withholding_withheld or ZERO))
    released_now = _canonical_money(rnd, Decimal(withholding_released or ZERO))
    withholding_held_prev = Decimal(previous.get("withholding_held_cum") or ZERO)
    withholding_held_cum = _canonical_money(rnd, withholding_held_prev + withheld_now - released_now)
    net_current = (
        gross_current
        - retention_withheld
        + retention_released
        - advance_recovery
        - ld_this
        + bonus_this
        - other
        - withheld_now
        + released_now
    )
    net_paid_cum = Decimal(previous["net_paid_cum"]) + net_current

    summary = {
        "gross_prev": gross_prev,
        "gross_before_adjustment": gross_before_adjustment,
        "price_pc": _price["pc"],
        "price_adjustment": price_adj_total,
        "price_adjustment_prev": price_prev,
        "price_adjustment_cum": price_prev + price_adj_total,
        "price_adjustment_formula": _price["adjustment"],
        "price_adjustment_manual": price_manual,
        "price_adjustment_label": _price["label"],
        # Audit trail frozen with the claim: the exact index inputs
        # behind Pc, so the pack/export can be checked without
        # trusting today's contract settings.
        "price_adjustment_basis": contract.get("price_adjustment_basis") or "",
        "price_fixed_a": (str(contract["price_fixed_a"]) if contract.get("price_fixed_a") not in (None, "") else ""),
        "price_inputs": _inputs,
        "materials_prev": materials_prev,
        "materials_current": materials_current,
        "materials_on_site_cum": materials_cum,
        "gross_current": gross_current,
        "gross_cum": gross_cum,
        "retention_pct": retention_pct,
        "retention_withheld": retention_withheld,
        "retention_released": retention_released,
        "retention_release_manual_requested": _canonical_money(rnd, manual_release_requested),
        "retention_held_cum": retention_held_cum,
        "retention_released_cum": released_cum,
        "advance_total": adv_total,
        "advance_scheduled_later": adv_scheduled_later,
        "advance_recovery": advance_recovery,
        "advance_recovered_cum": recovered_target,
        "advance_balance": advance_balance,
        "delay_days_cumulative": Decimal(delay_days_cumulative or ZERO),
        "ld_rate_per_day": rate_per_day,
        "ld_cap": rnd.money(cap) if cap is not None else None,
        "ld_this": ld_this,
        "ld_deducted_cum": ld_target,
        "early_days_cumulative": early_days,
        "acceleration_days_paid": acceleration_days,
        "bonus_eligible_days": bonus_eligible_days,
        "bonus_rate_per_day": rnd.money(bonus_rate),
        "bonus_cap": rnd.money(bonus_cap_value) if bonus_cap_value is not None else None,
        "bonus_this": bonus_this,
        "bonus_paid_cum": bonus_target,
        "other_deductions": other,
        "withholding_withheld": withheld_now,
        "withholding_released": released_now,
        "withholding_held_cum": withholding_held_cum,
        "net_current": net_current,
        "net_paid_cum": net_paid_cum,
        "is_final": bool(is_final),
        "revised_contract_value": Decimal(revised_contract_value),
    }
    return {"lines": out_lines, "summary": summary}

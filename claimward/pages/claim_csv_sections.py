"""Claim CSV export sections: identity, settings, price audit trail.

Split out of :mod:`claimward.pages.claim_actions` by job; the rows
written and their order are unchanged.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from decimal import Decimal
from typing import Protocol

from ..domain import price_inputs_of, stale_price_index_errors
from ..money import ROUNDING_RULES
from .common import Row, _rerate_rule_text


class ClaimCsvWriter(Protocol):
    """The safe CSV writer the claim export writes rows through."""

    def writerow(self, row: Iterable[object]) -> None: ...


def claim_csv_write_head(
    writer: ClaimCsvWriter,
    claim: Row,
    position: str,
    contract: Row,
    meta: Row,
    summary: Row,
    revised: Decimal,
    previous_delay: Callable[..., tuple[Decimal, Decimal]],
) -> None:
    """Write the head sections of the claim CSV, in print order."""
    writer.writerow(["Claimward payment claim", claim["number"], position, contract["name"], contract["currency"]])
    writer.writerow(["position", position])
    writer.writerow(["claim_number", claim["number"]])
    writer.writerow(
        [
            "claim_kind",
            "retention_release صرف باقي المحتجز"
            if claim["is_final"] == 2
            else "final ختامي"
            if claim["is_final"] == 1
            else "interim شهري",
        ]
    )
    writer.writerow(["document_version", claim.get("version", 1)])
    writer.writerow(["period", claim["period_from"], claim["period_to"]])
    writer.writerow(["contract", contract["name"]])
    writer.writerow(["project", contract["project"]])
    writer.writerow(["owner", contract["owner"]])
    writer.writerow(
        ["consultant", meta.get("consultant_name") or claim.get("consultant_name") or contract["consultant"]]
    )
    writer.writerow(["prepared_by", meta.get("prepared_by") or claim.get("prepared_by") or ""])
    writer.writerow(["correction_reason", meta.get("correction_reason") or claim.get("correction_reason") or ""])
    writer.writerow(["submitted_date", meta.get("submitted_date") or claim.get("submitted_date") or ""])
    writer.writerow(["certificate_date", claim.get("certificate_date") or ""])
    writer.writerow(["returned_date", claim.get("returned_date") or ""])
    writer.writerow(["return_reason", claim.get("return_reason") or ""])
    writer.writerow(["fiscal_year_start_month", contract.get("fiscal_year_start_month") or ""])
    writer.writerow(["contractor", contract.get("contractor", "")])
    writer.writerow(["country", contract.get("country", "")])
    writer.writerow(["currency", contract["currency"]])
    writer.writerow(["rule_set", contract["rule_set"]])
    writer.writerow(["submitted_at", claim.get("submitted_at") or ""])
    writer.writerow(["certified_at", claim.get("certified_at") or ""])
    writer.writerow([])
    writer.writerow(["settings"])
    writer.writerow(["original_contract_amount", contract["contract_amount"]])
    writer.writerow(["approved_variations_total", revised - Decimal(contract["contract_amount"])])
    writer.writerow(["revised_contract_value", revised])
    writer.writerow(["retention_pct", contract["retention_pct"]])
    writer.writerow(["retention_release_mode", contract["retention_release_mode"]])
    writer.writerow(["defects_liability_months", contract.get("defects_liability_months") or ""])
    writer.writerow(["defects_liability_days", contract.get("defects_liability_days") or ""])
    writer.writerow(["payment_due_days", contract.get("payment_due_days") or ""])
    writer.writerow(["advance_kind", contract["advance_kind"]])
    writer.writerow(["advance_value", contract.get("advance_value") or ""])
    writer.writerow(["advance_total", summary["advance_total"]])
    writer.writerow(["advance_recovery_method", contract["advance_recovery_method"]])
    writer.writerow(["advance_recovery_value", contract.get("advance_recovery_value") or ""])
    writer.writerow(["ld_rate_per_day", summary["ld_rate_per_day"]])
    writer.writerow(["ld_cap", summary["ld_cap"]])
    writer.writerow(["bonus_rate_kind", contract.get("bonus_rate_kind") or "not_recorded"])
    writer.writerow(["bonus_rate_value", contract.get("bonus_rate_value") or ""])
    writer.writerow(["bonus_cap_kind", contract.get("bonus_cap_kind") or "not_recorded"])
    writer.writerow(["bonus_cap_value", contract.get("bonus_cap_value") or ""])
    writer.writerow(["bonus_cap_basis", contract.get("bonus_cap_basis") or ""])
    writer.writerow(["acceleration_days_paid", claim.get("acceleration_days_paid") or ""])
    writer.writerow(["completion_date", contract["completion_date"]])
    writer.writerow(["completion_certificate_date", claim.get("completion_certificate_date") or ""])
    writer.writerow(
        [
            "delay_days_previous_cumulative",
            meta.get("delay_days_previous_cumulative")
            or previous_delay(
                claim["contract_id"], before_number=claim["number"], supersedes_id=claim.get("supersedes_id")
            )[0],
        ]
    )
    writer.writerow(["delay_days_cumulative", summary["delay_days_cumulative"]])
    writer.writerow(["delay_days_reason", claim.get("delay_days_reason") or ""])
    writer.writerow(["rerate_rule", meta.get("rerate_rule") or _rerate_rule_text(contract)])
    writer.writerow(["rounding rule", meta.get("rounding_label") or ROUNDING_RULES[contract["rounding_rule"]]])
    writer.writerow([])
    # Price-adjustment audit trail: index inputs
    # behind Pc, frozen in the summary when present.
    writer.writerow(["price_adjustment_audit"])
    writer.writerow(
        [
            "price_adjustment_basis",
            summary.get("price_adjustment_basis") or contract.get("price_adjustment_basis") or "",
        ]
    )
    writer.writerow(["price_fixed_a", summary.get("price_fixed_a") or contract.get("price_fixed_a") or ""])
    writer.writerow(["gross_before", summary.get("gross_before_adjustment", summary.get("gross_current", ""))])
    writer.writerow(["price_adjustment", summary.get("price_adjustment", "")])
    writer.writerow(["Pc", summary.get("price_pc") if summary.get("price_pc") is not None else ""])
    writer.writerow(
        [
            "index_name_ar",
            "index_name",
            "coefficient_b",
            "base_index_io",
            "current_index_im",
            "index_source",
            "index_reference",
            "index_period",
        ]
    )
    for row in summary.get("price_inputs") or price_inputs_of(contract):
        writer.writerow(
            [
                row.get("name_ar", ""),
                row.get("name", ""),
                row.get("coefficient_b", ""),
                row.get("base_index_io", ""),
                row.get("current_index_im", ""),
                row.get("index_source", ""),
                row.get("index_reference", ""),
                row.get("period", ""),
            ]
        )
    if claim["status"] == "draft":
        for stale_error in stale_price_index_errors(contract, claim["period_from"], claim["period_to"]):
            writer.writerow(["price_index_period_warning", stale_error])

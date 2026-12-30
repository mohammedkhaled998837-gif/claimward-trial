"""Value engineering proposals register (SPD GCC 42.7).

The Contractor may prepare, at its own cost, a value
engineering proposal at any time during the performance of
the contract.  It shall at a minimum include (a) the
proposed change(s) and a description of the difference to
the existing contract requirements, (b) a full cost/benefit
analysis including a description and estimate of costs
(including life cycle cost) the Employer may incur, (c) a
description of any effect on performance or functionality,
and (d) a description of the proposed work, a program for
its execution and sufficient ES information to enable an
evaluation of ES risks and impacts (GCC 42.7).

The Employer may accept a proposal that accelerates the
contract completion period, reduces the Contract Price or
the life cycle costs, improves quality, efficiency, safety
or sustainability, or demonstrates other benefits without
compromising functionality.  If approved and it results in
a reduction of the Contract Price, the amount to be paid to
the Contractor is the percentage specified in the PCC of
the reduction; if it results in an increase in the Contract
Price but a reduction in life cycle costs, the amount to be
paid is the full increase (GCC 42.7).

Benefit, decision and price outcome are chosen explicitly,
never defaulted.  The PCC percentage is typed from the PCC;
no percentage is invented.  Money is Decimal in a named
currency; currencies are never mixed in totals.
"""

from __future__ import annotations

from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .money import parse_decimal
from .store_fields import date_field, optional_date_field, reason_text, required_field, text_field
from .store_identity import identity_key
from .store_register import insert_entry, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

BENEFITS: dict[str, str] = {
    "accelerates_completion": "accelerates the contract completion period — يسرّع مدة الإتمام (GCC 42.7)",
    "reduces_price_or_lifecycle": (
        "reduces the Contract Price or the life cycle costs — يقلل سعر العقد أو تكاليف دورة الحياة (GCC 42.7)"
    ),
    "improves_quality_safety": (
        "improves quality, efficiency, safety or sustainability — "
        "يحسّن الجودة أو الكفاءة أو السلامة أو الاستدامة (GCC 42.7)"
    ),
    "other": "other benefit without compromising functionality — منفعة أخرى من غير مساس بالوظيفة (GCC 42.7)",
}

DECISIONS: dict[str, str] = {
    "pending": "awaiting the Employer's decision — مستني قرار صاحب العمل",
    "accepted": "accepted by the Employer — قبله صاحب العمل",
    "rejected": "rejected by the Employer — رفضه صاحب العمل",
}

PRICE_OUTCOMES: dict[str, str] = {
    "reduction": "reduction of the Contract Price — تخفيض سعر العقد (GCC 42.7)",
    "increase": "increase in the Contract Price with reduced life cycle costs — زيادة سعر العقد مع تخفيض دورة الحياة (GCC 42.7)",
    "no_change": "no change to the Contract Price — مفيش تغيير في سعر العقد",
}

_CONTENT_FIELDS = (
    "proposed_change",
    "difference",
    "cost_benefit",
    "lifecycle_estimate",
    "performance_effect",
    "proposed_work",
    "execution_program",
    "es_information",
)


_required = required_field


_optional = partial(text_field, required=False, length="name")


_reason = reason_text


_date = date_field


_optional_date = optional_date_field


ENTRY_FIELDS = (
    "reference",
    "proposal_date",
    "proposed_change",
    "difference",
    "cost_benefit",
    "lifecycle_estimate",
    "performance_effect",
    "proposed_work",
    "execution_program",
    "es_information",
    "benefit",
    "benefit_other_name",
    "decision",
    "decision_reference",
    "decision_date",
    "price_outcome",
    "currency",
    "price_amount",
    "pcc_percentage",
    "lifecycle_reduction",
)


def _optional_money(fields: dict[str, Any], name: str) -> Decimal | None:
    raw = str(fields.get(name) or "").strip()
    if not raw:
        return None
    amount = parse_decimal(raw, name)
    if amount < 0:
        raise ValueError(f"{name} is negative; an amount cannot be below zero — refused, nothing stored")
    return amount


def _percentage(fields: dict[str, Any], name: str) -> Decimal | None:
    value = _optional_money(fields, name)
    if value is not None and value > 100:
        raise ValueError(
            f"{name} {value} is above 100; the PCC percentage of the reduction "
            "cannot exceed the whole reduction (GCC 42.7) — refused, nothing stored"
        )
    return value


def payable_amount(row: dict[str, Any]) -> Decimal:
    """Amount paid to the Contractor under GCC 42.7, else zero."""
    if row["decision"] != "accepted" or not row["price_amount"]:
        return Decimal("0")
    amount = Decimal(row["price_amount"])
    if row["price_outcome"] == "reduction":
        return amount * Decimal(row["pcc_percentage"]) / Decimal("100")
    if row["price_outcome"] == "increase":
        return amount
    return Decimal("0")


def proposal_standing(row: dict[str, Any]) -> str:
    """Named standing of one proposal."""
    benefit = BENEFITS[row["benefit"]]
    if row["benefit"] == "other":
        benefit = f"{benefit}: {row['benefit_other_name']}"
    if row["decision"] == "pending":
        return f"proposal of {row['proposal_date']} ({benefit}) awaiting the Employer's decision (GCC 42.7)"
    if row["decision"] == "rejected":
        return (
            f"rejected by the Employer {row['decision_reference']} on "
            f"{row['decision_date']} ({benefit}); nothing is paid (GCC 42.7)"
        )
    if row["price_outcome"] == "reduction":
        return (
            f"accepted {row['decision_reference']} on {row['decision_date']} ({benefit}); "
            f"Contract Price reduction {row['price_amount']} {row['currency']}, "
            f"PCC percentage {row['pcc_percentage']}%, amount paid to the "
            f"Contractor {payable_amount(row)} {row['currency']} (GCC 42.7)"
        )
    if row["price_outcome"] == "increase":
        return (
            f"accepted {row['decision_reference']} on {row['decision_date']} ({benefit}); "
            f"Contract Price increase {row['price_amount']} {row['currency']} with "
            f"life cycle cost reduction {row['lifecycle_reduction']} {row['currency']}, "
            f"amount paid to the Contractor is the full increase "
            f"{payable_amount(row)} {row['currency']} (GCC 42.7)"
        )
    return (
        f"accepted {row['decision_reference']} on {row['decision_date']} ({benefit}); "
        "no change to the Contract Price, so neither GCC 42.7 payment case applies"
    )


def _list_value_engineering(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM value_engineering WHERE contract_id=? ORDER BY id",
            (contract_id,),
        )
    ]


def _get_value_engineering(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM value_engineering WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_value_engineering(self, entry_id), "value engineering")


def _create_value_engineering(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        proposal_date = _date(fields, "proposal_date")
        content = {name: _required(fields, name) for name in _CONTENT_FIELDS}
        benefit = str(fields.get("benefit") or "").strip()
        if benefit not in BENEFITS:
            raise ValueError(
                f"benefit must be chosen explicitly as one of {sorted(BENEFITS)} "
                f"(got {benefit!r}) — refused, nothing stored"
            )
        benefit_other_name = _optional(fields, "benefit_other_name")
        if benefit == "other" and not benefit_other_name:
            raise ValueError(
                "benefit_other_name is required for an other benefit; the benefit "
                "must be named (GCC 42.7) — refused, nothing stored"
            )
        if benefit != "other" and benefit_other_name:
            raise ValueError(
                "benefit_other_name names a benefit but a listed GCC 42.7 benefit was chosen — refused, nothing stored"
            )
        decision = str(fields.get("decision") or "").strip()
        if decision not in DECISIONS:
            raise ValueError(
                f"decision must be chosen explicitly as one of {sorted(DECISIONS)} "
                f"(got {decision!r}) — refused, nothing stored"
            )
        decision_reference = _optional(fields, "decision_reference")
        decision_date = _optional_date(fields, "decision_date")
        if decision == "pending" and (decision_reference or decision_date):
            raise ValueError(
                "a pending proposal carries no Employer decision reference or date (GCC 42.7) — refused, nothing stored"
            )
        if decision != "pending" and not (decision_reference and decision_date):
            raise ValueError(
                "decision_reference and decision_date are required once the "
                "Employer has decided (GCC 42.7) — refused, nothing stored"
            )
        if decision_date and decision_date < proposal_date:
            raise ValueError(
                f"decision_date {decision_date} is before proposal_date {proposal_date}; "
                "the Employer decides on a proposal that exists (GCC 42.7) "
                "— refused, nothing stored"
            )
        price_outcome = str(fields.get("price_outcome") or "").strip()
        currency = _optional(fields, "currency")
        price_amount = _optional_money(fields, "price_amount")
        pcc_percentage = _percentage(fields, "pcc_percentage")
        lifecycle_reduction = _optional_money(fields, "lifecycle_reduction")
        if decision != "accepted":
            if price_outcome or currency or price_amount is not None or pcc_percentage is not None:
                raise ValueError(
                    "a price outcome is recorded only for an accepted proposal; "
                    "GCC 42.7 pays only if the proposal is approved "
                    "— refused, nothing stored"
                )
            if lifecycle_reduction is not None:
                raise ValueError(
                    "lifecycle_reduction is recorded only for an accepted proposal (GCC 42.7) — refused, nothing stored"
                )
        else:
            if price_outcome not in PRICE_OUTCOMES:
                raise ValueError(
                    f"price_outcome must be chosen explicitly as one of "
                    f"{sorted(PRICE_OUTCOMES)} (got {price_outcome!r}) "
                    "— refused, nothing stored"
                )
            if price_outcome == "no_change":
                if price_amount not in (None, Decimal("0")) or pcc_percentage is not None:
                    raise ValueError(
                        "no_change carries no amount and no PCC percentage; neither "
                        "GCC 42.7 payment case applies — refused, nothing stored"
                    )
                if lifecycle_reduction is not None:
                    raise ValueError(
                        "lifecycle_reduction belongs to the increase case of GCC 42.7 — refused, nothing stored"
                    )
                price_amount = Decimal("0")
                currency = currency or ""
            else:
                if not currency:
                    raise ValueError("currency is required — refused, nothing stored")
                if price_amount is None or price_amount == 0:
                    raise ValueError(
                        f"price_amount must be above zero for a {price_outcome} (GCC 42.7) — refused, nothing stored"
                    )
                if price_outcome == "reduction":
                    if pcc_percentage is None:
                        raise ValueError(
                            "pcc_percentage is required, typed from the PCC; the "
                            "amount paid is that percentage of the reduction "
                            "(GCC 42.7) — refused, nothing stored"
                        )
                    if lifecycle_reduction is not None:
                        raise ValueError(
                            "lifecycle_reduction belongs to the increase case of GCC 42.7 — refused, nothing stored"
                        )
                else:
                    if pcc_percentage is not None:
                        raise ValueError(
                            "pcc_percentage belongs to the reduction case; an "
                            "increase is paid in full (GCC 42.7) "
                            "— refused, nothing stored"
                        )
                    if lifecycle_reduction is None or lifecycle_reduction == 0:
                        raise ValueError(
                            "lifecycle_reduction above zero is required; GCC 42.7 "
                            "pays the full increase only where life cycle costs "
                            "are reduced — refused, nothing stored"
                        )
        for row in _list_value_engineering(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "value_engineering",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                proposal_date,
                content["proposed_change"],
                content["difference"],
                content["cost_benefit"],
                content["lifecycle_estimate"],
                content["performance_effect"],
                content["proposed_work"],
                content["execution_program"],
                content["es_information"],
                benefit,
                benefit_other_name,
                decision,
                decision_reference,
                decision_date,
                price_outcome,
                currency,
                str(price_amount) if price_amount is not None else None,
                str(pcc_percentage) if pcc_percentage is not None else None,
                str(lifecycle_reduction) if lifecycle_reduction is not None else None,
                f"{benefit} proposal {proposal_date}, {decision}: {content['proposed_change']}",
            ),
        )


def _correct_value_engineering(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        if row["price_outcome"] != "reduction":
            raise ValueError(
                f"entry {row['reference']} is not a Contract Price reduction; "
                "only its PCC percentage can be corrected here (GCC 42.7) "
                "— nothing changed"
            )
        pcc_percentage = _percentage(fields, "pcc_percentage")
        if pcc_percentage is None:
            raise ValueError("pcc_percentage is required — nothing changed")
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected PCC percentage (was {row['pcc_percentage']}): {reason}").strip()
        update_entry(
            self.conn, "value_engineering", ("pcc_percentage", "history"), (str(pcc_percentage), history), entry_id
        )


def _set_value_engineering_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn, "value_engineering", _get_value_engineering(self, entry_id), status, reason, "value engineering"
        )


def _value_engineering_totals(self: Store, contract_id: int) -> dict[str, Any]:
    per_decision = {decision: 0 for decision in DECISIONS}
    by_currency: dict[str, dict[str, Decimal]] = {}
    standing = 0
    for row in _list_value_engineering(self, contract_id):
        if row["status"] != "standing":
            continue
        standing += 1
        per_decision[row["decision"]] += 1
        if row["decision"] != "accepted" or not row["currency"]:
            continue
        bucket = by_currency.setdefault(
            row["currency"],
            {
                "reduction": Decimal("0"),
                "increase": Decimal("0"),
                "lifecycle_reduction": Decimal("0"),
                "payable": Decimal("0"),
            },
        )
        if row["price_outcome"] in ("reduction", "increase"):
            bucket[row["price_outcome"]] += Decimal(row["price_amount"])
        if row["lifecycle_reduction"]:
            bucket["lifecycle_reduction"] += Decimal(row["lifecycle_reduction"])
        bucket["payable"] += payable_amount(row)
    return {"standing": standing, "per_decision": per_decision, "by_currency": by_currency}

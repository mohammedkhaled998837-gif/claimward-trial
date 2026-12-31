"""Termination payment certificates (SPD GCC 62.1-62.2).

If the Contract is terminated because of a fundamental
breach by the Contractor, the Project Manager issues a
certificate for the value of the work done and Materials
ordered less advance payments received up to the date of
the certificate and less the percentage specified in the
PCC applied to the value of the work not completed;
additional Liquidated Damages do not apply, and if the
total due to the Employer exceeds any payment due to the
Contractor the difference is a debt payable to the
Employer (GCC 62.1).  If terminated for the Employer's
convenience or because of a fundamental breach by the
Employer, the certificate covers work done, Materials
ordered, the reasonable cost of removal of Equipment,
repatriation of personnel employed solely on the Works,
and protecting and securing the Works, less advance
payments received (GCC 62.2).  GCC 62.2 does not name a
negative result a debt, so none is invented here.

Basis is chosen explicitly; the PCC percentage is typed
from the PCC, never defaulted.  Money is Decimal in a
named currency; currencies are never mixed in totals.
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .money import parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import date_field, reason_text, required_field
from .store_identity import identity_key
from .store_register import insert_entry, set_entry_status, standing_entry, update_entry

if TYPE_CHECKING:
    from .store import Store

BASES: dict[str, str] = {
    "contractor_fundamental_breach": "fundamental breach by the Contractor (GCC 62.1)",
    "employer_convenience": "Employer's convenience (GCC 62.2)",
    "employer_fundamental_breach": "fundamental breach by the Employer (GCC 62.2)",
}


_required = required_field


_reason = reason_text


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "basis",
    "termination_date",
    "certificate_date",
    "currency",
    "work_done",
    "materials_ordered",
    "advance_received",
    "work_not_completed",
    "pcc_percent",
    "removal_cost",
    "repatriation_cost",
    "protection_cost",
    "description",
)


def _money(fields: dict[str, Any], name: str) -> Decimal:
    raw = str(fields.get(name) or "").strip()
    if not raw:
        raise ValueError(f"{name} is required — refused, nothing stored")
    amount = parse_decimal(raw, name)
    if amount < 0:
        raise ValueError(f"{name} is negative; a certificate value cannot be below zero — refused, nothing stored")
    return amount


def _blank(fields: dict[str, Any], name: str) -> bool:
    return not str(fields.get(name) or "").strip()


def certificate_result(row: dict[str, Any]) -> tuple[Decimal, str]:
    """(net, named clause meaning) for one certificate."""
    net = Decimal(row["work_done"]) + Decimal(row["materials_ordered"]) - Decimal(row["advance_received"])
    if row["basis"] == "contractor_fundamental_breach":
        deduction = Decimal(row["work_not_completed"]) * Decimal(row["pcc_percent"]) / Decimal("100")
        net -= deduction
        if net < 0:
            return net, (
                f"total due to the Employer exceeds payment due to the Contractor by {-net} "
                f"{row['currency']} — a debt payable to the Employer (GCC 62.1); "
                "additional Liquidated Damages do not apply"
            )
        return net, (
            f"due to the Contractor (GCC 62.1, PCC percentage deduction {deduction} "
            f"{row['currency']}); additional Liquidated Damages do not apply"
        )
    net += Decimal(row["removal_cost"]) + Decimal(row["repatriation_cost"]) + Decimal(row["protection_cost"])
    if net < 0:
        return net, (
            f"advance payments exceed the certified value by {-net} {row['currency']}; "
            "GCC 62.2 does not name this difference a debt — recorded as excess advance only"
        )
    return net, "due to the Contractor (GCC 62.2)"


def _list_termination_payments(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM termination_payments WHERE contract_id=? ORDER BY id",
            (contract_id,),
        )
    ]


def _get_termination_payment(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM termination_payments WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_termination_payment(self, entry_id), "termination payment")


@archived_guard("contract", "create_termination_payment")
def _create_termination_payment(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        basis = str(fields.get("basis") or "").strip()
        if basis not in BASES:
            raise ValueError(
                f"basis must be chosen explicitly as one of {sorted(BASES)} (got {basis!r}) — refused, nothing stored"
            )
        termination_date = _date(fields, "termination_date")
        certificate_date = _date(fields, "certificate_date")
        if certificate_date < termination_date:
            raise ValueError(
                f"certificate_date {certificate_date} is before termination_date "
                f"{termination_date}; the GCC 62 certificate follows termination "
                "— refused, nothing stored"
            )
        currency = _required(fields, "currency")
        work_done = _money(fields, "work_done")
        materials = _money(fields, "materials_ordered")
        advance = _money(fields, "advance_received")
        not_completed: Decimal | None = None
        percent: Decimal | None = None
        removal: Decimal | None = None
        repatriation: Decimal | None = None
        protection: Decimal | None = None
        if basis == "contractor_fundamental_breach":
            for name in ("removal_cost", "repatriation_cost", "protection_cost"):
                if not _blank(fields, name):
                    raise ValueError(
                        f"{name} belongs to GCC 62.2, not a contractor-breach "
                        "certificate under GCC 62.1 — refused, nothing stored"
                    )
            not_completed = _money(fields, "work_not_completed")
            percent = _money(fields, "pcc_percent")
            if percent > 100:
                raise ValueError(
                    f"pcc_percent {percent} is over 100; the PCC percentage of work "
                    "not completed cannot exceed the whole — refused, nothing stored"
                )
        else:
            for name in ("work_not_completed", "pcc_percent"):
                if not _blank(fields, name):
                    raise ValueError(
                        f"{name} belongs to GCC 62.1, not a GCC 62.2 certificate — refused, nothing stored"
                    )
            removal = _money(fields, "removal_cost")
            repatriation = _money(fields, "repatriation_cost")
            protection = _money(fields, "protection_cost")
        description = _required(fields, "description")
        for row in _list_termination_payments(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"entry {reference} is the same entry as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one entry) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "termination_payments",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                basis,
                termination_date,
                certificate_date,
                currency,
                str(work_done),
                str(materials),
                str(advance),
                str(not_completed) if not_completed is not None else None,
                str(percent) if percent is not None else None,
                str(removal) if removal is not None else None,
                str(repatriation) if repatriation is not None else None,
                str(protection) if protection is not None else None,
                description,
                f"{basis} certificate {certificate_date} after termination {termination_date}: {description}",
            ),
        )


@archived_guard("termination_payment", "correct_termination_payment")
def _correct_termination_payment(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        description = _required(fields, "description")
        reason = _reason(str(fields.get("reason") or ""))
        history = (row["history"] + f"\ncorrected description (was {row['description']}): {reason}").strip()
        update_entry(self.conn, "termination_payments", ("description", "history"), (description, history), entry_id)


@archived_guard("termination_payment", "set_termination_payment_status")
def _set_termination_payment_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "termination_payments",
            _get_termination_payment(self, entry_id),
            status,
            reason,
            "termination payment",
        )


def _termination_payment_totals(self: Store, contract_id: int) -> dict[str, Any]:
    per_basis = {basis: 0 for basis in BASES}
    by_currency: dict[str, dict[str, Decimal]] = {}
    standing = 0
    for row in _list_termination_payments(self, contract_id):
        if row["status"] != "standing":
            continue
        standing += 1
        per_basis[row["basis"]] += 1
        bucket = by_currency.setdefault(
            row["currency"],
            {"due_contractor": Decimal("0"), "debt_employer": Decimal("0"), "excess_advance": Decimal("0")},
        )
        net, _ = certificate_result(row)
        if net >= 0:
            bucket["due_contractor"] += net
        elif row["basis"] == "contractor_fundamental_breach":
            bucket["debt_employer"] += -net
        else:
            bucket["excess_advance"] += -net
    return {"standing": standing, "per_basis": per_basis, "by_currency": by_currency}

"""Insurance register (SPD GCC 13.1).

Insurance in the joint names of Employer and Contractor, from the
Start Date to the end of the Defects Liability Period, in the PCC
amounts and deductibles, for (a) loss of or damage to the Works,
Plant and Materials, (b) Equipment, (c) other property, and
(d) personal injury or death.  Policies and certificates are
delivered to the Project Manager for approval before the Start
Date.  Each policy is recorded exactly as issued; a delivery or
approval on or after the Start Date is a recorded fact named as
not before the Start Date, never refused or backdated.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from functools import partial
from typing import TYPE_CHECKING, Any

from .domain import defects_period_end
from .importing_table import parse_date
from .money import parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import reason_text, text_field
from .store_identity import identity_key, name_too_long
from .store_register import update_entry

if TYPE_CHECKING:
    from .store import Store

EVENTS = {
    "works": "loss of or damage to the Works, Plant and Materials",
    "equipment": "loss of or damage to Equipment",
    "property": "loss of or damage to other property",
    "injury": "personal injury or death",
    "other": "other named event",
}


_text = partial(text_field, length="name")


def _day(fields: dict[str, Any], name: str) -> str:
    return parse_date(_text(fields, name), name)


def _money(fields: dict[str, Any], name: str, *, positive: bool) -> Decimal:
    raw = str(fields.get(name) or "").strip()
    if not raw:
        raise ValueError(f"{name} is required: write it explicitly (0 if none) — refused, nothing stored")
    value = parse_decimal(raw, name)
    if positive and value <= 0:
        raise ValueError(f"{name} {value} must be above zero — refused, nothing stored")
    if not positive and value < 0:
        raise ValueError(f"{name} {value} is negative — refused, nothing stored")
    return value


def _validated(fields: dict[str, Any]) -> dict[str, Any]:
    reference = _text(fields, "reference")
    event_kind = str(fields.get("event_kind") or "").strip()
    if event_kind not in EVENTS:
        raise ValueError("event_kind is required: choose the insured event explicitly — refused, nothing stored")
    other_event = str(fields.get("other_event") or "").strip()
    if event_kind == "other" and not other_event:
        raise ValueError("other_event is required: name the other insured event — refused, nothing stored")
    if other_event:
        too_long = name_too_long("other_event", other_event)
        if too_long:
            raise ValueError(too_long)
    joint = str(fields.get("joint_names") or "").strip()
    if joint not in ("yes", "no"):
        raise ValueError(
            "joint_names is required: choose explicitly whether the policy is in joint names — refused, nothing stored"
        )
    cover_from = _day(fields, "cover_from")
    cover_to = _day(fields, "cover_to")
    if cover_to < cover_from:
        raise ValueError(f"cover_to {cover_to} is before cover_from {cover_from} — cover refused, nothing stored")
    delivered = _day(fields, "delivered_date")
    approval_raw = str(fields.get("approval_date") or "").strip()
    approval = parse_date(approval_raw, "approval_date") if approval_raw else ""
    if approval and approval < delivered:
        raise ValueError(
            f"approval_date {approval} is before delivered_date {delivered} — approval refused, nothing stored"
        )
    return {
        "reference": reference,
        "event_kind": event_kind,
        "other_event": other_event,
        "insurer": _text(fields, "insurer"),
        "joint_names": joint,
        "amount": str(_money(fields, "amount", positive=True)),
        "deductible": str(_money(fields, "deductible", positive=False)),
        "currency": _text(fields, "currency"),
        "cover_from": cover_from,
        "cover_to": cover_to,
        "delivered_date": delivered,
        "approval_date": approval,
        "start_date": _day(fields, "start_date"),
    }


def _list_insurance_policies(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM insurance_policies WHERE contract_id=? ORDER BY cover_from, id",
            (contract_id,),
        )
    ]


def _get_insurance_policy(self: Store, policy_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM insurance_policies WHERE id=?", (policy_id,)).fetchone()
    return dict(row) if row else None


@archived_guard("contract", "create_insurance_policy")
def _create_insurance_policy(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        values = _validated(fields)
        for row in _list_insurance_policies(self, contract_id):
            if identity_key(row["reference"]) == identity_key(values["reference"]):
                raise ValueError(
                    f"insurance policy {values['reference']} is the same policy "
                    f"as recorded {row['reference']} (case/space/invisible "
                    "variants are one policy) — same reference twice refused, nothing stored"
                )
        columns = ", ".join(values)
        marks = ", ".join("?" for _ in values)
        cur = self.conn.execute(
            f"INSERT INTO insurance_policies (contract_id, {columns}, history) VALUES (?, {marks}, ?)",
            (contract_id, *values.values(), f"recorded {values['reference']} {values['event_kind']}"),
        )
        self.conn.commit()
        return cur.lastrowid


_reason = reason_text


@archived_guard("insurance", "correct_insurance_policy")
def _correct_insurance_policy(self: Store, policy_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_insurance_policy(self, policy_id)
        if not row:
            raise ValueError("insurance policy not found — nothing changed")
        reason = _reason(str(fields.get("reason") or ""))
        amount = _money(fields, "amount", positive=True)
        deductible = _money(fields, "deductible", positive=False)
        cover_to = _day(fields, "cover_to")
        if cover_to < row["cover_from"]:
            raise ValueError(
                f"cover_to {cover_to} is before cover_from {row['cover_from']} — cover refused, nothing changed"
            )
        approval_raw = str(fields.get("approval_date") or "").strip()
        approval = parse_date(approval_raw, "approval_date") if approval_raw else ""
        if approval and approval < row["delivered_date"]:
            raise ValueError(
                f"approval_date {approval} is before delivered_date {row['delivered_date']} "
                "— approval refused, nothing changed"
            )
        history = (
            row["history"]
            + f"\ncorrected amount {row['amount']}->{amount} deductible {row['deductible']}->{deductible} "
            f"cover_to {row['cover_to']}->{cover_to} approval {row['approval_date'] or '-'}->{approval or '-'}: {reason}"
        ).strip()
        update_entry(
            self.conn,
            "insurance_policies",
            ("amount", "deductible", "cover_to", "approval_date", "history"),
            (str(amount), str(deductible), cover_to, approval, history),
            policy_id,
        )


@archived_guard("insurance", "set_insurance_policy_status")
def _set_insurance_policy_status(self: Store, policy_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_insurance_policy(self, policy_id)
        if not row:
            raise ValueError("insurance policy not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"insurance policy {row['reference']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "insurance_policies", ("status", "history"), (status, history), policy_id)


def _insurance_defects_end(self: Store, contract_id: int) -> date | None:
    """Defects period end from the certified final claim, if recorded."""
    contract = self.get_contract(contract_id)
    if not contract:
        return None
    row = self.conn.execute(
        "SELECT completion_certificate_date FROM claims WHERE contract_id=? "
        "AND status='certified' AND is_final=1 AND completion_certificate_date<>'' "
        "ORDER BY id DESC LIMIT 1",
        (contract_id,),
    ).fetchone()
    if not row:
        return None
    return defects_period_end(contract, row["completion_certificate_date"])


# --- Insurance claims notified under a recorded policy ---------------
# A claim is recorded against a standing policy of the same contract;
# its currency is the policy's currency.  Recoveries are recorded in
# parts and outstanding is claimed minus recovered, in Decimal.  No
# notification deadline, deductible application, or settlement rule is
# invented: the deductible and policy amount are shown beside the
# claim, and what the insurer pays is recorded as it arrives.  A
# recovery above the outstanding amount is refused by name so the
# same money is never counted twice.


def _decorate_claim(row: dict[str, Any]) -> dict[str, Any]:
    claimed = Decimal(row["claimed_amount"])
    recovered = Decimal(row["recovered_amount"])
    row["outstanding"] = claimed - recovered
    if row["status"] != "standing":
        row["state"] = "cancelled"
    elif row["outstanding"] == 0:
        row["state"] = "fully recovered"
    else:
        row["state"] = "open"
    return row


def _list_insurance_claims(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        _decorate_claim(dict(r))
        for r in self.conn.execute(
            "SELECT * FROM insurance_claims WHERE contract_id=? ORDER BY incident_date, id",
            (contract_id,),
        )
    ]


def _get_insurance_claim(self: Store, claim_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM insurance_claims WHERE id=?", (claim_id,)).fetchone()
    return _decorate_claim(dict(row)) if row else None


@archived_guard("contract", "create_insurance_claim")
def _create_insurance_claim(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _text(fields, "reference")
        policy_reference = _text(fields, "policy_reference")
        policy = next(
            (
                p
                for p in _list_insurance_policies(self, contract_id)
                if identity_key(p["reference"]) == identity_key(policy_reference)
            ),
            None,
        )
        if policy is None:
            raise ValueError(
                f"policy {policy_reference} is not a recorded policy of this contract — claim refused, nothing stored"
            )
        if policy["status"] != "standing":
            raise ValueError(
                f"policy {policy['reference']} is {policy['status']}; a claim is notified "
                "under a standing policy — claim refused, nothing stored"
            )
        incident = _day(fields, "incident_date")
        notified = _day(fields, "notified_date")
        if notified < incident:
            raise ValueError(
                f"notified_date {notified} is before incident_date {incident} — claim refused, nothing stored"
            )
        description = _text(fields, "description")
        claimed = _money(fields, "claimed_amount", positive=True)
        for row in _list_insurance_claims(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"insurance claim {reference} is the same claim as recorded "
                    f"{row['reference']} (case/space/invisible variants are one "
                    "claim) — same reference twice refused, nothing stored"
                )
        cur = self.conn.execute(
            "INSERT INTO insurance_claims"
            " (contract_id, reference, policy_reference, incident_date,"
            " notified_date, description, claimed_amount, currency, history)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            (
                contract_id,
                reference,
                policy["reference"],
                incident,
                notified,
                description,
                str(claimed),
                policy["currency"],
                f"notified {reference} under {policy['reference']} incident {incident} "
                f"notified {notified} claimed {claimed} {policy['currency']}",
            ),
        )
        self.conn.commit()
        return cur.lastrowid


@archived_guard("insurance_claim", "record_insurance_recovery")
def _record_insurance_recovery(self: Store, claim_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_insurance_claim(self, claim_id)
        if not row:
            raise ValueError("insurance claim not found — nothing changed")
        if row["status"] != "standing":
            raise ValueError(f"insurance claim {row['reference']} is {row['status']}; no recovery recorded")
        amount = _money(fields, "amount", positive=True)
        recovery_date = _day(fields, "recovery_date")
        if amount > row["outstanding"]:
            raise ValueError(
                f"recovery {amount} is above the outstanding {row['outstanding']} "
                f"{row['currency']} on claim {row['reference']} — recovery refused, nothing stored"
            )
        recovered = Decimal(row["recovered_amount"]) + amount
        history = (
            row["history"] + f"\nrecovery {amount} {row['currency']} on {recovery_date}; "
            f"recovered {recovered}, outstanding {Decimal(row['claimed_amount']) - recovered}"
        ).strip()
        update_entry(
            self.conn, "insurance_claims", ("recovered_amount", "history"), (str(recovered), history), claim_id
        )


@archived_guard("insurance_claim", "correct_insurance_claim")
def _correct_insurance_claim(self: Store, claim_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_insurance_claim(self, claim_id)
        if not row:
            raise ValueError("insurance claim not found — nothing changed")
        reason = _reason(str(fields.get("reason") or ""))
        if row["status"] != "standing":
            raise ValueError(f"insurance claim {row['reference']} is {row['status']}; it cannot be corrected")
        claimed = _money(fields, "claimed_amount", positive=True)
        if claimed < Decimal(row["recovered_amount"]):
            raise ValueError(
                f"claimed_amount {claimed} is below the recovered {row['recovered_amount']} "
                f"{row['currency']} already recorded on claim {row['reference']} "
                "— correction refused, nothing changed"
            )
        history = (
            row["history"] + f"\nclaimed corrected {row['claimed_amount']}->{claimed} {row['currency']}: {reason}"
        ).strip()
        update_entry(self.conn, "insurance_claims", ("claimed_amount", "history"), (str(claimed), history), claim_id)


@archived_guard("insurance_claim", "set_insurance_claim_status")
def _set_insurance_claim_status(self: Store, claim_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_insurance_claim(self, claim_id)
        if not row:
            raise ValueError("insurance claim not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"insurance claim {row['reference']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "insurance_claims", ("status", "history"), (status, history), claim_id)


def _insurance_claim_totals(self: Store, contract_id: int) -> dict[str, Any]:
    totals: dict[str, Any] = {}
    for row in _list_insurance_claims(self, contract_id):
        if row["status"] != "standing":
            continue
        bucket = totals.setdefault(
            row["currency"],
            {
                "claimed": Decimal(0),
                "recovered": Decimal(0),
                "outstanding": Decimal(0),
                "open_refs": [],
            },
        )
        bucket["claimed"] += Decimal(row["claimed_amount"])
        bucket["recovered"] += Decimal(row["recovered_amount"])
        bucket["outstanding"] += row["outstanding"]
        if row["state"] == "open":
            bucket["open_refs"].append(row["reference"])
    return totals

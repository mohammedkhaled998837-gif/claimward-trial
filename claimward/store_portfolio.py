"""SQLite storage: portfolio totals, workload, and receivables aging.

Decimals are stored as TEXT so no binary floating point ever touches
money or quantities in the database either.
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .domain import debt_layers, defects_period_end
from .money import ZERO
from .store_contracts import reason_too_long
from .store_payments import _allocated_by_claim, _certified_chain, _claim_summary

if TYPE_CHECKING:
    from .store import Store

# Money columns of one portfolio row, in report order.  The store sums
# them per currency and the CSV page prints them; one list, both readers.
PORTFOLIO_MONEY_KEYS = (
    "original",
    "revised",
    "certified_gross",
    "pct_certified",
    "claimed_uncertified",
    "retention_held",
    "advance_outstanding",
    "damages",
    "bonus",
    "net_payable",
    "paid",
    "outstanding",
    "overdue",
    "not_yet_due",
    "employer_credit",
)


def _set_archived(self: Store, contract_id: int, archived: bool, reason: str) -> None:
    if not (reason or "").strip():
        raise ValueError("archive/unarchive reason is required")
    too_long = reason_too_long("archive reason" if archived else "unarchive reason", reason.strip())
    if too_long:
        raise ValueError(too_long)
    contract = self.get_contract(contract_id)
    if not contract:
        raise ValueError(f"contract {contract_id} not found; nothing was archived")
    if bool(contract.get("archived")) == archived:
        state = "archived" if archived else "not archived"
        raise ValueError(f"contract {contract_id} is already {state}; nothing was changed")
    with self.conn:
        cur = self.conn.execute(
            "UPDATE contracts SET archived=?, archive_reason=? WHERE id=? AND archived!=?",
            (1 if archived else 0, reason.strip(), contract_id, 1 if archived else 0),
        )
        if cur.rowcount != 1:
            raise ValueError(f"contract {contract_id} not found; nothing was archived")
    self.audit(contract_id, "contract archived" if archived else "contract unarchived", reason.strip())


def _portfolio(self: Store, as_of: str, include_archived: bool = False) -> dict[str, Any]:
    as_of_date = date.fromisoformat(as_of)
    contracts_out: list[dict[str, Any]] = []
    for contract in self.list_contracts():
        if contract.get("archived") and not include_archived:
            continue
        cid = contract["id"]
        claims = self.list_claims(cid)
        # As of a past date the claim is the version certified by
        # that date: a correction certified later does not rewrite
        # the closed month, and payments count only when paid by
        # that date and not reversed by that date.
        by_number: dict[int, list[dict[str, Any]]] = {}
        for claim in claims:
            by_number.setdefault(claim["number"], []).append(claim)
        certified = []
        for number in sorted(by_number):
            versions = [
                c
                for c in by_number[number]
                if c["status"] in ("certified", "superseded")
                and (c.get("certificate_date") or "") <= as_of
                and c.get("certificate_date")
            ]
            if versions:
                certified.append(max(versions, key=lambda c: (c["certificate_date"], c.get("version") or 1)))
        latest = certified[-1] if certified else None
        summary = _claim_summary(latest) if latest else {}
        allocated = _allocated_by_claim(self, cid, as_of)
        # Allocations may sit on a newer version of the same claim
        # number; as of a past date they belong to that number.
        number_of = {c["id"]: c["number"] for c in claims}
        allocated_by_number: dict[int, Decimal] = {}
        for claim_id, amount in allocated.items():
            allocated_by_number[number_of.get(claim_id, claim_id)] = (
                allocated_by_number.get(number_of.get(claim_id, claim_id), ZERO) + amount
            )
        tranches: list[dict[str, Any]] = []
        for claim in certified:
            net = Decimal(_claim_summary(claim).get("net_current", ZERO))
            alloc = allocated_by_number.get(claim["number"], ZERO)
            outstanding = net - alloc
            # One layer rule for interest, portfolio and aging:
            # the debt is due from the first certificate in the
            # chain, so a correction never resets its age, and the
            # due days are the ones frozen in the oldest certified
            # version, never today's contract setting.
            due: date | None = None
            due_days = self.frozen_payment_due_days(claim, contract)
            if due_days is not None:
                layers = debt_layers(_certified_chain(self, claim), due_days)
                if layers:
                    due = layers[0][1]
            days_overdue = 0
            if outstanding > 0 and due and due < as_of_date:
                days_overdue = (as_of_date - due).days
            tranches.append(
                {
                    "claim_id": claim["id"],
                    "claim_number": claim["number"],
                    "certificate_date": claim.get("certificate_date", ""),
                    "due_date": due.isoformat() if due else "",
                    "net_payable": net,
                    "allocated": alloc,
                    "outstanding": outstanding,
                    "days_overdue": days_overdue,
                    "status": (
                        "employer_credit"
                        if outstanding < 0
                        else "paid"
                        if outstanding == 0
                        else "overdue"
                        if days_overdue
                        else "not_yet_due"
                    ),
                }
            )
        paid = sum(
            (
                Decimal(p["amount"])
                for p in self.list_payments(cid)
                if p["date_paid"] <= as_of
                and not (p["reversed"] and (not p.get("reversed_on") or p["reversed_on"] <= as_of))
            ),
            ZERO,
        )
        net_cum = Decimal(summary.get("net_paid_cum", ZERO))
        outstanding = net_cum - paid
        overdue = sum((t["outstanding"] for t in tranches if t["days_overdue"]), ZERO)
        not_yet_due = sum((t["outstanding"] for t in tranches if t["outstanding"] > 0 and not t["days_overdue"]), ZERO)
        # Paid more than the corrected net: money owed back to the
        # employer, named as a credit, never not-yet-due negative.
        employer_credit = sum((-t["outstanding"] for t in tranches if t["outstanding"] < 0), ZERO)
        claimed = sum(
            (Decimal(_claim_summary(c).get("gross_current", ZERO)) for c in claims if c["status"] == "submitted"), ZERO
        )
        revised = self.revised_contract_value(contract)
        gross_cum = Decimal(summary.get("gross_cum", ZERO))
        final = any(c["is_final"] == 1 for c in certified)
        held = Decimal(summary.get("retention_held_cum", ZERO))
        stage = "defects" if final and held > 0 else "final" if final else "active"
        submitted = [c for c in claims if c["status"] == "submitted"]
        drafts = [c for c in claims if c["status"] == "draft"]
        # After the final account the engineer's next need is the
        # defects-period end: when the still-held retention can be
        # claimed (GCC 50.2). Derived only from recorded facts —
        # completion certificate date on the certified final claim
        # plus the contract's recorded defects period (exact PCC days,
        # or whole months on legacy contracts); missing either, the
        # date stays empty and is named as not recorded on screen.
        defects_end: date | None = None
        certified_finals = [c for c in certified if c["is_final"] == 1]
        if certified_finals:
            cert_date = certified_finals[-1].get("completion_certificate_date") or ""
            defects_end = defects_period_end(contract, cert_date)
        if submitted:
            next_action, next_date = "certificate_expected", submitted[0].get("period_to", "")
        elif drafts:
            next_action, next_date = "measurement_due", drafts[0].get("period_to", "")
        elif stage == "defects":
            next_action = "retention_release_due"
            next_date = defects_end.isoformat() if defects_end else ""
        else:
            next_action, next_date = "", ""
        contracts_out.append(
            {
                "contract": contract,
                "stage": stage,
                "original": Decimal(contract["contract_amount"]),
                "revised": revised,
                "certified_gross": gross_cum,
                "pct_certified": (gross_cum * 100 / revised).quantize(Decimal("0.01")) if revised else ZERO,
                "claimed_uncertified": claimed,
                "retention_held": held,
                "advance_outstanding": Decimal(summary.get("advance_balance", ZERO)),
                "damages": Decimal(summary.get("ld_deducted_cum", ZERO)),
                "bonus": Decimal(summary.get("bonus_paid_cum", ZERO)),
                "net_payable": net_cum,
                "paid": paid,
                "outstanding": outstanding,
                "overdue": overdue,
                "not_yet_due": not_yet_due,
                "employer_credit": employer_credit,
                "tranches": tranches,
                "next_action": next_action,
                "next_action_date": next_date,
                "defects_end_date": (defects_end.isoformat() if defects_end else ""),
                "defects_days_left": ((defects_end - as_of_date).days if defects_end else None),
            }
        )
    by_currency: dict[Any, Any] = {}
    for row in contracts_out:
        cur = row["contract"]["currency"]
        sub = by_currency.setdefault(
            cur,
            # pct_certified is recomputed from the subtotal below, not summed.
            {k: ZERO for k in PORTFOLIO_MONEY_KEYS if k != "pct_certified"},
        )
        for key in sub:
            sub[key] += row[key]
    for sub in by_currency.values():
        sub["pct_certified"] = (
            (sub["certified_gross"] * 100 / sub["revised"]).quantize(Decimal("0.01")) if sub["revised"] else ZERO
        )
    return {
        "as_of": as_of,
        "contracts": contracts_out,
        "by_currency": by_currency,
        "include_archived": include_archived,
    }


def _workload(self: Store, as_of: str) -> list[dict[str, Any]]:
    as_of_date = date.fromisoformat(as_of)
    portfolio = self.portfolio(as_of, include_archived=True)
    people: dict[Any, Any] = {}
    for row in portfolio["contracts"]:
        contract = row["contract"]
        claims = self.list_claims(contract["id"])
        for role, name in (
            ("engineer", contract.get("engineer") or ""),
            ("consultant", contract.get("consultant") or ""),
        ):
            if not name:
                continue
            person = people.setdefault(
                (role, name),
                {
                    "role": role,
                    "name": name,
                    "contracts_carried": 0,
                    "draft_claims_open": 0,
                    "awaiting_certification": 0,
                    "oldest_waiting_days": 0,
                    "overdue_tranches_owned": 0,
                    "deadlines_next_90_days": 0,
                },
            )
            person["contracts_carried"] += 1
            person["draft_claims_open"] += sum(1 for c in claims if c["status"] == "draft")
            awaiting = [c for c in claims if c["status"] == "submitted"]
            person["awaiting_certification"] += len(awaiting)
            for c in awaiting:
                if c.get("submitted_date"):
                    wait = (as_of_date - date.fromisoformat(c["submitted_date"])).days
                    person["oldest_waiting_days"] = max(person["oldest_waiting_days"], wait)
            person["overdue_tranches_owned"] += sum(1 for t in row["tranches"] if t["days_overdue"])
            for t in row["tranches"]:
                if t["outstanding"] > 0 and t["due_date"]:
                    due = date.fromisoformat(t["due_date"])
                    if as_of_date <= due <= as_of_date + timedelta(days=90):
                        person["deadlines_next_90_days"] += 1
            if row.get("defects_end_date") and row["retention_held"] > 0:
                due = date.fromisoformat(row["defects_end_date"])
                if as_of_date <= due <= as_of_date + timedelta(days=90):
                    person["deadlines_next_90_days"] += 1
    return sorted(people.values(), key=lambda r: (r["role"], r["name"]))


def parse_aging_edges(raw: str) -> list[int]:
    """Bucket edges the user declares, e.g. "30,60,90" days overdue.

    No default edges exist: blank, non-numeric, non-positive or
    non-increasing edges are refused by name, nothing is aged."""
    text = (raw or "").strip()
    if not text:
        raise ValueError(
            "edges is required: declare the aging bucket edges in "
            "days overdue (for example 30,60,90) — no default "
            "buckets are assumed, nothing was aged or exported"
        )
    edges: list[int] = []
    for part in text.split(","):
        piece = part.strip()
        if not (piece.isascii() and piece.isdigit() and len(piece) <= 18):
            raise ValueError(
                f"edges {raw!r} is not a list of whole days like 30,60,90 — refused, nothing was aged or exported"
            )
        edges.append(int(piece))
    if any(edge <= 0 for edge in edges):
        raise ValueError(f"edges {raw!r} must be positive whole days — refused, nothing was aged or exported")
    if edges != sorted(set(edges)):
        raise ValueError(f"edges {raw!r} must be strictly increasing — refused, nothing was aged or exported")
    return edges


def _receivables_aging(self: Store, contract_id: int, as_of: str, edges: list[int]) -> dict[str, Any]:
    """Certified unpaid tranches aged into user-declared buckets.

    Due date is the first certificate in the claim's chain plus
    the contract's recorded payment_due_days (GCC 45 period as
    written in the PCC), the same layer rule as late interest, so
    a correction never resets the age; a tranche with no due date
    recorded (legacy contract)
    is named in its own bucket, never guessed. Fully paid
    tranches are excluded and counted. Money stays Decimal."""
    if not edges:
        raise ValueError(
            "edges is required: declare the aging bucket edges in days overdue — no default buckets are assumed"
        )
    try:
        as_of_date = date.fromisoformat(as_of)
    except (TypeError, ValueError):
        raise ValueError(f"as_of {as_of!r} is not a YYYY-MM-DD date — refused, nothing was aged or exported") from None
    contract = self.get_contract(contract_id)
    if not contract:
        raise ValueError("contract not found")
    portfolio = self.portfolio(as_of_date.isoformat(), include_archived=True)
    row = next(r for r in portfolio["contracts"] if r["contract"]["id"] == contract_id)
    labels = ["not_yet_due"]
    previous = 0
    for edge in edges:
        labels.append(f"{previous + 1}-{edge}")
        previous = edge
    labels += [f"over_{edges[-1]}", "no_due_date"]
    buckets: dict[str, dict[str, Any]] = {label: {"label": label, "claims": 0, "amount": ZERO} for label in labels}
    rows: list[dict[str, Any]] = []
    paid_tranches = 0
    employer_credit = ZERO
    for tranche in row["tranches"]:
        outstanding = tranche["outstanding"]
        if outstanding < 0:
            # Overpaid after a down correction: an employer
            # credit, named beside the buckets, never aged and
            # never netted into not-yet-due.
            employer_credit += -outstanding
            continue
        if outstanding == 0:
            paid_tranches += 1
            continue
        if not tranche["due_date"]:
            label = "no_due_date"
        elif not tranche["days_overdue"]:
            label = "not_yet_due"
        else:
            label = f"over_{edges[-1]}"
            low = 0
            for edge in edges:
                if tranche["days_overdue"] <= edge:
                    label = f"{low + 1}-{edge}"
                    break
                low = edge
        buckets[label]["claims"] += 1
        buckets[label]["amount"] += outstanding
        rows.append({**tranche, "bucket": label})
    return {
        "contract": contract,
        "as_of": as_of_date.isoformat(),
        "edges": edges,
        "buckets": [buckets[label] for label in labels],
        "rows": rows,
        "paid_tranches": paid_tranches,
        "employer_credit": employer_credit,
        "total_outstanding": sum((r["outstanding"] for r in rows), ZERO),
    }

"""Payment certificate register: claimed vs certified by claim.

Derived from the frozen snapshots already on each claim, so the
register can never disagree with the claim screens: the claimed net
is the submitted snapshot's net, the certified net is the certified
snapshot's net.  Nothing is recorded here and no figure is invented:
a draft has no claimed figure, a submitted claim awaiting its
certificate is pending, and superseded versions are named and kept
out of the totals so no claim counts twice.
"""

from __future__ import annotations

import json
from decimal import ROUND_HALF_UP, Decimal, localcontext
from typing import TYPE_CHECKING, Any, cast

from .domain import from_jsonable
from .money import ZERO

if TYPE_CHECKING:
    from .store import Store

_PCT = Decimal("0.0001")


def _summary(raw: str | None) -> dict[str, Any]:
    if not raw:
        return {}
    return cast(dict[str, Any], from_jsonable(json.loads(raw)).get("summary", {}))


def _net(raw: str | None) -> Decimal | None:
    summary = _summary(raw)
    value = summary.get("net_current")
    return None if value is None else Decimal(str(value))


def _variance_pct(variance: Decimal, claimed: Decimal) -> Decimal | None:
    if claimed == ZERO:
        return None
    digits = len(variance.as_tuple().digits) + len(claimed.as_tuple().digits) + 10
    with localcontext() as ctx:
        ctx.prec = max(50, digits)
        return (variance / claimed * 100).quantize(_PCT, rounding=ROUND_HALF_UP)


def _certificate_register(self: Store, contract_id: int) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    certified_claims = 0
    claimed_total = ZERO
    certified_total = ZERO
    variance_total = ZERO
    pending_claims = 0
    pending_claimed = ZERO
    not_submitted = 0
    superseded = 0
    returned = 0
    for claim in self.conn.execute(
        "SELECT * FROM claims WHERE contract_id=? ORDER BY number, version",
        (contract_id,),
    ):
        claimed = _net(claim["snapshot_json"])
        certified = _net(claim["certified_snapshot_json"])
        status = str(claim["status"])
        if status == "superseded":
            state = "superseded"
            superseded += 1
        elif status == "returned":
            state = "returned"
            returned += 1
        elif certified is not None:
            state = "certified"
        elif claimed is not None:
            state = "pending_certification"
        else:
            state = "not_submitted"
        variance = None
        pct = None
        if state == "certified" and claimed is not None and certified is not None:
            variance = certified - claimed
            pct = _variance_pct(variance, claimed)
            certified_claims += 1
            claimed_total += claimed
            certified_total += certified
            variance_total += variance
        elif state == "pending_certification" and claimed is not None:
            pending_claims += 1
            pending_claimed += claimed
        elif state == "not_submitted":
            not_submitted += 1
        rows.append(
            {
                "claim_id": claim["id"],
                "claim_number": claim["number"],
                "version": claim["version"],
                "period_from": claim["period_from"],
                "period_to": claim["period_to"],
                "status": status,
                "state": state,
                "submitted_date": claim["submitted_date"] or "",
                "certificate_date": claim["certificate_date"] or "",
                "claimed_net": claimed if state != "not_submitted" else None,
                "certified_net": certified if state in ("certified", "superseded") else None,
                "variance": variance,
                "variance_pct": pct,
            }
        )
    totals: dict[str, Any] = {
        "certified_claims": certified_claims,
        "claimed_net": claimed_total,
        "certified_net": certified_total,
        "variance": variance_total,
        "pending_claims": pending_claims,
        "pending_claimed_net": pending_claimed,
        "not_submitted": not_submitted,
        "superseded": superseded,
        "returned": returned,
    }
    return {"rows": rows, "totals": totals}

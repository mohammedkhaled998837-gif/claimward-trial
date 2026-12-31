"""Defect notices during the defects liability period.

SPD GCC 38: the Project Manager notifies defects before the end of
the defects liability period and the contractor corrects them within
the time stated in the notice; the period extends while notified
defects remain uncorrected. GCC 50.2: the second half of retention
is repaid only when the period has passed AND all notified defects
are certified corrected. GCC 39.1: a defect not corrected in time
has its correction cost assessed by the Project Manager and paid by
the contractor — here that cost is a named deduction line on the
retention-release claim, never a silent adjustment.

Every transition is reversible from the screen with a written
reason, and the history is kept: certify -> reopen, withdraw ->
restore, assess cost -> clear cost.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .money import ZERO, parse_decimal
from .store_archive_guard import archived_guard
from .store_identity import field_date as _defect_date
from .store_identity import identity_key, present, reason_too_long
from .store_register import insert_entry

if TYPE_CHECKING:
    from .store import Store


ENTRY_FIELDS = (
    "number",
    "description",
    "notice_date",
    "repair_deadline",
    "notice_reference",
)


def _required_text(fields: dict[str, Any], name: str) -> str:
    value = str(fields.get(name) or "").strip()
    if not value:
        raise ValueError(f"{name} is required — refused, nothing stored")
    too_long = reason_too_long(name, value)
    if too_long:
        raise ValueError(too_long)
    return value


def _register_identity_dup(self: Store, contract_id: int, number: str) -> dict[str, Any] | None:
    """One register, one identity: defect notices and snags share
    the table and its UNIQUE(contract_id, number), so a reference
    already recorded under either kind (case/space/zero-width
    variants included) is the same identity, never a second row
    and never a raw UNIQUE error."""
    rows = self.conn.execute("SELECT * FROM defect_notices WHERE contract_id=? ORDER BY id", (contract_id,)).fetchall()
    return next((dict(r) for r in rows if identity_key(r["number"]) == identity_key(number)), None)


@archived_guard("contract", "create_defect_notice")
def _create_defect_notice(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        number = _required_text(fields, "number")
        description = _required_text(fields, "description")
        notice_date = _defect_date(fields, "notice_date", required=True)
        deadline = _defect_date(fields, "repair_deadline", required=True)
        notice_date = present(notice_date, "notice_date")
        deadline = present(deadline, "deadline")
        if deadline < notice_date:
            raise ValueError(
                f"repair_deadline {deadline.isoformat()} is before "
                f"notice_date {notice_date.isoformat()} — refused, nothing stored"
            )
        reference = str(fields.get("notice_reference") or "").strip()
        too_long = reason_too_long("notice_reference", reference)
        if too_long:
            raise ValueError(too_long)
        # Notice number is document identity: case/space/zero-width
        # variants are the same notice, never two rows blocking (or
        # releasing) retention twice.
        dup = _register_identity_dup(self, contract_id, number)
        if dup:
            kind = "snag" if dup["kind"] == "snag" else "defect notice"
            raise ValueError(
                f"defect notice {number} is the same identity as recorded "
                f"{kind} {dup['number']} (case/space/zero-width variants are one "
                "identity in this register) — same number twice refused, nothing stored"
            )
        history = f"notified {notice_date.isoformat()} deadline {deadline.isoformat()}"
        if reference:
            history += f" reference {reference}"
        return insert_entry(
            self.conn,
            "defect_notices",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                number,
                description,
                notice_date.isoformat(),
                deadline.isoformat(),
                reference,
                history,
            ),
        )


def _list_defect_notices(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM defect_notices WHERE contract_id=? AND kind='defect_notice' ORDER BY id",
            (contract_id,),
        )
    ]


def _get_defect_notice(self: Store, defect_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM defect_notices WHERE id=?", (defect_id,)).fetchone()
    return dict(row) if row else None


def _open_defect_notices(self: Store, contract_id: int) -> list[dict[str, Any]]:
    """Notices still standing against the second retention half:
    notified and neither PM-certified corrected nor withdrawn."""
    # Snags share this register (kind='snag') but are the
    # pre-handover punch list, not GCC 38 notices: an open snag
    # never extends the defects period or blocks retention.
    return [d for d in self.list_defect_notices(contract_id) if d["status"] == "notified"]


def _require_defect(self: Store, defect_id: int) -> dict[str, Any]:
    defect = self.get_defect_notice(defect_id)
    if not defect:
        raise ValueError("defect notice not found — nothing changed")
    return defect


@archived_guard("defect", "certify_defect_corrected")
def _certify_defect_corrected(self: Store, defect_id: int, fields: dict[str, Any]) -> None:
    defect = _require_defect(self, defect_id)
    if defect["status"] != "notified":
        raise ValueError(
            f"defect notice {defect['number']} is {defect['status']}; only a "
            "standing notice is certified corrected — reopen or restore it "
            "with a written reason first, nothing changed"
        )
    repaired = _defect_date(fields, "repaired_date", required=True)
    certified = _defect_date(fields, "pm_certified_date", required=True)
    reference = _required_text(fields, "pm_certificate_reference")
    repaired = present(repaired, "repaired")
    certified = present(certified, "certified")
    if repaired.isoformat() < defect["notice_date"]:
        raise ValueError(
            f"repaired_date {repaired.isoformat()} is before notice_date "
            f"{defect['notice_date']} on {defect['number']} — refused, nothing changed"
        )
    if certified < repaired:
        raise ValueError(
            f"pm_certified_date {certified.isoformat()} is before repaired_date "
            f"{repaired.isoformat()} — refused, nothing changed"
        )
    history = (
        defect["history"] + f"\nrepaired {repaired.isoformat()} PM certified {certified.isoformat()} {reference}"
    ).strip()
    with self.conn:
        self.conn.execute(
            "UPDATE defect_notices SET status='certified', repaired_date=?,"
            " pm_certified_date=?, pm_certificate_reference=?, history=?"
            " WHERE id=?",
            (repaired.isoformat(), certified.isoformat(), reference, history, defect_id),
        )


@archived_guard("defect", "set_defect_notice_status")
def _set_defect_notice_status(self: Store, defect_id: int, status: str, reason: str) -> None:
    """Reopen a certification, withdraw a notice recorded in error,
    or restore a withdrawn notice — always with a written reason."""
    defect = _require_defect(self, defect_id)
    reason = (reason or "").strip()
    if not reason:
        raise ValueError("Refused — reason is required, nothing changed")
    too_long = reason_too_long("reason", reason)
    if too_long:
        raise ValueError(too_long)
    allowed = {
        "notified": ("certified", "withdrawn"),  # reopen / restore
        "withdrawn": ("notified", "certified"),
    }
    if defect["status"] not in allowed.get(status, ()):
        raise ValueError(
            f"defect notice {defect['number']} is {defect['status']}; it cannot "
            f"move to {status} from there — nothing changed"
        )
    history = (defect["history"] + f"\n{status}: {reason}").strip()
    with self.conn:
        if status == "notified":
            # Reopening keeps the repair/certification record visible in
            # history; the live fields clear so the gate stands again.
            self.conn.execute(
                "UPDATE defect_notices SET status='notified', repaired_date='',"
                " pm_certified_date='', pm_certificate_reference='', history=?"
                " WHERE id=?",
                (history, defect_id),
            )
        else:
            self.conn.execute(
                "UPDATE defect_notices SET status=?, history=? WHERE id=?",
                (status, history, defect_id),
            )


@archived_guard("defect", "assess_defect_cost")
def _assess_defect_cost(self: Store, defect_id: int, fields: dict[str, Any]) -> None:
    """GCC 39.1: PM-assessed cost of an uncorrected defect."""
    defect = _require_defect(self, defect_id)
    if defect["status"] != "notified":
        raise ValueError(
            f"defect notice {defect['number']} is {defect['status']}; an "
            "uncorrected-defect cost is assessed only while the notice "
            "stands — nothing changed"
        )
    raw = str(fields.get("assessed_cost") or "").strip()
    if not raw:
        raise ValueError("assessed_cost is required — refused, nothing changed")
    cost = parse_decimal(raw, "assessed_cost")
    if cost <= ZERO:
        raise ValueError(f"assessed_cost {raw} is not above zero — refused, nothing changed")
    reason = _required_text(fields, "assessed_cost_reason")
    assessed_on = _defect_date(fields, "assessed_cost_date", required=True)
    assessed_on = present(assessed_on, "assessed_on")
    if assessed_on.isoformat() < defect["notice_date"]:
        raise ValueError(
            f"assessed_cost_date {assessed_on.isoformat()} is before notice_date "
            f"{defect['notice_date']} on {defect['number']} — refused, nothing changed"
        )
    history = (defect["history"] + f"\nuncorrected cost assessed {cost} on {assessed_on.isoformat()}: {reason}").strip()
    with self.conn:
        self.conn.execute(
            "UPDATE defect_notices SET assessed_cost=?, assessed_cost_reason=?,"
            " assessed_cost_date=?, history=? WHERE id=?",
            (str(cost), reason, assessed_on.isoformat(), history, defect_id),
        )


@archived_guard("defect", "clear_defect_cost")
def _clear_defect_cost(self: Store, defect_id: int, reason: str) -> None:
    defect = _require_defect(self, defect_id)
    reason = (reason or "").strip()
    if not reason:
        raise ValueError("Refused — reason is required, nothing changed")
    if not defect["assessed_cost"]:
        raise ValueError(f"defect notice {defect['number']} has no assessed cost to clear — nothing changed")
    history = (defect["history"] + f"\nassessed cost cleared: {reason}").strip()
    with self.conn:
        self.conn.execute(
            "UPDATE defect_notices SET assessed_cost='', assessed_cost_reason='',"
            " assessed_cost_date='', history=? WHERE id=?",
            (history, defect_id),
        )


def defect_deduction_prefix(defect: dict[str, Any]) -> str:
    """Fixed head of a defect-cost deduction line, so a line left
    behind by an earlier assessment of the same notice is recognised
    as that notice's line even after the assessment changes."""
    return f"uncorrected defect {defect['number']} cost assessed by the Project Manager (GCC 39.1): "


def is_defect_deduction_line(reason: str, defect: dict[str, Any]) -> bool:
    """True when a stored deduction reason is this notice's line.

    Lines stored before the English-only round carry the same
    English prefix after an Arabic head and an em dash; both forms
    are recognised so an old line is replaced, never stacked.
    """
    prefix = defect_deduction_prefix(defect)
    return reason.startswith(prefix) or f" — {prefix}" in reason


def defect_cost_deduction_reason(defect: dict[str, Any]) -> str:
    """The named deduction line an assessed uncorrected defect puts
    on the retention-release claim (GCC 39.1)."""
    return defect_deduction_prefix(defect) + str(defect["assessed_cost_reason"])


def assessed_cost(defect: dict[str, Any]) -> Decimal | None:
    raw = str(defect.get("assessed_cost") or "").strip()
    return Decimal(raw) if raw else None


# -- snagging / punch list (same register, kind='snag') -------
# The engineer walks the works before handover and lists what is
# not finished or not right, by location, with the party who must
# fix it and a due date the user writes — no period is invented.
# Lifecycle: open -> ready (party says done) -> reinspection pass
# closes it, fail sends it back open with the count kept. Every
# step is reversible from the screen with a written reason.


@archived_guard("contract", "create_snag")
def _create_snag(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        number = _required_text(fields, "reference")
        location = _required_text(fields, "location")
        description = _required_text(fields, "description")
        party = _required_text(fields, "responsible_party")
        raised = _defect_date(fields, "raised_date", required=True)
        due = _defect_date(fields, "due_date", required=True)
        raised = present(raised, "raised")
        due = present(due, "due")
        if due < raised:
            raise ValueError(
                f"due_date {due.isoformat()} is before raised_date {raised.isoformat()} — refused, nothing stored"
            )
        dup = _register_identity_dup(self, contract_id, number)
        if dup:
            kind = "snag" if dup["kind"] == "snag" else "defect notice"
            raise ValueError(
                f"snag {number} is the same identity as recorded {kind} "
                f"{dup['number']} (case/space/zero-width variants are one "
                "identity in this register) — same reference twice refused, "
                "nothing stored"
            )
        history = f"raised {raised.isoformat()} at {location}, {party} to fix by {due.isoformat()}"
        cur = self.conn.execute(
            "INSERT INTO defect_notices (contract_id, number, description,"
            " notice_date, repair_deadline, status, history, kind, location,"
            " responsible_party) VALUES (?,?,?,?,?,'open',?,'snag',?,?)",
            (contract_id, number, description, raised.isoformat(), due.isoformat(), history, location, party),
        )
        self.conn.commit()
        return cur.lastrowid


def _list_snags(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM defect_notices WHERE contract_id=? AND kind='snag' ORDER BY id",
            (contract_id,),
        )
    ]


def _require_snag(self: Store, snag_id: int) -> dict[str, Any]:
    row = self.conn.execute("SELECT * FROM defect_notices WHERE id=? AND kind='snag'", (snag_id,)).fetchone()
    if not row:
        raise ValueError("snag not found — nothing changed")
    return dict(row)


def _snag_totals(self: Store, contract_id: int, today: date) -> dict[str, Any]:
    snags = self.list_snags(contract_id)
    standing = [s for s in snags if s["status"] in ("open", "ready")]
    overdue = [s for s in standing if s["repair_deadline"] < today.isoformat()]
    by_location: dict[str, int] = {}
    by_party: dict[str, int] = {}
    for s in standing:
        by_location[s["location"]] = by_location.get(s["location"], 0) + 1
        by_party[s["responsible_party"]] = by_party.get(s["responsible_party"], 0) + 1
    return {
        "open": len(standing),
        "ready": sum(1 for s in standing if s["status"] == "ready"),
        "closed": sum(1 for s in snags if s["status"] == "closed"),
        "withdrawn": sum(1 for s in snags if s["status"] == "withdrawn"),
        "overdue": len(overdue),
        "overdue_refs": [s["number"] for s in overdue],
        "by_location": by_location,
        "by_party": by_party,
    }


@archived_guard("defect", "mark_snag_ready")
def _mark_snag_ready(self: Store, snag_id: int, fields: dict[str, Any]) -> None:
    snag = _require_snag(self, snag_id)
    if snag["status"] != "open":
        raise ValueError(
            f"snag {snag['number']} is {snag['status']}; only an open snag "
            "is marked ready for reinspection — nothing changed"
        )
    ready = _defect_date(fields, "ready_date", required=True)
    ready = present(ready, "ready")
    if ready.isoformat() < snag["notice_date"]:
        raise ValueError(
            f"ready_date {ready.isoformat()} is before raised_date "
            f"{snag['notice_date']} on {snag['number']} — refused, nothing changed"
        )
    history = (snag["history"] + f"\nready for reinspection {ready.isoformat()}").strip()
    with self.conn:
        self.conn.execute(
            "UPDATE defect_notices SET status='ready', ready_date=?, history=? WHERE id=?",
            (ready.isoformat(), history, snag_id),
        )


@archived_guard("defect", "reinspect_snag")
def _reinspect_snag(self: Store, snag_id: int, fields: dict[str, Any]) -> None:
    snag = _require_snag(self, snag_id)
    if snag["status"] != "ready":
        raise ValueError(
            f"snag {snag['number']} is {snag['status']}; reinspection needs "
            "the party to mark it ready first — nothing changed"
        )
    outcome = str(fields.get("outcome") or "").strip()
    if outcome not in ("pass", "fail"):
        raise ValueError(f"outcome {outcome!r} is not pass or fail — refused, nothing changed")
    when = _defect_date(fields, "reinspection_date", required=True)
    inspector = _required_text(fields, "reinspector")
    when = present(when, "when")
    if when.isoformat() < snag["ready_date"]:
        raise ValueError(
            f"reinspection_date {when.isoformat()} is before ready_date "
            f"{snag['ready_date']} on {snag['number']} — refused, nothing changed"
        )
    count = int(snag["reinspection_count"]) + 1
    if outcome == "pass":
        history = (
            snag["history"] + f"\nreinspection {count} passed {when.isoformat()} by {inspector} — closed"
        ).strip()
        with self.conn:
            self.conn.execute(
                "UPDATE defect_notices SET status='closed', reinspection_date=?,"
                " reinspector=?, reinspection_count=?, history=? WHERE id=?",
                (when.isoformat(), inspector, count, history, snag_id),
            )
    else:
        reason = _required_text(fields, "reason")
        history = (
            snag["history"] + f"\nreinspection {count} failed {when.isoformat()} by {inspector}: {reason} — back open"
        ).strip()
        with self.conn:
            self.conn.execute(
                "UPDATE defect_notices SET status='open', ready_date='',"
                " reinspection_date=?, reinspector=?, reinspection_count=?,"
                " history=? WHERE id=?",
                (when.isoformat(), inspector, count, history, snag_id),
            )


@archived_guard("defect", "set_snag_status")
def _set_snag_status(self: Store, snag_id: int, status: str, reason: str) -> None:
    """Withdraw a snag raised in error, restore it, or reopen a
    closed one — always with a written reason."""
    snag = _require_snag(self, snag_id)
    reason = (reason or "").strip()
    if not reason:
        raise ValueError("Refused — reason is required, nothing changed")
    too_long = reason_too_long("reason", reason)
    if too_long:
        raise ValueError(too_long)
    allowed = {
        "withdrawn": ("open", "ready"),
        "open": ("withdrawn", "closed"),
    }
    if snag["status"] not in allowed.get(status, ()):
        raise ValueError(
            f"snag {snag['number']} is {snag['status']}; it cannot move to {status} from there — nothing changed"
        )
    history = (snag["history"] + f"\n{status}: {reason}").strip()
    with self.conn:
        self.conn.execute(
            "UPDATE defect_notices SET status=?, history=? WHERE id=?",
            (status, history, snag_id),
        )


@archived_guard("defect", "correct_snag")
def _correct_snag(self: Store, snag_id: int, fields: dict[str, Any]) -> None:
    snag = _require_snag(self, snag_id)
    if snag["status"] in ("closed", "withdrawn"):
        raise ValueError(
            f"snag {snag['number']} is {snag['status']}; reopen or restore "
            "it with a written reason before correcting — nothing changed"
        )
    location = _required_text(fields, "location")
    party = _required_text(fields, "responsible_party")
    due = _defect_date(fields, "due_date", required=True)
    reason = _required_text(fields, "reason")
    due = present(due, "due")
    if due.isoformat() < snag["notice_date"]:
        raise ValueError(
            f"due_date {due.isoformat()} is before raised_date "
            f"{snag['notice_date']} on {snag['number']} — refused, nothing changed"
        )
    history = (snag["history"] + f"\ncorrected to {location}, {party}, due {due.isoformat()}: {reason}").strip()
    with self.conn:
        self.conn.execute(
            "UPDATE defect_notices SET location=?, responsible_party=?, repair_deadline=?, history=? WHERE id=?",
            (location, party, due.isoformat(), history, snag_id),
        )

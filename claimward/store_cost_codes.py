"""Cost codes: budget vs actual vs open commitments.

The engineer records each cost code from the contractor's own cost
records — the code, its description, the budget, the actual cost so
far and the open commitments (committed but not yet actual).  The
forecast final cost is actual + open committed, so a commitment is
counted once: when it becomes actual the user moves it from
committed to actual and the forecast does not move.  Variance is
budget - forecast and a code whose forecast passes its budget is
named over budget.  The program invents no budget, actual or
commitment: a blank amount is refused by name and an explicit 0
means none.  There is no published source for a contractor's own
cost-code structure or amounts; they are the user's.  Money is
Decimal end to end.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, localcontext
from functools import partial
from typing import TYPE_CHECKING, Any

from .money import ZERO, parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
from .store_register import insert_entry, update_entry

if TYPE_CHECKING:
    from .store import Store


_required = partial(required_field, check_length=False, recorded=True)


ENTRY_FIELDS = (
    "code",
    "description",
    "budget",
    "actual",
    "committed",
)


def _amount(fields: dict[str, Any], name: str) -> Decimal:
    value = parse_decimal(_required(fields, name), name)
    if value < ZERO:
        raise ValueError(f"{name} cannot be negative ({value}) — refused, nothing stored")
    return value


_reason = reason_text


def _decorate(row: dict[str, Any]) -> dict[str, Any]:
    budget = Decimal(row["budget"])
    actual = Decimal(row["actual"])
    committed = Decimal(row["committed"])
    row["budget"] = budget
    row["actual"] = actual
    row["committed"] = committed
    row["forecast"] = actual + committed
    row["variance"] = budget - row["forecast"]
    row["over_budget"] = row["forecast"] > budget
    if budget == ZERO:
        row["percent_of_budget"] = None
    else:
        with localcontext() as ctx:
            # Precision sized to the written operands so a tiny
            # budget against a near-cap forecast still quantizes.
            ctx.prec = max(
                50,
                row["forecast"].adjusted()
                - budget.adjusted()
                + len(row["forecast"].as_tuple().digits)
                + len(budget.as_tuple().digits)
                + 10,
            )
            row["percent_of_budget"] = (row["forecast"] / budget * Decimal("100")).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
    return row


def _list_cost_codes(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        _decorate(dict(r))
        for r in self.conn.execute(
            "SELECT * FROM cost_codes WHERE contract_id=? ORDER BY code, id",
            (contract_id,),
        )
    ]


def _get_cost_code(self: Store, record_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM cost_codes WHERE id=?", (record_id,)).fetchone()
    if not row:
        return None
    return _decorate(dict(row))


def _check_code_free(self: Store, contract_id: int, code: str, exclude_id: int | None = None) -> None:
    for row in _list_cost_codes(self, contract_id):
        if row["id"] == exclude_id or row["status"] != "standing":
            continue
        if row["code"].casefold() == code.casefold():
            raise ValueError(
                f"cost code {row['code']} is already recorded standing — "
                "same code twice refused, nothing stored; correct it instead"
            )


@archived_guard("contract", "create_cost_code")
def _create_cost_code(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        code = _required(fields, "code")
        description = _required(fields, "description")
        budget = _amount(fields, "budget")
        actual = _amount(fields, "actual")
        committed = _amount(fields, "committed")
        _check_code_free(self, contract_id, code)
        return insert_entry(
            self.conn,
            "cost_codes",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                code,
                description,
                str(budget),
                str(actual),
                str(committed),
                f"recorded {code} budget {budget} actual {actual} committed {committed}",
            ),
        )


@archived_guard("cost_code", "correct_cost_code")
def _correct_cost_code(self: Store, record_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_cost_code(self, record_id)
        if not row:
            raise ValueError("cost code not found — nothing changed")
        reason = _reason(str(fields.get("reason") or ""))
        if row["status"] != "standing":
            raise ValueError(f"cost code {row['code']} is {row['status']}; it cannot be corrected")
        budget = _amount(fields, "budget")
        actual = _amount(fields, "actual")
        committed = _amount(fields, "committed")
        history = (
            row["history"] + f"\ncorrected budget {row['budget']} -> {budget}, actual {row['actual']} -> {actual}, "
            f"committed {row['committed']} -> {committed}: {reason}"
        ).strip()
        update_entry(
            self.conn,
            "cost_codes",
            ("budget", "actual", "committed", "history"),
            (str(budget), str(actual), str(committed), history),
            record_id,
        )


@archived_guard("cost_code", "set_cost_code_status")
def _set_cost_code_status(self: Store, record_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_cost_code(self, record_id)
        if not row:
            raise ValueError("cost code not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"cost code {row['code']} is {row['status']}; it cannot move to {status} from there — nothing changed"
            )
        if status == "standing":
            _check_code_free(self, row["contract_id"], row["code"], exclude_id=record_id)
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "cost_codes", ("status", "history"), (status, history), record_id)


def _cost_code_totals(self: Store, contract_id: int) -> dict[str, Any]:
    totals: dict[str, Any] = {
        "standing": 0,
        "cancelled": 0,
        "budget": ZERO,
        "actual": ZERO,
        "committed": ZERO,
        "forecast": ZERO,
        "variance": ZERO,
        "over_budget_codes": [],
    }
    for row in _list_cost_codes(self, contract_id):
        if row["status"] != "standing":
            totals["cancelled"] += 1
            continue
        totals["standing"] += 1
        totals["budget"] += row["budget"]
        totals["actual"] += row["actual"]
        totals["committed"] += row["committed"]
        totals["forecast"] += row["forecast"]
        if row["over_budget"]:
            totals["over_budget_codes"].append(row["code"])
    totals["variance"] = totals["budget"] - totals["forecast"]
    return totals

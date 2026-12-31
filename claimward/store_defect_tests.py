"""Defect-test instruction register (SPD GCC 37.1).

If the Project Manager instructs the Contractor to carry out a
test not specified in the Specification to check whether any work
has a Defect and the test shows that it does, the Contractor pays
for the test and any samples; if there is no Defect, the test is
a Compensation Event.  The register records each instruction and,
once known, its result and costs exactly as recorded; who bears
the cost follows the recorded result, and a test with no result
yet is named pending with its cost unallocated.  Totals are per
currency and currencies are never converted.
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, Any

from .importing_table import parse_date
from .money import ZERO, parse_decimal
from .store_archive_guard import archived_guard
from .store_fields import reason_text, required_field
from .store_identity import identity_key
from .store_register import insert_entry, update_entry

if TYPE_CHECKING:
    from .store import Store


_required = required_field


_reason = reason_text


ENTRY_FIELDS = (
    "reference",
    "instruction_date",
    "work_description",
    "currency",
)


def _cost(fields: dict[str, Any], name: str) -> Decimal:
    raw = str(fields.get(name) or "").strip()
    if not raw:
        raise ValueError(f"{name} is required — write 0 if none, refused, nothing changed")
    value = parse_decimal(raw, name)
    if value < 0:
        raise ValueError(f"{name} {value} is negative — refused, nothing changed")
    return value


def _list_defect_tests(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM defect_tests WHERE contract_id=? ORDER BY instruction_date, id",
            (contract_id,),
        )
    ]


def _get_defect_test(self: Store, test_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM defect_tests WHERE id=?", (test_id,)).fetchone()
    return dict(row) if row else None


@archived_guard("contract", "create_defect_test")
def _create_defect_test(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        raw_date = str(fields.get("instruction_date") or "").strip()
        if not raw_date:
            raise ValueError("instruction_date is required — refused, nothing stored")
        instruction_date = parse_date(raw_date, "instruction_date")
        work_description = _required(fields, "work_description")
        currency = _required(fields, "currency")
        for row in _list_defect_tests(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"defect test {reference} is the same test as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one test) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "defect_tests",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                instruction_date,
                work_description,
                currency,
                f"instructed test {reference} {currency} on {instruction_date}",
            ),
        )


@archived_guard("defect_test", "record_defect_test_result")
def _record_defect_test_result(self: Store, test_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_defect_test(self, test_id)
        if not row:
            raise ValueError("defect test not found — nothing changed")
        if row["status"] != "standing":
            raise ValueError(
                f"defect test {row['reference']} is {row['status']}; "
                "a result cannot be recorded on it — nothing changed"
            )
        if row["result"]:
            raise ValueError(
                f"defect test {row['reference']} already has result "
                f"{row['result']} on {row['result_date']}; withdraw it "
                "with a reason before recording another — nothing changed"
            )
        result = str(fields.get("result") or "").strip()
        if result not in ("defect", "no_defect"):
            raise ValueError(
                f"result must be chosen explicitly as defect or no_defect (got {result!r}) — refused, nothing changed"
            )
        raw_date = str(fields.get("result_date") or "").strip()
        if not raw_date:
            raise ValueError("result_date is required — refused, nothing changed")
        result_date = parse_date(raw_date, "result_date")
        if result_date < row["instruction_date"]:
            raise ValueError(
                f"result_date {result_date} is before the instruction "
                f"date {row['instruction_date']} of test "
                f"{row['reference']} — refused, nothing changed"
            )
        test_cost = _cost(fields, "test_cost")
        samples_cost = _cost(fields, "samples_cost")
        history = (
            row["history"]
            + f"\nresult {result} {result_date} test {test_cost} samples {samples_cost} {row['currency']}"
        ).strip()
        update_entry(
            self.conn,
            "defect_tests",
            ("result", "result_date", "test_cost", "samples_cost", "history"),
            (result, result_date, str(test_cost), str(samples_cost), history),
            test_id,
        )


@archived_guard("defect_test", "withdraw_defect_test_result")
def _withdraw_defect_test_result(self: Store, test_id: int, reason: str) -> None:
    with self.immediate():
        row = _get_defect_test(self, test_id)
        if not row:
            raise ValueError("defect test not found — nothing changed")
        reason = _reason(reason)
        if not row["result"]:
            raise ValueError(
                f"defect test {row['reference']} has no result; there is nothing to withdraw — nothing changed"
            )
        history = (
            row["history"] + f"\nresult withdrawn (was {row['result']} {row['result_date']} "
            f"test {row['test_cost']} samples {row['samples_cost']}): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE defect_tests SET result=NULL, result_date=NULL,"
            " test_cost=NULL, samples_cost=NULL, history=? WHERE id=?",
            (history, test_id),
        )
        self.conn.commit()


@archived_guard("defect_test", "set_defect_test_status")
def _set_defect_test_status(self: Store, test_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_defect_test(self, test_id)
        if not row:
            raise ValueError("defect test not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"defect test {row['reference']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "defect_tests", ("status", "history"), (status, history), test_id)


def defect_test_standing(row: dict[str, Any]) -> tuple[str, Decimal]:
    """(named bearer, amount) for one test row."""
    if row["status"] != "standing":
        return f"test {row['status']} — cost not allocated", ZERO
    if not row["result"]:
        return "pending — result not recorded yet, cost not allocated", ZERO
    amount = Decimal(row["test_cost"]) + Decimal(row["samples_cost"])
    if row["result"] == "defect":
        return "defect found — contractor pays test and samples (GCC 37.1)", amount
    return "no defect — Compensation Event (GCC 37.1)", amount


def _defect_test_totals(self: Store, contract_id: int) -> dict[str, dict[str, Any]]:
    totals: dict[str, dict[str, Any]] = {}
    for row in _list_defect_tests(self, contract_id):
        bucket = totals.setdefault(
            row["currency"],
            {"contractor_borne": ZERO, "compensation_event": ZERO, "pending": 0},
        )
        if row["status"] != "standing":
            continue
        if not row["result"]:
            bucket["pending"] += 1
            continue
        amount = Decimal(row["test_cost"]) + Decimal(row["samples_cost"])
        if row["result"] == "defect":
            bucket["contractor_borne"] += amount
        else:
            bucket["compensation_event"] += amount
    return totals

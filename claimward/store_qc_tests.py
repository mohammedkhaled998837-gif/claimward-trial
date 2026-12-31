"""Routine quality-control test register (cubes, slump, materials).

The engineer records each test against the BOQ item it belongs to,
with the required value and unit written from the specification —
the program invents no strength or limit, and a blank required
value is refused by name.  The comparison is chosen explicitly:
``at_least`` for a minimum (cube strength) or ``at_most`` for a
maximum (slump, absorption).  A blank measured value means the
result is not back yet and the test is named pending; once recorded,
pass/fail and the margin follow the written values.  This is the
contractor's own routine QC register, distinct from the GCC 37.1
defect-test instructions the Project Manager issues.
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
    "material",
    "boq_code",
    "location",
    "sample_date",
    "test_date",
    "required_value",
    "unit",
    "comparison",
    "measured_value",
)


def _value(fields: dict[str, Any], name: str) -> Decimal:
    raw = str(fields.get(name) or "").strip()
    if not raw:
        raise ValueError(f"{name} is required — write it as the specification states; refused, nothing stored")
    value = parse_decimal(raw, name)
    if value < ZERO:
        raise ValueError(f"{name} {value} is negative — refused, nothing stored")
    return value


def _decorate(row: dict[str, Any]) -> dict[str, Any]:
    required = Decimal(row["required_value"])
    if not row["measured_value"]:
        row["verdict"] = "pending"
        row["margin"] = None
        row["percent_of_required"] = None
        return row
    measured = Decimal(row["measured_value"])
    if row["comparison"] == "at_least":
        row["verdict"] = "pass" if measured >= required else "fail"
    else:
        row["verdict"] = "pass" if measured <= required else "fail"
    row["margin"] = measured - required
    row["percent_of_required"] = (measured / required * 100).quantize(Decimal("0.01")) if required != ZERO else None
    return row


def _list_qc_tests(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        _decorate(dict(r))
        for r in self.conn.execute(
            "SELECT * FROM qc_tests WHERE contract_id=? ORDER BY sample_date, id",
            (contract_id,),
        )
    ]


def _get_qc_test(self: Store, test_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM qc_tests WHERE id=?", (test_id,)).fetchone()
    return _decorate(dict(row)) if row else None


@archived_guard("contract", "create_qc_test")
def _create_qc_test(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        material = _required(fields, "material")
        boq_code = _required(fields, "boq_code")
        location = _required(fields, "location")
        unit = _required(fields, "unit")
        sample_date = parse_date(_required(fields, "sample_date"), "sample_date")
        comparison = str(fields.get("comparison") or "").strip()
        if comparison not in ("at_least", "at_most"):
            raise ValueError(
                "comparison must be chosen explicitly as at_least (a minimum, "
                f"like cube strength) or at_most (a maximum) (got {comparison!r}) "
                "— refused, nothing stored"
            )
        codes = {str(item["code"]) for item in self.list_items(contract_id)}
        if boq_code not in codes:
            raise ValueError(
                f"BOQ item {boq_code} is not in this contract's bill of quantities — refused, nothing stored"
            )
        required = _value(fields, "required_value")
        measured_raw = str(fields.get("measured_value") or "").strip()
        measured = _value(fields, "measured_value") if measured_raw else None
        test_raw = str(fields.get("test_date") or "").strip()
        test_date = parse_date(test_raw, "test_date") if test_raw else ""
        if measured is not None and not test_date:
            raise ValueError("test_date is required when a measured_value is recorded — refused, nothing stored")
        if test_date and test_date < sample_date:
            raise ValueError(f"test_date {test_date} is before the sample_date {sample_date} — refused, nothing stored")
        for row in _list_qc_tests(self, contract_id):
            if identity_key(row["reference"]) == identity_key(reference):
                raise ValueError(
                    f"QC test {reference} is the same test as recorded "
                    f"{row['reference']} (case/space/invisible variants are "
                    "one test) — same reference twice refused, nothing stored"
                )
        return insert_entry(
            self.conn,
            "qc_tests",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                material,
                boq_code,
                location,
                sample_date,
                test_date,
                str(required),
                unit,
                comparison,
                str(measured) if measured is not None else "",
                f"recorded {reference} {material} item {boq_code} "
                f"required {required} {unit} {comparison}"
                + (f" measured {measured} on {test_date}" if measured is not None else " pending"),
            ),
        )


@archived_guard("qc_test", "record_qc_result")
def _record_qc_result(self: Store, test_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_qc_test(self, test_id)
        if not row:
            raise ValueError("QC test not found — nothing changed")
        if row["status"] != "standing":
            raise ValueError(
                f"QC test {row['reference']} is {row['status']}; a result cannot be recorded on it — nothing changed"
            )
        if row["measured_value"]:
            raise ValueError(
                f"QC test {row['reference']} already has measured value "
                f"{row['measured_value']} {row['unit']} on {row['test_date']}; "
                "correct it with a reason instead — nothing changed"
            )
        measured = _value(fields, "measured_value")
        test_date = parse_date(_required(fields, "test_date"), "test_date")
        if test_date < row["sample_date"]:
            raise ValueError(
                f"test_date {test_date} is before the sample_date "
                f"{row['sample_date']} of test {row['reference']} "
                "— refused, nothing changed"
            )
        history = (row["history"] + f"\nresult measured {measured} {row['unit']} on {test_date}").strip()
        update_entry(
            self.conn,
            "qc_tests",
            ("measured_value", "test_date", "history"),
            (str(measured), test_date, history),
            test_id,
        )


@archived_guard("qc_test", "correct_qc_test")
def _correct_qc_test(self: Store, test_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _get_qc_test(self, test_id)
        if not row:
            raise ValueError("QC test not found — nothing changed")
        reason = _reason(str(fields.get("reason") or ""))
        if row["status"] != "standing":
            raise ValueError(f"QC test {row['reference']} is {row['status']}; it cannot be corrected — nothing changed")
        measured = _value(fields, "measured_value")
        history = (
            row["history"] + f"\nmeasured corrected {row['measured_value'] or 'pending'} -> {measured} "
            f"{row['unit']}: {reason}"
        ).strip()
        update_entry(self.conn, "qc_tests", ("measured_value", "history"), (str(measured), history), test_id)


@archived_guard("qc_test", "set_qc_test_status")
def _set_qc_test_status(self: Store, test_id: int, status: str, reason: str) -> None:
    with self.immediate():
        row = _get_qc_test(self, test_id)
        if not row:
            raise ValueError("QC test not found — nothing changed")
        reason = _reason(reason)
        allowed = {"cancelled": "standing", "standing": "cancelled"}
        if row["status"] != allowed.get(status):
            raise ValueError(
                f"QC test {row['reference']} is {row['status']}; "
                f"it cannot move to {status} from there — nothing changed"
            )
        history = (row["history"] + f"\n{status}: {reason}").strip()
        update_entry(self.conn, "qc_tests", ("status", "history"), (status, history), test_id)


def _qc_test_totals(self: Store, contract_id: int) -> dict[str, Any]:
    totals: dict[str, Any] = {
        "standing": 0,
        "pending": 0,
        "passed": 0,
        "failed": 0,
        "cancelled": 0,
        "failed_refs": [],
        "by_item": {},
    }
    for row in _list_qc_tests(self, contract_id):
        if row["status"] != "standing":
            totals["cancelled"] += 1
            continue
        totals["standing"] += 1
        bucket = totals["by_item"].setdefault(row["boq_code"], {"standing": 0, "failed": 0})
        bucket["standing"] += 1
        if row["verdict"] == "pending":
            totals["pending"] += 1
        elif row["verdict"] == "pass":
            totals["passed"] += 1
        else:
            totals["failed"] += 1
            totals["failed_refs"].append(row["reference"])
            bucket["failed"] += 1
    return totals

"""Progress report ES metrics register (SPD GCC 30.4).

Unless otherwise stated in the Specification, each progress
report shall include the Environmental and Social (ES) metrics
set out in Appendix B.  If stated in the PCC, the progress
report shall include status of compliance to cyber security
risks management, and any foreseeable cyber security risk and
mitigation (GCC 30.4).

Each entry is one progress report inclusion check.  The ES
basis is chosen explicitly with no default: Appendix B, or
otherwise stated in the Specification with its reference as
typed (refused under Appendix B; no metric is invented).  ES
state is explicit: included needs the metrics detail as typed,
not yet included is named against GCC 30.4 and carries no
detail.  Cyber PCC state is explicit: stated in the PCC needs
compliance status, foreseeable risk and mitigation all as
typed; not stated in the PCC carries none of them.  Correction
of the ES/cyber states and cancel/restore need a written
reason and history is preserved.
"""

from __future__ import annotations

from functools import partial
from typing import TYPE_CHECKING, Any

from .store_fields import choice_field, date_field, reason_text, required_field, text_field
from .store_register import insert_entry, refuse_duplicate_reference, set_entry_status, standing_entry

if TYPE_CHECKING:
    from .store import Store

ES_BASES = {
    "appendix_b": "Appendix B ES metrics — مقاييس Appendix B",
    "specification_otherwise": "Otherwise stated in the Specification — المواصفات قالت غير كده",
}

ES_STATES = {
    "included": "Included — اتضمّنت",
    "not_yet": "Not yet included — لسه ما اتضمّنتش",
}

CYBER_PCC_STATES = {
    "stated_in_pcc": "Stated in the PCC — مذكور في PCC",
    "not_stated_in_pcc": "Not stated in the PCC — مش مذكور في PCC",
}


_required = required_field


_optional = partial(text_field, required=False, length="name")


_reason = reason_text


_choice = partial(choice_field, style="dict_never_guessed")


_date = date_field


ENTRY_FIELDS = (
    "reference",
    "report_period",
    "report_date",
    "es_basis",
    "specification_reference",
    "es_state",
    "es_detail",
    "cyber_pcc_state",
    "cyber_compliance_status",
    "cyber_foreseeable_risk",
    "cyber_mitigation",
)


def _es(fields: dict[str, Any]) -> tuple[str, str]:
    state = _choice(fields, "es_state", ES_STATES)
    detail = _optional(fields, "es_detail")
    if state == "included":
        if not detail:
            raise ValueError("included ES metrics need es_detail — refused, nothing stored")
    elif detail:
        raise ValueError("not_yet included report carries no es_detail — refused, nothing stored")
    return state, detail


def _cyber(fields: dict[str, Any]) -> tuple[str, str, str, str]:
    state = _choice(fields, "cyber_pcc_state", CYBER_PCC_STATES)
    status = _optional(fields, "cyber_compliance_status")
    risk = _optional(fields, "cyber_foreseeable_risk")
    mitigation = _optional(fields, "cyber_mitigation")
    if state == "stated_in_pcc":
        if not status or not risk or not mitigation:
            raise ValueError(
                "cyber stated in the PCC needs cyber_compliance_status, "
                "cyber_foreseeable_risk and cyber_mitigation (GCC 30.4) "
                "— refused, nothing stored"
            )
    elif status or risk or mitigation:
        raise ValueError(
            "cyber not stated in the PCC carries no compliance status, "
            "foreseeable risk or mitigation — refused, nothing stored"
        )
    return state, status, risk, mitigation


def progress_es_metrics_standing(row: dict[str, Any]) -> str:
    """Named standing of one report; not yet named against the clause."""
    if row["status"] != "standing":
        return f"entry {row['status']} — not counted"
    es = "ES metrics included" if row["es_state"] == "included" else "ES metrics not yet included — against GCC 30.4"
    cyber = "cyber stated in PCC" if row["cyber_pcc_state"] == "stated_in_pcc" else "cyber not stated in PCC"
    return f"{row['reference']} {row['report_period']} ({row['es_basis']}): {es}, {cyber} (GCC 30.4)"


def _list_progress_es_metrics(self: Store, contract_id: int) -> list[dict[str, Any]]:
    return [
        dict(r)
        for r in self.conn.execute(
            "SELECT * FROM progress_es_metrics WHERE contract_id=? ORDER BY report_date, reference, id",
            (contract_id,),
        )
    ]


def _get_progress_es_metrics(self: Store, entry_id: int) -> dict[str, Any] | None:
    row = self.conn.execute("SELECT * FROM progress_es_metrics WHERE id=?", (entry_id,)).fetchone()
    return dict(row) if row else None


def _standing_row(self: Store, entry_id: int) -> dict[str, Any]:
    return standing_entry(_get_progress_es_metrics(self, entry_id), "progress ES metrics")


def _create_progress_es_metrics(self: Store, contract_id: int, fields: dict[str, Any]) -> int | None:
    with self.immediate():
        reference = _required(fields, "reference")
        period = _required(fields, "report_period")
        report_date = _date(fields, "report_date")
        basis = _choice(fields, "es_basis", ES_BASES)
        spec_reference = _optional(fields, "specification_reference")
        if basis == "specification_otherwise" and not spec_reference:
            raise ValueError("specification_otherwise needs specification_reference as typed — refused, nothing stored")
        if basis == "appendix_b" and spec_reference:
            raise ValueError("appendix_b basis carries no specification_reference — refused, nothing stored")
        es_state, es_detail = _es(fields)
        cyber_state, cyber_status, cyber_risk, cyber_mitigation = _cyber(fields)
        refuse_duplicate_reference(_list_progress_es_metrics(self, contract_id), reference)
        history = (
            f"report {period} dated {report_date}; ES basis {basis}"
            + (f" ({spec_reference})" if spec_reference else "")
            + f"; ES {es_state}"
            + (f": {es_detail}" if es_state == "included" else "")
            + f"; cyber {cyber_state}"
            + (
                f": status {cyber_status}; risk {cyber_risk}; mitigation {cyber_mitigation}"
                if cyber_state == "stated_in_pcc"
                else ""
            )
        )
        return insert_entry(
            self.conn,
            "progress_es_metrics",
            ("contract_id", *ENTRY_FIELDS, "history"),
            (
                contract_id,
                reference,
                period,
                report_date,
                basis,
                spec_reference,
                es_state,
                es_detail,
                cyber_state,
                cyber_status,
                cyber_risk,
                cyber_mitigation,
                history,
            ),
        )


def _correct_progress_es_metrics(self: Store, entry_id: int, fields: dict[str, Any]) -> None:
    with self.immediate():
        row = _standing_row(self, entry_id)
        es_state, es_detail = _es(fields)
        cyber_state, cyber_status, cyber_risk, cyber_mitigation = _cyber(fields)
        reason = _reason(str(fields.get("reason") or ""))
        history = (
            row["history"]
            + f"\ncorrected ES state (was {row['es_state']}, now {es_state}"
            + (f": {es_detail}" if es_state == "included" else "")
            + f") and cyber state (was {row['cyber_pcc_state']}, now {cyber_state}"
            + (
                f": status {cyber_status}; risk {cyber_risk}; mitigation {cyber_mitigation}"
                if cyber_state == "stated_in_pcc"
                else ""
            )
            + f"): {reason}"
        ).strip()
        self.conn.execute(
            "UPDATE progress_es_metrics SET es_state=?, es_detail=?, "
            "cyber_pcc_state=?, cyber_compliance_status=?, "
            "cyber_foreseeable_risk=?, cyber_mitigation=?, history=? WHERE id=?",
            (
                es_state,
                es_detail,
                cyber_state,
                cyber_status,
                cyber_risk,
                cyber_mitigation,
                history,
                entry_id,
            ),
        )
        self.conn.commit()


def _set_progress_es_metrics_status(self: Store, entry_id: int, status: str, reason: str) -> None:
    with self.immediate():
        set_entry_status(
            self.conn,
            "progress_es_metrics",
            _get_progress_es_metrics(self, entry_id),
            status,
            reason,
            "progress ES metrics",
        )


def _progress_es_metrics_totals(self: Store, contract_id: int) -> dict[str, Any]:
    rows = [r for r in _list_progress_es_metrics(self, contract_id) if r["status"] == "standing"]
    return {
        "standing": len(rows),
        "appendix_b": sum(1 for r in rows if r["es_basis"] == "appendix_b"),
        "specification_otherwise": sum(1 for r in rows if r["es_basis"] == "specification_otherwise"),
        "included": sum(1 for r in rows if r["es_state"] == "included"),
        "not_yet": sum(1 for r in rows if r["es_state"] == "not_yet"),
        "cyber_stated": sum(1 for r in rows if r["cyber_pcc_state"] == "stated_in_pcc"),
        "cyber_not_stated": sum(1 for r in rows if r["cyber_pcc_state"] == "not_stated_in_pcc"),
    }

"""Concrete cube / material QC test register screen."""

from __future__ import annotations

from typing import Any

from ..store_qc_tests import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect
from .register import csv_open

_VERDICT_AR = {
    "pass": "pass",
    "fail": "fail",
    "pending": "pending",
}


class QcTestsMixin(PageHost):
    def qc_tests_page(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        tests = self.store.list_qc_tests(contract_id)
        totals = self.store.qc_test_totals(contract_id)
        by_item = ", ".join(
            f"{esc(code)}: {v['standing']} (failed {v['failed']})" for code, v in sorted(totals["by_item"].items())
        )
        failed = ""
        if totals["failed_refs"]:
            failed = "<p class='warn'>failed: " + esc(", ".join(totals["failed_refs"])) + "</p>"
        blocks = []
        for t in tests:
            forms = ""
            if t["status"] == "standing" and t["verdict"] == "pending":
                forms = f"""
<form method='post' action='/qc-tests/{t["id"]}/result'>
<input name='measured_value' placeholder='measured' required>
<input name='test_date' placeholder='Test date YYYY-MM-DD' required>
<button>Record result</button></form>"""
            if t["status"] == "standing":
                forms += f"""
<form method='post' action='/qc-tests/{t["id"]}/correct'>
<input name='measured_value' placeholder='corrected measured' required>
<input name='reason' placeholder='correction reason' required>
<button class='secondary'>Correct</button></form>
<form method='post' action='/qc-tests/{t["id"]}/cancel'>
<input name='reason' placeholder='cancellation reason' required>
<button class='secondary'>Cancel</button></form>"""
            else:
                forms = f"""
<form method='post' action='/qc-tests/{t["id"]}/restore'>
<input name='reason' placeholder='restoration reason' required>
<button class='secondary'>Restore</button></form>"""
            comparison = "at least" if t["comparison"] == "at_least" else "at most"
            measured = (
                f"{esc(t['measured_value'])} {esc(t['unit'])}"
                f" (margin {t['margin']:+}"
                + (f", {t['percent_of_required']}% of required)" if t["percent_of_required"] is not None else ")")
                if t["measured_value"]
                else "not recorded yet"
            )
            blocks.append(f"""
<div class='card'><h2>{esc(t["reference"])} — {esc(t["material"])}</h2>
<p>Verdict: <strong>{_VERDICT_AR[t["verdict"]]}</strong>
{f" ({esc(t['status'])})" if t["status"] != "standing" else ""}<br>
BOQ item: {esc(t["boq_code"])} | Location: {esc(t["location"])}<br>
Required: {comparison} {esc(t["required_value"])} {esc(t["unit"])}<br>
Measured: {measured}<br>
Sample: {esc(t["sample_date"])}
{f" | Test: {esc(t['test_date'])}" if t["test_date"] else ""}</p>
{forms}
<p><small>{esc(t["history"])}</small></p></div>""")
        body = f"""
<h1>QC tests</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a> |
<a href='/contracts/{contract_id}/qc-tests.csv'>CSV — Export</a></p>
<p>The engineer records routine QC tests (concrete cubes,
slump, steel, bricks) linked to a BOQ item, and writes the
required value and its unit from the specification himself —
the program invents no strength and no limit, and a blank
field is rejected by name. The comparison is chosen
explicitly: at least for a minimum such as cube strength, or
at most for a maximum such as slump. A blank measured value
means the result has not yet come in and the test is pending,
and when it is recorded the verdict and the margin are
calculated from the written values. These are routine QC
tests, not the GCC 37.1 defect-discovery instructions that
the Project Manager issues. (Routine QC tests linked to a BOQ
item; the required value and unit are written from the
specification, the comparison is chosen explicitly, a blank
measured value is pending, and pass/fail with the margin
follows the written values.)</p>
<p>Standing: {totals["standing"]} | Passed: {totals["passed"]} |
Failed: {totals["failed"]} | Pending: {totals["pending"]} |
Cancelled: {totals["cancelled"]}<br>
By BOQ item: {by_item or "—"}</p>
{failed}
{"".join(blocks) or "<p>No QC tests recorded yet.</p>"}
<div class='card'><h2>New QC test</h2>
<form method='post' action='/contracts/{contract_id}/qc-tests'>
<div class='grid'>
<div><label>Reference *</label><input name='reference' required></div>
<div><label>Material *</label>
<input name='material' placeholder='concrete cubes' required></div>
<div><label>BOQ item *</label><input name='boq_code' required></div>
<div><label>Location *</label><input name='location' required></div>
<div><label>Sample date *</label>
<input name='sample_date' placeholder='YYYY-MM-DD' required></div>
<div><label>Test date</label>
<input name='test_date' placeholder='YYYY-MM-DD'></div>
<div><label>Required value *</label>
<input name='required_value' required></div>
<div><label>Unit *</label><input name='unit' placeholder='MPa' required></div>
<div><label>Comparison *</label>
<select name='comparison' required>
<option value=''>choose</option>
<option value='at_least'>at least (minimum)</option>
<option value='at_most'>at most (maximum)</option></select></div>
<div><label>Measured (blank = result not yet in)</label>
<input name='measured_value'></div>
</div><button>Record test</button></form></div>"""
        return page("QC tests", body)

    def create_qc_test(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_qc_test(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/qc-tests")
        self.store.audit(contract_id, "qc_test", f"{fields['reference']} {fields['boq_code']}")
        return redirect(f"/contracts/{contract_id}/qc-tests")

    def qc_test_action(self, test_id: int, form: Form, action: str) -> Response:
        test = self.store.get_qc_test(test_id)
        if not test:
            return error_page(["QC test not found"], status=404)
        back = f"/contracts/{test['contract_id']}/qc-tests"
        try:
            if action == "result":
                self.store.record_qc_result(
                    test_id,
                    {k: _first(form, k) for k in ("measured_value", "test_date")},
                )
            elif action == "correct":
                self.store.correct_qc_test(
                    test_id,
                    {k: _first(form, k) for k in ("measured_value", "reason")},
                )
            elif action == "cancel":
                self.store.set_qc_test_status(test_id, "cancelled", _first(form, "reason"))
            elif action == "restore":
                self.store.set_qc_test_status(test_id, "standing", _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown QC test action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], back)
        self.store.audit(test["contract_id"], f"qc_test_{action}", test["reference"])
        return redirect(back)

    def qc_tests_csv(self, contract_id: int) -> Response:
        out, writer, error = csv_open(self.store, contract_id)
        if error is not None:
            return error
        writer.writerow(
            [
                "reference",
                "material",
                "boq_item",
                "location",
                "sample_date",
                "test_date",
                "required_value",
                "unit",
                "comparison",
                "measured_value",
                "verdict",
                "margin",
                "percent_of_required",
                "status",
            ]
        )
        for t in self.store.list_qc_tests(contract_id):
            writer.writerow(
                [
                    _safe_csv_cell(t["reference"]),
                    _safe_csv_cell(t["material"]),
                    _safe_csv_cell(t["boq_code"]),
                    _safe_csv_cell(t["location"]),
                    t["sample_date"],
                    t["test_date"],
                    t["required_value"],
                    _safe_csv_cell(t["unit"]),
                    t["comparison"],
                    t["measured_value"],
                    t["verdict"],
                    "" if t["margin"] is None else str(t["margin"]),
                    "" if t["percent_of_required"] is None else str(t["percent_of_required"]),
                    t["status"],
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=qc-tests-{contract_id}.csv"},
        )

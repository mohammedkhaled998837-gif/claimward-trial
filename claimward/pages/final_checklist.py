"""Split from web.py without behavior change."""

from __future__ import annotations

from datetime import date, timedelta

from ..domain import (
    FINAL_CHECKLIST_ITEMS,
    RETENTION_RELEASE_MODES,
)
from ..domain_final import taking_over_deadline
from ..money import ZERO, fmt
from .common import Form, PageHost, Query, Response, _first, _select, error_page, esc, page, redirect


class FinalChecklistMixin(PageHost):
    def final_checklist_page(self, contract_id: int, query: Query) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        items = {r["item_key"]: r for r in self.store.list_final_checklist(contract_id)}
        blockers = self.store.final_checklist_blockers(contract_id)
        # A ticked item with a live blocker (it appeared after ticking)
        # does not count as settled: the page must not show complete
        # while unpaid/held/owed/open-event blockers are open.
        settled = sum(
            1 for key, r in items.items() if r["status"] in ("done", "not_applicable") and key not in blockers
        )
        blocker_html = ""
        if blockers:
            lines = "".join(f"<li>{esc(key)}: {esc(msg)}</li>" for key, msgs in blockers.items() for msg in msgs)
            blocker_html = (
                "<div class='warn'><strong>Live blockers open; the "
                "checklist is not complete and these items cannot be "
                "marked done or not applicable until settled:"
                f"</strong><ul>{lines}</ul></div>"
            )
        as_of = (query.get("as_of") or "").strip()
        closing = ""
        if not as_of:
            closing = (
                "<p class='warn'>Choose an as-of date so the closing "
                "numbers and the clock are computed; nothing is "
                "assumed.</p>"
            )
        else:
            try:
                as_of_date = date.fromisoformat(as_of)
            except ValueError:
                return error_page([f"as_of must be YYYY-MM-DD: {as_of}"], f"/contracts/{contract_id}/final-checklist")
            row = next(
                (
                    r
                    for r in self.store.portfolio(as_of, include_archived=True)["contracts"]
                    if r["contract"]["id"] == contract_id
                ),
                None,
            )
            if row:
                cur = esc(contract["currency"])
                if row["retention_held"] > 0 and row["defects_end_date"]:
                    left = row["defects_days_left"]
                    when = f"{left} days left" if left >= 0 else f"{-left} days overdue"
                    defects_line = (
                        f"<p class='warn'>After the final account: the "
                        f"defects liability period ends "
                        f"{esc(row['defects_end_date'])}, {when}; "
                        f"retention still held "
                        f"{fmt(row['retention_held'])} {cur} is released "
                        f"after that date by a retention-release claim "
                        f"(SPD GCC 50.2).</p>"
                    )
                elif row["retention_held"] > 0:
                    defects_line = (
                        "<p class='warn'>Retention still held "
                        f"{fmt(row['retention_held'])} {cur}; defects end "
                        "not computed: completion certificate date or "
                        "defects period not recorded.</p>"
                    )
                else:
                    defects_line = ""
                open_defects = self.store.open_defect_notices(contract_id)
                if open_defects:
                    names = ", ".join(f"{d['number']} (deadline {d['repair_deadline']})" for d in open_defects)
                    defects_line += (
                        "<p class='warn'>Notified defect(s) still "
                        f"standing: {esc(names)}; the defects period is "
                        "extended (GCC 38) and release of the remaining "
                        "retention is held until their repair is "
                        "certified or their assessed cost is deducted "
                        "by a named line (GCC 50.2/39.1) — see the "
                        "defect notices register.</p>"
                    )
                closing = f"""
<div class='card'><h2>Closing numbers at {esc(as_of)}</h2>
<table>
<tr><td>Final contract value (revised)</td>
<td class='num'>{fmt(row["revised"])} {cur}</td></tr>
<tr><td>Certified gross cumulative</td>
<td class='num'>{fmt(row["certified_gross"])} {cur}</td></tr>
<tr><td>Net certified payable</td>
<td class='num'>{fmt(row["net_payable"])} {cur}</td></tr>
<tr><td>Paid</td><td class='num'>{fmt(row["paid"])} {cur}</td></tr>
<tr><td>Outstanding</td>
<td class='num'>{fmt(row["outstanding"])} {cur}</td></tr>
<tr><td>Retention still held</td>
<td class='num'>{fmt(row["retention_held"])} {cur}</td></tr>
<tr><td>Advance balance</td>
<td class='num'>{fmt(row["advance_outstanding"])} {cur}</td></tr>
<tr><td>Delay damages cumulative</td>
<td class='num'>{fmt(row["damages"])} {cur}</td></tr>
<tr><td>Early-completion bonus cumulative (GCC 52.1)</td>
<td class='num'>{fmt(row.get("bonus") or ZERO)} {cur}</td></tr>
</table>
<p>Identity: net certified {fmt(row["net_payable"])} =
paid + outstanding ({fmt(row["paid"])} + {fmt(row["outstanding"])}).
Retention release condition from the contract settings: {
                    esc(
                        RETENTION_RELEASE_MODES.get(
                            contract["retention_release_mode"], contract["retention_release_mode"]
                        )
                    )
                }.</p>
{defects_line}
</div>"""
            fa = items["final_account"]
            if fa["recorded_date"] and ("SPD" in contract["rule_set"] or "World Bank" in contract["rule_set"]):
                submitted = date.fromisoformat(fa["recorded_date"])
                due = submitted + timedelta(days=56)
                if fa["pm_response_date"]:
                    clock = (
                        f"PM response {esc(fa['pm_response_kind'])} "
                        f"{esc(fa['pm_response_date'])}; 56-day deadline "
                        f"{due.isoformat()}"
                    )
                else:
                    left = (due - as_of_date).days
                    clock = (
                        f"56-day clock SPD GCC 59: deadline {due.isoformat()} — {left} days left"
                        if left >= 0
                        else f"56-day clock SPD GCC 59: deadline {due.isoformat()} — {-left} days overdue"
                    )
                closing += f"<p class='warn'>{clock}</p>"
            if "SPD" in contract["rule_set"] or "World Bank" in contract["rule_set"]:
                # GCC 58.1: the employer takes over the Site and the
                # Works within seven days of the completion
                # certificate. The deadline is derived only from the
                # certificate date recorded on the certified final
                # claim; a recorded taking-over date past it is shown
                # named as late, never refused or rewritten.
                finals = [
                    c for c in self.store.list_claims(contract_id) if c["status"] == "certified" and c["is_final"] == 1
                ]
                cert = str(finals[-1].get("completion_certificate_date") or "") if finals else ""
                deadline = taking_over_deadline(cert)
                if deadline is None:
                    taking = (
                        "Taking over (GCC 58.1): deadline not computed "
                        "— completion certificate date not recorded on "
                        "a certified final claim, and no date is "
                        "guessed."
                    )
                else:
                    item = items["taking_over"]
                    recorded = item["recorded_date"] if item["status"] == "done" else ""
                    if recorded:
                        late = (date.fromisoformat(recorded) - deadline).days
                        outcome = (
                            f"recorded {recorded}, late by {late} days"
                            if late > 0
                            else f"recorded {recorded}, within the seven days"
                        )
                    else:
                        left = (deadline - as_of_date).days
                        outcome = (
                            f"no taking over recorded yet — {left} days left"
                            if left >= 0
                            else f"no taking over recorded yet — {-left} days overdue"
                        )
                    taking = (
                        f"Taking over (GCC 58.1): completion "
                        f"certificate {cert}, deadline "
                        f"{deadline.isoformat()}; {outcome}."
                    )
                closing += f"<p class='warn'>{taking}</p>"
        blocks = []
        for key, _ar, en in FINAL_CHECKLIST_ITEMS:
            r = items[key]
            state = {"open": "open", "done": "done", "not_applicable": "not applicable"}[r["status"]]
            pm_fields = ""
            if key == "final_account":
                pm_fields = f"""
<div><label>PM response</label>
{
                    _select(
                        "pm_response_kind",
                        [("certificate", "certificate"), ("corrections", "schedule of corrections")],
                    )
                }</div>
<div><label>PM response date</label>
<input name='pm_response_date' placeholder='YYYY-MM-DD'></div>"""
            item_blockers = "".join(f"<p class='warn'>Live blocker: {esc(msg)}</p>" for msg in blockers.get(key, []))
            blocks.append(f"""
<div class='card'><h2>{esc(en)}</h2>
{item_blockers}
<p>Status: <strong>{state}</strong>
{f"| Evidence: {esc(r['evidence_ref'])}" if r["evidence_ref"] else ""}
{f"| Date: {esc(r['recorded_date'])}" if r["recorded_date"] else ""}
{f"| Reason: {esc(r['reason'])}" if r["reason"] else ""}
{f"| PM response: {esc(r['pm_response_kind'])} {esc(r['pm_response_date'])}" if r["pm_response_kind"] else ""}
</p>
<form method='post' action='/contracts/{contract_id}/final-checklist/{key}'>
<div class='grid'>
<div><label>New status *</label>
{
                _select(
                    "status",
                    [
                        ("done", "done with evidence"),
                        ("not_applicable", "not applicable with reason"),
                        ("open", "reopen with reason"),
                    ],
                )
            }</div>
<div><label>Evidence reference</label>
<input name='evidence_ref'></div>
<div><label>Recorded date</label>
<input name='recorded_date' placeholder='YYYY-MM-DD'></div>
<div><label>Reason</label><input name='reason'></div>
{pm_fields}
</div><button>Record</button></form>
{f"<p><small>{esc(r['history'])}</small></p>" if r["history"] else ""}
</div>""")
        body = f"""
<h1>Final account checklist</h1>
<p><a href='/contracts/{contract_id}'>← Contract</a></p>
<p>Nothing is ticked in advance: each item is done with
evidence and a date, or not applicable with a reason, and
reopening takes a reason with the history kept. Sources: SPD
GCC 59 (a detailed final account before the end of the
Defects Liability Period; the Project Manager certifies or
schedules corrections within 56 days), GCC 58.1 (the Employer
takes over within 7 days of the completion certificate), GCC
50/51/53, and FAR 52.232-5 (final payment and release). The
program does not decide that the account was accepted; it
shows what was recorded and what is still open.</p>
<p><strong>{settled}/13</strong> items settled
{"— checklist complete" if settled == 13 else "— open items remain"}</p>
{blocker_html}
<form method='get' action='/contracts/{contract_id}/final-checklist'>
<label>As-of date *</label>
<input name='as_of' placeholder='YYYY-MM-DD' required>
<button>Show closing numbers</button></form>
{closing}
{"".join(blocks)}"""
        return page("Final account checklist", body)

    def final_checklist_update(self, contract_id: int, item_key: str, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {
            k: _first(form, k)
            for k in ("status", "evidence_ref", "recorded_date", "reason", "pm_response_kind", "pm_response_date")
        }
        try:
            self.store.set_final_checklist_item(contract_id, item_key, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/final-checklist")
        return redirect(f"/contracts/{contract_id}/final-checklist")

    # -- portfolio / workload / owner payments ------------------------------

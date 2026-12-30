"""Temporary works, RFI, submittal and drawing revision register.

Drawings approval is SPD GCC 17; RFI/submittal due dates and blocked
BOQ items are entered by the engineer — no period is invented.
"""

from __future__ import annotations

import csv
import io
from datetime import date
from urllib.parse import quote

from ..importing_table import _decode_csv
from ..store_temporary_works import IMPORT_COLUMNS, temporary_works_standing
from .common import Form, PageHost, Response, _first, _safe_csv_cell, csv_attachment, error_page, esc, page, redirect
from .five_nav import five_nav
from .search import filter_rows, hidden_search, kept_search, search_box


def _kept_context(form: Form) -> str:
    """Query suffix keeping a valid entered as-of and the search.

    Actions taken from the RFI screen carry the as-of and the
    search the engineer entered, so the redirect back judges
    overdue at that date on the same filtered register instead
    of silently resetting to today and the whole register. A
    garbage as-of is never carried into a redirect.
    """
    parts = []
    raw = _first(form, "as_of").strip()
    try:
        parts.append(f"as_of={date.fromisoformat(raw).isoformat()}")
    except ValueError:
        pass
    search = kept_search(form)
    if search:
        parts.append(search[1:])
    return f"?{'&'.join(parts)}" if parts else ""


KIND_LABELS = {
    "temporary_works": "temporary works (GCC 17.1)",
    "contractor_drawing": "contractor drawing (GCC 17.5)",
    "rfi": "RFI",
    "submittal": "submittal",
    "drawing_revision": "drawing revision",
}


class TemporaryWorksMixin(PageHost):
    def temporary_works_page(self, contract_id: int, query: dict[str, str] | None = None) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        rows = self.store.list_temporary_works(contract_id)
        as_of = ((query or {}).get("as_of") or date.today().isoformat()).strip()
        totals = self.store.temporary_works_totals(contract_id, as_of=as_of)
        blocked = self.store.blocked_boq_items(contract_id)
        q = (query or {}).get("q", "")
        shown = filter_rows(
            rows,
            q,
            lambda r: (
                r["reference"],
                r["kind"],
                KIND_LABELS.get(r["kind"], ""),
                r["description"],
                r["blocked_items"],
                r["revision"],
                r["status"],
                r["history"],
            ),
        )
        search = search_box(
            f"/contracts/{contract_id}/temporary-works",
            q,
            len(shown),
            len(rows),
            extra=f"<input type='hidden' name='as_of' value='{esc(as_of)}'>",
            cancelled=sum(1 for r in rows if r["status"] == "cancelled"),
            clear_path=f"/contracts/{contract_id}/temporary-works?as_of={quote(as_of)}",
        )
        blocks = []
        for row in shown:
            standing = temporary_works_standing(row)
            if row["decision"]:
                decision_text = f"PM decision: <strong>{esc(row['decision'])}</strong> {esc(row['decision_date'])}"
                decision_form = f"""
<form method='post' action='/temporary-works/{row["id"]}/withdraw-decision'>
<input type='hidden' name='as_of' value='{esc(as_of)}'>
{hidden_search(q)}
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw decision</button></form>"""
            else:
                decision_text = "awaiting PM approval"
                decision_form = f"""
<form method='post' action='/temporary-works/{row["id"]}/decision'>
<input type='hidden' name='as_of' value='{esc(as_of)}'>
{hidden_search(q)}
<div class='grid'>
<div><label>Decision *</label>
<select name='decision' required>
<option value=''>choose</option>
<option value='approved'>approved</option>
<option value='rejected'>rejected</option>
</select></div>
<div><label>Decision date *</label>
<input name='decision_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required dir='ltr'></div>
</div>
<button class='secondary'>Record decision</button></form>"""
            if row["third_party"] == "required" and not row["third_party_date"]:
                third_text = "third-party approval required, not recorded (GCC 17.4)"
                third_form = f"""
<form method='post' action='/temporary-works/{row["id"]}/third-party'>
<input type='hidden' name='as_of' value='{esc(as_of)}'>
{hidden_search(q)}
<label>Third-party approval date *</label>
<input name='third_party_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required dir='ltr'>
<button class='secondary'>Record third-party approval</button></form>"""
            elif row["third_party_date"]:
                third_text = f"Third-party approval: {esc(row['third_party_date'])}"
                third_form = f"""
<form method='post' action='/temporary-works/{row["id"]}/withdraw-third-party'>
<input type='hidden' name='as_of' value='{esc(as_of)}'>
{hidden_search(q)}
<input name='reason' placeholder='Reason' required>
<button class='secondary'>Withdraw third-party approval</button></form>"""
            else:
                third_text = "third-party approval not required"
                third_form = ""
            action_name = "cancel" if row["status"] == "standing" else "restore"
            action_label = "Cancel submittal" if action_name == "cancel" else "Restore submittal"
            blocks.append(f"""
<div class='card'><h2>Submittal {esc(row["reference"])}</h2>
<p>{esc(KIND_LABELS.get(row["kind"], row["kind"]))} |
Submitted: {esc(row["submitted_date"])} |
Status: <strong>{esc(row["status"])}</strong><br>
{esc(row["description"])}<br>
{f"Due: {esc(row['due_date'])}" + (" <span class='over'>overdue</span>" if row.get("due_date") and not row["decision"] and row["status"] == "standing" and row["due_date"] < as_of else "") + "<br>" if row.get("due_date") else ""}
{f"revision {esc(row['revision'])}<br>" if row.get("revision") else ""}
{f"Blocked BOQ items: {esc(row['blocked_items'])}<br>" if row.get("blocked_items") else ""}
{decision_text}<br>
{third_text}<br>
Standing: <strong>{esc(standing)}</strong></p>
{decision_form}
{third_form}
<form method='post' action='/temporary-works/{row["id"]}/{action_name}'>
<input type='hidden' name='as_of' value='{esc(as_of)}'>
{hidden_search(q)}
<input name='reason' placeholder='Reason' required>
<button class='secondary'>{action_label}</button></form>
<p><small>{esc(row["history"])}</small></p></div>""")
        nav = five_nav(
            contract_id,
            "temporary-works",
            "RFI and submittals screen navigation",
            (f"/contracts/{contract_id}/temporary-works.csv", "CSV export"),
        )
        body = f"""
<h1>RFI, submittals, drawing revisions &amp; temporary works</h1>
{nav}
<p>The Contractor submits the specifications and drawings that
show the proposed temporary works to the Project Manager for
approval (GCC 17.1), obtains third-party approval of the
temporary works design where required (GCC 17.4), and any
drawing the Contractor prepares for carrying out the temporary
or permanent works needs the Project Manager's approval before
it is used (GCC 17.5). The Project Manager's approval does not
change the Contractor's responsibility for the design of the
temporary works (GCC 17.2-17.3). Record each submittal, its
decision and the third-party approval here; one that still has
no decision shows as awaiting PM approval and must not be used
yet. Blocked BOQ items are counted only while the submittal is
standing with no decision, and a decision or cancellation
frees the items from the blocked list.
(Blocked BOQ items count only while standing with no decision;
a decision or cancellation frees them.) Source: World Bank SPD
Small Works GCC 17
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor submits Temporary Works Specification and
Drawings for the Project Manager's approval, obtains third-party
approval where required, and no Contractor Drawing is used
before prior PM approval; approval does not alter the
Contractor's design responsibility.)</p>
<div class='card'><h2>Totals (standing)</h2>
<table><tr><th>Standing</th>
<th>Approved</th>
<th>Rejected</th>
<th>Awaiting PM</th>
<th>Awaiting third party</th><th>Overdue</th></tr>
<tr><td class='num total'>{totals["standing"]}</td>
<td class='num total'>{totals["approved"]}</td>
<td class='num total'>{totals["rejected"]}</td>
<td class='num total'>{totals["awaiting_pm"]}</td>
<td class='num total'>{totals["awaiting_third_party"]}</td><td class='num total'>{totals["overdue"]}</td></tr>
</table>
<p>Blocked BOQ items now: <strong class='num'>{esc(", ".join(blocked) or "none")}</strong>
(as of {esc(as_of)})</p></div>
{search}
{"".join(blocks) or ("<p>no submittals yet.</p>" if not rows else "")}
<div class='card noprint'><h2>New submittal</h2>
<form method='post' action='/contracts/{contract_id}/temporary-works'>
<input type='hidden' name='as_of' value='{esc(as_of)}'>
{hidden_search(q)}
<div class='grid'>
<div><label>Reference *</label><input name='reference' required autocapitalize='off' spellcheck='false' autocorrect='off' dir='ltr'></div>
<div><label>Kind *</label>
<select name='kind' required>
<option value=''>choose</option>
<option value='temporary_works'>temporary works</option>
<option value='contractor_drawing'>contractor drawing</option>
<option value='rfi'>RFI</option>
<option value='submittal'>submittal</option>
<option value='drawing_revision'>drawing revision</option>
</select></div>
<div><label>Submitted date *</label>
<input name='submitted_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' required dir='ltr'></div>
<div><label>Third-party approval *</label>
<select name='third_party' required>
<option value=''>choose</option>
<option value='required'>required</option>
<option value='not_required'>not required</option>
</select></div>
</div>
<div><label>Due date (entered by the engineer)</label>
<input name='due_date' placeholder='YYYY-MM-DD or DD/MM/YYYY' dir='ltr'></div>
<div><label>Revision</label><input name='revision' autocapitalize='off' spellcheck='false' autocorrect='off' dir='ltr'></div>
<div><label>Blocked BOQ items (A,B)</label>
<input name='blocked_items' autocapitalize='off' spellcheck='false' autocorrect='off' dir='ltr'></div>
<label>Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>Record</button></form></div>
<div class='card noprint'><h2>Import register CSV</h2>
<p>Columns: {esc(",".join(IMPORT_COLUMNS))}. Any error on any line:
0 imported and nothing is recorded.</p>
<form method='post' enctype='multipart/form-data' action='/contracts/{contract_id}/temporary-works/import'>
<input type='hidden' name='as_of' value='{esc(as_of)}'>
{hidden_search(q)}
<label>Encoding *</label>
<select name='encoding' required><option value=''>choose</option>
<option value='utf-8'>UTF-8</option><option value='windows-1256'>Windows-1256</option></select>
<input type='file' name='register_file' accept='.csv,text/csv' required>
<button>Import</button></form></div>"""
        return page(
            f"RFI, submittals, drawing revisions & temporary works — {contract['name']}",
            body,
        )

    def create_temporary_work(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {
            k: _first(form, k)
            for k in (
                "reference",
                "kind",
                "submitted_date",
                "due_date",
                "revision",
                "description",
                "third_party",
                "blocked_items",
            )
        }
        try:
            self.store.create_temporary_work(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/temporary-works{_kept_context(form)}")
        self.store.audit(contract_id, "temporary_work", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/temporary-works{_kept_context(form)}")

    def temporary_works_action(self, sub_id: int, form: Form, action: str) -> Response:
        row = self.store.get_temporary_work(sub_id)
        if not row:
            return error_page(["temporary works submittal not found"], status=404)
        try:
            if action == "decision":
                fields = {k: _first(form, k) for k in ("decision", "decision_date")}
                self.store.record_temporary_works_decision(sub_id, fields)
            elif action == "withdraw-decision":
                self.store.withdraw_temporary_works_decision(sub_id, _first(form, "reason"))
            elif action == "third-party":
                fields = {"third_party_date": _first(form, "third_party_date")}
                self.store.record_third_party_approval(sub_id, fields)
            elif action == "withdraw-third-party":
                self.store.withdraw_third_party_approval(sub_id, _first(form, "reason"))
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_temporary_works_status(sub_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown temporary works action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/temporary-works{_kept_context(form)}")
        self.store.audit(row["contract_id"], f"temporary_work_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/temporary-works{_kept_context(form)}")

    def temporary_works_csv(self, contract_id: int) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow([*IMPORT_COLUMNS, "decision", "decision_date", "status"])
        for row in self.store.list_temporary_works(contract_id):
            writer.writerow(
                [_safe_csv_cell(row.get(col) or "") for col in (*IMPORT_COLUMNS, "decision", "decision_date", "status")]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            csv_attachment("temporary-works", contract_id),
        )

    def import_temporary_works(
        self, contract_id: int, form: Form, files: dict[str, tuple[str, bytes]] | None
    ) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        encoding = _first(form, "encoding").strip()
        if encoding not in ("utf-8", "windows-1256"):
            return error_page(
                ["encoding must be chosen explicitly as utf-8 or windows-1256 — 0 imported"],
                f"/contracts/{contract_id}/temporary-works{_kept_context(form)}",
            )
        upload = (files or {}).get("register_file")
        if not upload:
            return error_page(
                ["register_file is required — 0 imported"],
                f"/contracts/{contract_id}/temporary-works{_kept_context(form)}",
            )
        try:
            text = _decode_csv(upload[1], encoding)
        except ValueError as exc:
            return error_page(
                [str(exc)],
                f"/contracts/{contract_id}/temporary-works{_kept_context(form)}",
            )
        try:
            count = self.store.import_temporary_works_csv(contract_id, text)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/temporary-works{_kept_context(form)}")
        self.store.audit(contract_id, "temporary_works_import", str(count))
        return redirect(f"/contracts/{contract_id}/temporary-works{_kept_context(form)}")

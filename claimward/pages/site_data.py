"""Site data register page (SPD GCC 14.1)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..store_site_data import ENTRY_FIELDS, SOURCES, site_data_standing
from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import entry_card_tail, open_register_page


class SiteDataMixin(PageHost):
    def site_data_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, raw_as_of, error = open_register_page(self.store, contract_id, query, "site-data", parse=True)
        if error is not None:
            return error
        rows = self.store.list_site_data(contract_id)
        totals = self.store.site_data_totals(contract_id, as_of.isoformat() if as_of else None)
        if as_of is None:
            as_of_note = (
                "<p>اختار تاريخ عرض as_of عشان أيام انتظار الفحص تتحسب؛ "
                "من غيره تاريخ الاستلام بيظهر بس. (Choose an as_of date "
                "to count awaiting-examination days; without one, the "
                "received date is named with no day-count judgement.)</p>"
            )
        else:
            as_of_note = f"<p>الحكم عند {as_of.isoformat()} — judged at {as_of.isoformat()}.</p>"
        blocks = [self._site_data_block(row, as_of) for row in rows]
        body = f"""
<h1>بيانات الموقع — Site data</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المقاول بيُعتبر إنه فحص أي بيانات موقع مذكورة في PCC، مضاف
ليها أي معلومات متاحة للمقاول (GCC 14.1)، وPCC هي اللي بتعدد
بيانات الموقع. سجّل هنا كل بيان بمصدره المختار صراحة (مذكور في
PCC، أو معلومة متاحة للمقاول، أو مصدر تاني لازم يتسمّى) وعنوانه
وتاريخ استلامه أو إتاحته، وبعدين الفحص لما يحصل بتاريخه ومين
فحصه؛ بيان PCC اللي لسه ما اتفحصش بيتمسى هنا لأن المقاول
محسوب إنه فحصه.
المصدر: World Bank SPD Small Works GCC 14.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
(The Contractor shall be deemed to have examined any Site
Data referred to in the PCC, supplemented by any
information available to the Contractor.)</p>
{as_of_note}
<form method='get' action='/contracts/{contract_id}/site-data'>
<label>تاريخ العرض As-of <input name='as_of' placeholder='YYYY-MM-DD'></label>
<button class='secondary'>اعرض عند التاريخ — Show at date</button></form>
<div class='card'><h2>الإجماليات — Totals</h2>
<table><tr><th>واقفة Standing</th>
<th>مذكورة في PCC PCC-listed</th>
<th>متاحة للمقاول Contractor available</th>
<th>مصدر تاني Other</th><th>اتفحصت Examined</th>
<th>مستنية فحص Awaiting examination</th>
<th>PCC لسه ما اتفحصتش PCC unexamined</th></tr>
<tr><td class='num'>{totals["standing"]}</td>
<td class='num'>{totals["pcc_listed"]}</td>
<td class='num'>{totals["contractor_available"]}</td>
<td class='num'>{totals["other"]}</td>
<td class='num'>{totals["examined"]}</td>
<td class='num'>{totals["awaiting_examination"]}</td>
<td class='num'>{totals["pcc_unexamined"]}</td></tr></table></div>
{"".join(blocks) or "<p>لسه مفيش بيانات موقع — no site data yet.</p>"}
<div class='card'><h2>بيان موقع جديد — New site data</h2>
<form method='post' action='/contracts/{contract_id}/site-data'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>المصدر Source *</label>
<select name='source' required>
<option value=''>اختر — choose</option>
<option value='pcc_listed'>مذكور في PCC — referred to in the PCC</option>
<option value='contractor_available'>معلومة متاحة للمقاول — available to the Contractor</option>
<option value='other'>مصدر تاني مسمّى — other named source</option>
</select></div>
<div><label>اسم المصدر التاني Other source name</label><input name='source_name'></div>
<div><label>العنوان Title *</label><input name='title' required></div>
<div><label>تاريخ الاستلام Received *</label>
<input name='received_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required></div>
</div>
<label>الوصف Description *</label>
<textarea name='description' rows='3' required></textarea>
<button>سجل البيان — Record site data</button></form></div>"""
        return page("بيانات الموقع", body)

    def _site_data_block(self, row: dict[str, Any], as_of: date | None) -> str:
        standing = site_data_standing(row, as_of)
        forms = []
        if row["examined_date"]:
            fact = f"اتفحص Examined: {esc(row['examined_date'])} — {esc(row['examined_by'])}"
            forms.append(f"""
<form method='post' action='/site-data/{row["id"]}/withdraw-examination'>
<input name='reason' placeholder='سبب السحب Reason' required>
<button class='secondary'>اسحب الفحص بسبب — Withdraw examination</button></form>""")
        else:
            fact = "لسه ما اتفحصش — not examined yet"
            forms.append(f"""
<form method='post' action='/site-data/{row["id"]}/examine'>
<label>تاريخ الفحص Examined *</label>
<input name='examined_date' placeholder='YYYY-MM-DD أو DD/MM/YYYY' required>
<label>مين فحص Examined by *</label>
<input name='examined_by' required>
<button class='secondary'>سجل الفحص — Record examination</button></form>""")
        forms.append(f"""
<form method='post' action='/site-data/{row["id"]}/correct'>
<div class='grid'>
<div><label>العنوان Title *</label><input name='title' value='{esc(row["title"])}' required></div>
<div><label>الوصف Description *</label>
<input name='description' value='{esc(row["description"])}' required></div>
<div><label>سبب التصحيح Reason *</label><input name='reason' required></div>
</div>
<button class='secondary'>صحح العنوان والوصف — Correct title &amp; description</button></form>""")
        source_name = f" | {esc(row['source_name'])}" if row["source_name"] else ""
        return f"""
<div class='card'><h2>بيان موقع Site data {esc(row["reference"])}</h2>
<p>{esc(SOURCES[row["source"]])}{source_name} | {esc(row["title"])}<br>
الاستلام Received: {esc(row["received_date"])} |
الحالة Status: <strong>{esc(row["status"])}</strong><br>
الوصف Description: {esc(row["description"])}<br>
{fact}<br>
الوضع Standing: <strong>{esc(standing)}</strong></p>
{entry_card_tail("site-data", row, forms, "الغِ البيان بسبب — Cancel entry", "استرجع البيان بسبب — Restore entry")}"""

    def create_site_data(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_site_data(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/site-data")
        self.store.audit(contract_id, "site_data", str(fields["reference"]))
        return redirect(f"/contracts/{contract_id}/site-data")

    def site_data_action(self, entry_id: int, form: Form, action: str) -> Response:
        row = self.store.get_site_data(entry_id)
        if not row:
            return error_page(["site data entry not found"], status=404)
        try:
            if action == "examine":
                fields = {k: _first(form, k) for k in ("examined_date", "examined_by")}
                self.store.examine_site_data(entry_id, fields)
            elif action == "withdraw-examination":
                self.store.withdraw_site_data_examination(entry_id, _first(form, "reason"))
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("title", "description", "reason")}
                self.store.correct_site_data(entry_id, fields)
            elif action in ("cancel", "restore"):
                status = "cancelled" if action == "cancel" else "standing"
                self.store.set_site_data_status(entry_id, status, _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown site data action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/site-data")
        self.store.audit(row["contract_id"], f"site_data_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/site-data")

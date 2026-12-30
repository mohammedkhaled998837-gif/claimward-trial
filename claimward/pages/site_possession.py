"""Possession of the site register page (SPD GCC 20.1)."""

from __future__ import annotations

from datetime import date
from typing import Any

from .common import Form, PageHost, Response, _first, error_page, esc, page, redirect
from .register import open_register_page

_FIELDS = ("reference", "part", "pcc_date")


class SitePossessionMixin(PageHost):
    def site_possession_page(self, contract_id: int, query: dict[str, str]) -> Response:
        contract, as_of, as_of_raw, error = open_register_page(self.store, contract_id, query, "site-possession")
        if error is not None:
            return error
        rows = self.store.list_site_possessions(contract_id)
        counts = self.store.site_possession_counts(contract_id, as_of)
        overdue = (
            f"not given past its PCC date {counts['overdue_not_given']} as of {as_of.isoformat()}"
            if as_of is not None
            else "not-given parts not judged (choose an as-of date)"
        )
        blocks = [self._possession_block(r, as_of) for r in rows]
        body = f"""
<h1>تسليم الموقع — Possession of the site</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a></p>
<p>المالك يسلّم المقاول كل أجزاء الموقع، ولو جزء ما اتسلّمش في
التاريخ المذكور في الشروط الخاصة PCC يعتبر المالك أخّر بداية
الأنشطة المرتبطة وده حدث تعويض Compensation Event (GCC 20.1).
المصدر: SPD Small Works Sep 2025 GCC 20.1
(&lt;https://documents1.worldbank.org/curated/en/099605511192511790/txt/IDU-29f78cf0-1542-4748-91d4-83e0db077be7.txt&gt;).
تاريخ الـPCC يتقري من العقد ويتكتب زي ما هو — مفيش تاريخ
افتراضي — وتاريخ التسليم الفعلي يتسجل لما يحصل.</p>
<p>الأجزاء Parts: standing {counts["standing"]} | given {counts["given"]} |
not given {counts["not_given"]} | given late {counts["given_late"]} |
{overdue} | Compensation Events {counts["compensation_events"]}</p>
<form method='get' action='/contracts/{contract_id}/site-possession'>
<label>الحالة بتاريخ As of</label>
<input name='as_of' value='{esc(as_of_raw)}' placeholder='YYYY-MM-DD'>
<button class='secondary'>اعرض — Show</button></form>
{"".join(blocks) or "<p>لسه مفيش أجزاء موقع مسجلة — no site parts recorded yet.</p>"}
<div class='card'><h2>جزء موقع جديد — New site part</h2>
<form method='post' action='/contracts/{contract_id}/site-possession'>
<div class='grid'>
<div><label>المرجع Reference *</label><input name='reference' required></div>
<div><label>الجزء Part of the Site *</label><input name='part' required></div>
<div><label>تاريخ التسليم في الـPCC — PCC date *</label>
<input name='pcc_date' placeholder='YYYY-MM-DD' required></div>
</div><button>سجل الجزء — Record part</button></form></div>"""
        return page("تسليم الموقع", body)

    def _possession_block(self, r: dict[str, Any], as_of: date | None) -> str:
        standing = r["status"] == "standing"
        pcc = date.fromisoformat(r["pcc_date"])
        if r["given_date"]:
            late = (date.fromisoformat(r["given_date"]) - pcc).days
            if late > 0:
                state = (
                    f"اتسلّم given {esc(r['given_date'])} — {late} day(s) late"
                    " after its PCC date: a Compensation Event (GCC 20.1)"
                )
            else:
                state = f"اتسلّم given {esc(r['given_date'])} — on time"
        elif as_of is not None and pcc < as_of:
            past = (as_of - pcc).days
            state = (
                f"لسه ما اتسلّمش not given — {past} day(s) past its PCC date"
                f" as of {as_of.isoformat()}: a Compensation Event (GCC 20.1)"
            )
        elif as_of is not None:
            state = f"لسه ما اتسلّمش not given as of {as_of.isoformat()}"
        else:
            state = "لسه ما اتسلّمش not given (choose an as-of date to judge it against its PCC date)"
        action = "cancel" if standing else "restore"
        label = "الغِ الجزء بسبب — Cancel part" if standing else "استرجع الجزء بسبب — Restore part"
        return f"""
<div class='card'><h2>{esc(r["reference"])}</h2>
<p>الحالة Status: <strong>{"واقف — standing" if standing else "ملغي بسبب — cancelled"}</strong><br>
الجزء Part: {esc(r["part"])} | تاريخ الـPCC — PCC date: {esc(r["pcc_date"])}<br>
{state}</p>
<form method='post' action='/site-possession/{r["id"]}/given'>
<input name='given_date' placeholder='تاريخ التسليم الفعلي Given date YYYY-MM-DD' required>
<button class='secondary'>سجل التسليم — Record possession given</button></form>
<form method='post' action='/site-possession/{r["id"]}/withdraw-given'>
<input name='reason' placeholder='سبب سحب التسليم — withdrawal reason' required>
<button class='secondary'>اسحب التسليم — Withdraw given</button></form>
<form method='post' action='/site-possession/{r["id"]}/correct'>
<input name='part' value='{esc(r["part"])}' required>
<input name='reason' placeholder='سبب التصحيح — correction reason' required>
<button class='secondary'>صحّح الجزء — Correct part</button></form>
<form method='post' action='/site-possession/{r["id"]}/{action}'>
<input name='reason' placeholder='سبب مكتوب — written reason' required>
<button class='secondary'>{label}</button></form>
<p><small>{esc(r["history"])}</small></p></div>"""

    def create_site_possession(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in _FIELDS}
        try:
            self.store.create_site_possession(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/site-possession")
        self.store.audit(contract_id, "site_possession", fields["reference"])
        return redirect(f"/contracts/{contract_id}/site-possession")

    def site_possession_action(self, possession_id: int, form: Form, action: str) -> Response:
        row = self.store.get_site_possession(possession_id)
        if not row:
            return error_page(["site possession not found"], status=404)
        try:
            if action == "given":
                self.store.record_possession_given(possession_id, {"given_date": _first(form, "given_date")})
            elif action == "withdraw-given":
                self.store.withdraw_possession_given(possession_id, {"reason": _first(form, "reason")})
            elif action == "correct":
                fields = {k: _first(form, k) for k in ("part", "reason")}
                self.store.correct_site_possession(possession_id, fields)
            else:
                status = {"cancel": "cancelled", "restore": "standing"}.get(action)
                if status is None:  # pragma: no cover - routes only pass known actions
                    return error_page([f"unknown site possession action {action}"], status=404)
                self.store.set_site_possession_status(possession_id, status, _first(form, "reason"))
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{row['contract_id']}/site-possession")
        self.store.audit(row["contract_id"], f"site_possession_{action}", row["reference"])
        return redirect(f"/contracts/{row['contract_id']}/site-possession")

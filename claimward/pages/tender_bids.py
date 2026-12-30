"""Subcontractor tender comparison screen."""

from __future__ import annotations

import csv
import io
from typing import Any

from ..store_tender_bids import ENTRY_FIELDS
from .common import Form, PageHost, Response, _first, _safe_csv_cell, error_page, esc, page, redirect

_COMPLIANCE_AR = {
    "compliant": "مطابق — compliant",
    "non_compliant": "غير مطابق — non-compliant",
}


class TenderBidsMixin(PageHost):
    def tender_bids_page(self, contract_id: int) -> Response:
        contract = self.store.get_contract(contract_id)
        if not contract:
            return error_page(["contract not found"], status=404)
        bids = self.store.list_tender_bids(contract_id)
        totals = self.store.tender_bid_totals(contract_id)
        blocks = []
        for b in bids:
            flags = []
            if b["is_lowest_overall"]:
                flags.append("الأقل عمومًا — lowest overall")
            if b["is_lowest_compliant"]:
                flags.append("الأقل المطابق — lowest compliant")
            if b["awarded"]:
                flags.append("تمت الترسية عليه — awarded")
            diff = ""
            if b["diff_from_lowest_compliant"] is not None:
                diff = (
                    f"<br>الفرق عن الأقل المطابق Difference from lowest compliant: "
                    f"{b['diff_from_lowest_compliant']:+} {esc(b['currency'])}"
                    f" ({b['diff_percent']:+}%)"
                )
            forms = ""
            if b["status"] == "standing":
                award_form = (
                    f"""
<form method='post' action='/tender-bids/{b["id"]}/unaward'>
<input name='reason' placeholder='سبب سحب الترسية' required>
<button class='secondary'>اسحب الترسية بسبب — Unaward</button></form>"""
                    if b["awarded"]
                    else f"""
<form method='post' action='/tender-bids/{b["id"]}/award'>
<input name='reason' placeholder='سبب الترسية' required>
<button>رسّي بسبب — Award</button></form>"""
                )
                forms = (
                    award_form
                    + f"""
<form method='post' action='/tender-bids/{b["id"]}/correct'>
<input name='bid_amount' placeholder='مبلغ مصحح — corrected amount' required>
<select name='compliance' required>
<option value=''>المطابقة — compliance</option>
<option value='compliant'>مطابق — compliant</option>
<option value='non_compliant'>غير مطابق — non-compliant</option></select>
<input name='reason' placeholder='سبب التصحيح' required>
<button class='secondary'>صحّح بسبب — Correct</button></form>
<form method='post' action='/tender-bids/{b["id"]}/cancel'>
<input name='reason' placeholder='سبب الإلغاء' required>
<button class='secondary'>الغي بسبب — Cancel</button></form>"""
                )
            else:
                forms = f"""
<form method='post' action='/tender-bids/{b["id"]}/restore'>
<input name='reason' placeholder='سبب الاسترجاع' required>
<button class='secondary'>استرجع بسبب — Restore</button></form>"""
            blocks.append(f"""
<div class='card'><h2>{esc(b["bidder"])} — {esc(b["package"])}</h2>
<p>العرض Bid: <strong>{esc(b["bid_amount"])} {esc(b["currency"])}</strong> |
{_COMPLIANCE_AR[b["compliance"]]}
{f" (ملغي — {esc(b['status'])})" if b["status"] != "standing" else ""}
{f"<br><strong>{esc(' | '.join(flags))}</strong>" if flags else ""}{diff}
{f"<br>صالح لحد Valid to: {esc(b['validity_date'])}" if b["validity_date"] else ""}
{f"<br>{esc(b['notes'])}" if b["notes"] else ""}</p>
{forms}
<p><small>{esc(b["history"])}</small></p></div>""")
        body = f"""
<h1>مقارنة عروض مقاولين الباطن — Subcontractor tender comparison</h1>
<p><a href='/contracts/{contract_id}'>← العقد Contract</a> |
<a href='/contracts/{contract_id}/tender-bids.csv'>تصدير CSV — Export</a></p>
<p>المهندس بيسجل العروض اللي وصلت لكل حزمة شغل زي ما اتقدمت:
المقاول والمبلغ والعملة، والمطابقة بيعلنها بنفسه صراحة — البرنامج
ما بيحكمش على مطابقة عرض ولا بيفرض قاعدة ترسية. لكل حزمة وعملة،
الأقل عمومًا والأقل المطابق بيتميزوا من العروض الواقفة، وكل عرض
بيبين فرقه عن الأقل المطابق بالفلوس والنسبة. الترسية بيعلنها
المهندس بسبب، وترسية واقفة واحدة بس لكل حزمة؛ التانية بتترفض
باسم اللي اترسى عليه. نفس المقاول مرتين في نفس الحزمة بيترفض
باسمه، والخانة الفاضية بتترفض باسمها ومفيش حاجة بتتسجل.
(Bids per work package as submitted; compliance and award are
leader-declared with a reason, lowest and lowest compliant are
flagged per package and currency, and every bid shows its
difference from the lowest compliant.)</p>
<p>واقفة Standing: {totals["standing"]} | مطابقة Compliant: {totals["compliant"]} |
غير مطابقة Non-compliant: {totals["non_compliant"]} |
اترسّت Awarded: {totals["awarded"]} | ملغية Cancelled: {totals["cancelled"]}</p>
{"".join(blocks) or "<p>لسه مفيش عروض مسجلة.</p>"}
<div class='card'><h2>عرض جديد — New bid</h2>
<form method='post' action='/contracts/{contract_id}/tender-bids'>
<div class='grid'>
<div><label>حزمة الشغل Work package *</label><input name='package' required></div>
<div><label>المقاول Bidder *</label><input name='bidder' required></div>
<div><label>مبلغ العرض Bid amount *</label><input name='bid_amount' required></div>
<div><label>العملة Currency *</label><input name='currency' required></div>
<div><label>المطابقة Compliance *</label>
<select name='compliance' required>
<option value=''>اختار — choose</option>
<option value='compliant'>مطابق — compliant</option>
<option value='non_compliant'>غير مطابق — non-compliant</option></select></div>
<div><label>صالح لحد Valid to</label>
<input name='validity_date' placeholder='YYYY-MM-DD'></div>
<div><label>ملاحظات Notes</label><input name='notes'></div>
</div><button>سجل العرض — Record bid</button></form></div>"""
        return page("مقارنة عروض الباطن", body)

    def create_tender_bid(self, contract_id: int, form: Form) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        fields: dict[str, Any] = {k: _first(form, k) for k in ENTRY_FIELDS}
        try:
            self.store.create_tender_bid(contract_id, fields)
        except ValueError as exc:
            return error_page([str(exc)], f"/contracts/{contract_id}/tender-bids")
        self.store.audit(contract_id, "tender_bid", f"{fields['package']} {fields['bidder']}")
        return redirect(f"/contracts/{contract_id}/tender-bids")

    def tender_bid_action(self, bid_id: int, form: Form, action: str) -> Response:
        bid = self.store.get_tender_bid(bid_id)
        if not bid:
            return error_page(["tender bid not found"], status=404)
        back = f"/contracts/{bid['contract_id']}/tender-bids"
        try:
            if action == "award":
                self.store.award_tender_bid(bid_id, _first(form, "reason"))
            elif action == "unaward":
                self.store.unaward_tender_bid(bid_id, _first(form, "reason"))
            elif action == "correct":
                self.store.correct_tender_bid(
                    bid_id,
                    {k: _first(form, k) for k in ("bid_amount", "compliance", "reason")},
                )
            elif action == "cancel":
                self.store.set_tender_bid_status(bid_id, "cancelled", _first(form, "reason"))
            elif action == "restore":
                self.store.set_tender_bid_status(bid_id, "standing", _first(form, "reason"))
            else:  # pragma: no cover - routes only pass known actions
                return error_page([f"unknown tender bid action {action}"], status=404)
        except ValueError as exc:
            return error_page([str(exc)], back)
        self.store.audit(bid["contract_id"], f"tender_bid_{action}", bid["bidder"])
        return redirect(back)

    def tender_bids_csv(self, contract_id: int) -> Response:
        if not self.store.get_contract(contract_id):
            return error_page(["contract not found"], status=404)
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            [
                "package",
                "bidder",
                "bid_amount",
                "currency",
                "compliance",
                "validity_date",
                "lowest_overall",
                "lowest_compliant",
                "diff_from_lowest_compliant",
                "diff_percent",
                "awarded",
                "status",
                "notes",
            ]
        )
        for b in self.store.list_tender_bids(contract_id):
            writer.writerow(
                [
                    _safe_csv_cell(b["package"]),
                    _safe_csv_cell(b["bidder"]),
                    b["bid_amount"],
                    _safe_csv_cell(b["currency"]),
                    b["compliance"],
                    b["validity_date"],
                    "yes" if b["is_lowest_overall"] else "",
                    "yes" if b["is_lowest_compliant"] else "",
                    "" if b["diff_from_lowest_compliant"] is None else str(b["diff_from_lowest_compliant"]),
                    "" if b["diff_percent"] is None else str(b["diff_percent"]),
                    "yes" if b["awarded"] else "",
                    b["status"],
                    _safe_csv_cell(b["notes"]),
                ]
            )
        return (
            200,
            "text/csv; charset=utf-8",
            out.getvalue().encode("utf-8-sig"),
            {"Content-Disposition": f"attachment; filename=tender-bids-{contract_id}.csv"},
        )

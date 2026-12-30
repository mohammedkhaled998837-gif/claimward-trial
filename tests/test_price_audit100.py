"""Price-adjustment audit trail + stale index month.

defects: index name/B/Io/Im/source/reference/period shown
nowhere on claim/contract/export (export also lacks
gross_before/price_adjustment/Pc), and a June claim silently applied
a May-period index.  Hand calc: gross 123456.78, A=0.60 B=0.40
Io=250 Im=255 -> Pc=1.008, adjustment 987.65.
"""

import unittest

from claimward.store import Store
from claimward.web import App


def make_app(index_period="2027-04", im="255"):
    store = Store(":memory:")
    app = App(store)

    def post(path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [app.csrf_token])
        return app.handle("POST", path, form, files)

    form = {
        "name": ["Price audit contract"],
        "project": ["P"],
        "owner": ["O"],
        "consultant": ["C"],
        "engineer": ["E"],
        "currency": ["EGP"],
        "country": ["مصر"],
        "rule_set": ["World Bank SPD Small Works (September 2025)"],
        "contract_amount": ["10000000"],
        "completion_date": ["2027-12-31"],
        "retention_pct": ["5"],
        "retention_release_mode": ["half_at_completion"],
        "advance_kind": ["amount"],
        "advance_value": ["0"],
        "advance_recovery_method": ["manual"],
        "advance_recovery_value": [""],
        "ld_rate_kind": ["none"],
        "ld_rate_value": [""],
        "ld_cap_kind": ["none"],
        "ld_cap_value": [""],
        "ld_cap_basis": ["original"],
        "rounding_rule": ["line_half_up_2"],
        "defects_liability_months": ["12"],
        "payment_due_days": ["28"],
        "rerate_mode": ["no_adjustment"],
        "fiscal_year_start_month": ["7"],
        "price_adjustment_basis": ["spd-gcc49-formula"],
        "price_fixed_a": ["0.60"],
        "price_retention_base": ["adjusted_certified"],
        "price_inputs": [f"حديد | Steel92 | 0.40 | 250 | {im} | Publisher92 | Bulletin92-Apr | {index_period}"],
        "interest_enabled": ["no"],
        "interest_rate_pct": [""],
        "interest_day_count": [""],
    }
    status, _, payload, headers = post("/contracts", form)
    assert status == 303, payload.decode()
    cid = int(headers["Location"].rsplit("/", 1)[1])
    boq = b"code,description,unit,qty,rate\nA,works,lot,3000000,1\n"
    status, _, payload, _ = post(
        f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", boq)}
    )
    assert status == 200, payload.decode()
    preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
    status, _, payload, _ = post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
    assert status == 303, payload.decode()
    return store, app, post, cid, form


def create_claim(post, store, cid, period_from, period_to, qty="123456.78"):
    item = store.list_items(cid)[0]
    return post(
        f"/contracts/{cid}/claims",
        {
            "period_from": [period_from],
            "period_to": [period_to],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            "prepared_by": ["E"],
            "consultant_name": ["C"],
            f"current_{item['id']}": [qty],
        },
    )


class PriceAuditTrailTest(unittest.TestCase):
    def test_claim_page_and_export_show_index_audit(self):
        store, app, post, cid, _ = make_app()
        status, _, payload, headers = create_claim(post, store, cid, "2027-04-01", "2027-04-30")
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        for path in (f"/claims/{claim_id}", f"/contracts/{cid}"):
            status, _, payload, _ = app.handle("GET", path)
            text = payload.decode()
            self.assertEqual(status, 200, path)
            for token in ("Steel92", "Publisher92", "Bulletin92-Apr", "2027-04", "0.40", "250", "255"):
                self.assertIn(token, text, f"{token} missing on {path}")
        status, _, payload, _ = app.handle("GET", f"/claims/{claim_id}")
        text = payload.decode()
        for token in ("gross_before", "123,456.78", "price_adjustment", "987.65", "Pc=1.008"):
            self.assertIn(token, text)
        status, _, payload, _ = app.handle("GET", f"/claims/{claim_id}/export.csv")
        self.assertEqual(status, 200)
        csv_text = payload.decode()
        for token in (
            "Steel92",
            "Publisher92",
            "Bulletin92-Apr",
            "2027-04",
            "gross_before",
            "123456.78",
            "price_adjustment",
            "987.65",
            "Pc",
            "1.008",
            "coefficient_b",
            "base_index_io",
            "current_index_im",
            "index_source",
            "index_reference",
            "index_period",
        ):
            self.assertIn(token, csv_text, f"{token} missing in export")
        store.close()


class StaleIndexMonthTest(unittest.TestCase):
    def test_june_claim_with_may_index_refused_naming_periods(self):
        store, app, post, cid, _ = make_app(index_period="2027-05", im="245")
        status, _, payload, _ = create_claim(post, store, cid, "2027-06-01", "2027-06-30")
        text = payload.decode()
        self.assertNotEqual(status, 303, text)
        self.assertIn("2027-05", text)
        self.assertIn("2027-06", text)
        self.assertEqual(store.list_claims(cid), [])
        store.close()

    def test_settings_change_making_draft_stale_warns_and_blocks_submit(self):
        store, app, post, cid, form = make_app()
        status, _, payload, headers = create_claim(post, store, cid, "2027-04-01", "2027-04-30")
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        # User corrects settings to the May index while April draft stands.
        changed = dict(form)
        changed["price_inputs"] = ["حديد | Steel92 | 0.40 | 250 | 245 | Publisher92 | Bulletin92-May | 2027-05"]
        status, _, payload, _ = post(f"/contracts/{cid}/settings", changed)
        self.assertEqual(status, 200, payload.decode())
        status, _, payload, _ = app.handle("GET", f"/claims/{claim_id}")
        text = payload.decode()
        self.assertIn("2027-05", text)
        self.assertIn("2027-04", text)
        self.assertTrue("stale" in text.lower() or "مش فترة" in text, text)
        status, _, payload, _ = post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-04-30"]})
        text = payload.decode()
        self.assertNotEqual(status, 303, text)
        self.assertIn("2027-05", text)
        self.assertIn("2027-04", text)
        self.assertEqual(store.get_claim(claim_id)["status"], "draft")
        store.close()


if __name__ == "__main__":
    unittest.main()

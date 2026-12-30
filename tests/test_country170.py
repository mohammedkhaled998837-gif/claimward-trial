"""Country is an explicit required named setting per contract — no default,
blank/spaces/missing refused named with nothing created, stored, shown on
the contract page, correctable (blank correction refused) on settings, and
the rule-set choice on screen carries its source URL next to it.
Legacy databases gain the column empty (not recorded), never invented.
"""

import re
import sqlite3
import tempfile
import unittest
from pathlib import Path

from claimward.store import Store
from claimward.web import App

FORM = {
    "name": ["عقد البلد 170"],
    "project": ["P170"],
    "owner": ["O"],
    "consultant": ["C"],
    "engineer": ["E"],
    "fiscal_year_start_month": ["7"],
    "currency": ["CUR170"],
    "country": ["بلد-170-صريح COUNTRY170"],
    "rule_set": ["World Bank SPD Small Works (September 2025)"],
    "contract_amount": ["111111.11"],
    "completion_date": ["2027-12-31"],
    "retention_pct": ["5"],
    "retention_release_mode": ["full_at_final"],
    "advance_kind": ["none"],
    "advance_value": [""],
    "advance_recovery_method": ["percent_of_gross"],
    "advance_recovery_value": ["10"],
    "ld_rate_kind": ["none"],
    "ld_rate_value": [""],
    "ld_cap_kind": ["none"],
    "ld_cap_value": [""],
    "ld_cap_basis": ["original"],
    "rounding_rule": ["line_half_up_2"],
    "defects_liability_months": ["12"],
    "payment_due_days": ["28"],
    "rerate_mode": ["no_adjustment"],
    "rerate_qty_threshold_pct": [""],
    "rerate_value_threshold_pct": [""],
}


class CountrySettingTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form):
        form = dict(form)
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def get(self, path):
        status, _, payload, _ = self.app.handle("GET", path)
        return status, payload.decode("utf-8")

    def test_home_country_required_no_default_and_source_links(self):
        status, home = self.get("/")
        self.assertEqual(status, 200)
        m = re.search(r"<input name='country'[^>]*>", home)
        self.assertIsNotNone(m, "no country field on home")
        self.assertIn("required", m.group(0))
        self.assertNotIn("value=", m.group(0))
        self.assertRegex(home, r"(البلد|Country)[^<]{0,30}\*")
        # Source URL next to the rule choice, on the choice screen itself.
        self.assertIn("documents1.worldbank.org", home)
        self.assertIn("acquisition.gov/far/52.232-5", home)
        self.assertIn("acquisition.gov/far/52.232-27", home)

    def test_blank_spaces_missing_country_refused_named_nothing_created(self):
        for label, form in (
            ("blank", dict(FORM, country=[""])),
            ("spaces", dict(FORM, country=["   "])),
            ("missing", {k: v for k, v in FORM.items() if k != "country"}),
        ):
            with self.subTest(label=label):
                status, _, payload, _ = self.post("/contracts", form)
                self.assertEqual(status, 400, payload.decode())
                text = payload.decode("utf-8")
                self.assertIn("country is required", text)
                self.assertIn("البلد", text)
        self.assertEqual(self.store.list_contracts(), [])

    def test_explicit_country_stored_shown_and_correctable(self):
        status, _, payload, headers = self.post("/contracts", FORM)
        self.assertEqual(status, 303, payload.decode())
        cid = int(headers["Location"].rsplit("/", 1)[1])
        self.assertEqual(self.store.get_contract(cid)["country"], "بلد-170-صريح COUNTRY170")
        _, page = self.get(f"/contracts/{cid}")
        self.assertIn("COUNTRY170", page)
        _, settings = self.get(f"/contracts/{cid}/settings")
        self.assertRegex(settings, r"name='country'[^>]*value='[^']*COUNTRY170")
        self.assertIn("documents1.worldbank.org", settings)
        # Blank correction refused named; stored value unchanged.
        status, _, payload, _ = self.post(f"/contracts/{cid}/settings", dict(FORM, country=["  "]))
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("country is required", payload.decode("utf-8"))
        self.assertEqual(self.store.get_contract(cid)["country"], "بلد-170-صريح COUNTRY170")
        # Real correction stored and shown.
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/settings", dict(FORM, country=["بلد-170-مصحح CORRECTED170"])
        )
        self.assertEqual(status, 200, payload.decode())
        self.assertEqual(self.store.get_contract(cid)["country"], "بلد-170-مصحح CORRECTED170")
        _, page = self.get(f"/contracts/{cid}")
        self.assertIn("CORRECTED170", page)

    def test_legacy_db_gains_empty_country_then_correctable(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "old.sqlite"
            conn = sqlite3.connect(db)
            conn.execute(
                "CREATE TABLE contracts (id INTEGER PRIMARY KEY,"
                " name TEXT NOT NULL, owner TEXT NOT NULL DEFAULT '',"
                " consultant TEXT NOT NULL DEFAULT '',"
                " project TEXT NOT NULL DEFAULT '',"
                " completion_date TEXT NOT NULL DEFAULT '',"
                " currency TEXT NOT NULL,"
                " rule_set TEXT NOT NULL, contract_amount TEXT NOT NULL,"
                " retention_pct TEXT NOT NULL,"
                " retention_release_mode TEXT NOT NULL,"
                " advance_kind TEXT NOT NULL, advance_value TEXT,"
                " advance_recovery_method TEXT NOT NULL,"
                " advance_recovery_value TEXT, ld_rate_kind TEXT NOT NULL,"
                " ld_rate_value TEXT, ld_cap_kind TEXT NOT NULL,"
                " ld_cap_value TEXT, ld_cap_basis TEXT NOT NULL,"
                " rounding_rule TEXT NOT NULL)"
            )
            conn.execute(
                "INSERT INTO contracts (name, currency, rule_set,"
                " contract_amount, retention_pct, retention_release_mode,"
                " advance_kind, advance_recovery_method, ld_rate_kind,"
                " ld_cap_kind, ld_cap_basis, rounding_rule) VALUES"
                " ('قديم','EGP','other','1000','5','full_at_final','none',"
                " 'manual','none','none','original','line_half_up_2')"
            )
            conn.commit()
            conn.close()
            store = Store(str(db))
            try:
                contract = store.get_contract(1)
                self.assertEqual(contract["country"], "")
                app = App(store)
                status, _, payload, _ = app.handle("GET", "/contracts/1/settings")
                self.assertEqual(status, 200)
                self.assertIn("name='country'", payload.decode("utf-8"))
            finally:
                store.close()


if __name__ == "__main__":
    unittest.main()

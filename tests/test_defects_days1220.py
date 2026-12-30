"""Defects liability period in exact PCC days (SPD GCC 38.1).

The PCC template states the period as a number of days, so a signed
period of 540 days must be entered and used exactly, never converted
through whole months by the program. Hand figure: completion
certificate 2027-04-09 + 540 days = 2028-09-30 (2028 is a leap year).
Legacy contracts recorded in whole months keep that recorded value
untouched; the program never converts it to days for the engineer.
"""

import sqlite3
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from claimward.store import Store
from claimward.web import App
from tests.test_country170 import FORM
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class DefectsDays1220Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def get(self, path):
        status, _, payload, _ = self.app.handle("GET", path)
        return status, payload.decode("utf-8")

    def test_days_field_on_screen_with_pcc_source(self):
        status, home = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("name='defects_liability_days'", home)
        self.assertIn("PCC", home)
        self.assertIn("38.1", home)
        self.assertIn("documents1.worldbank.org", home)

    def test_exact_days_stored_shown_and_correctable(self):
        form = dict(FORM, defects_liability_months=[""], defects_liability_days=["540"])
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        cid = int(headers["Location"].rsplit("/", 1)[1])
        contract = self.store.get_contract(cid)
        self.assertEqual(contract["defects_liability_days"], "540")
        self.assertIsNone(contract["defects_liability_months"])
        _, page = self.get(f"/contracts/{cid}")
        self.assertIn("540", page)
        self.assertIn("defects liability period 540 days", page)
        _, settings = self.get(f"/contracts/{cid}/settings")
        self.assertIn("name='defects_liability_days'", settings)
        self.assertIn("value='540'", settings)
        # Correction on the same screen: 540 -> 365 exact days.
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/settings",
            dict(FORM, defects_liability_months=[""], defects_liability_days=["365"]),
        )
        self.assertEqual(status, 200, payload.decode())
        self.assertEqual(self.store.get_contract(cid)["defects_liability_days"], "365")

    def test_months_contract_can_switch_to_exact_days(self):
        status, _, payload, headers = self.post("/contracts", FORM)
        self.assertEqual(status, 303, payload.decode())
        cid = int(headers["Location"].rsplit("/", 1)[1])
        self.assertEqual(self.store.get_contract(cid)["defects_liability_months"], "12")
        self.assertIsNone(self.store.get_contract(cid)["defects_liability_days"])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/settings",
            dict(FORM, defects_liability_months=[""], defects_liability_days=["365"]),
        )
        self.assertEqual(status, 200, payload.decode())
        contract = self.store.get_contract(cid)
        self.assertEqual(contract["defects_liability_days"], "365")
        self.assertIsNone(contract["defects_liability_months"])

    def test_both_or_neither_or_absurd_refused_named_nothing_saved(self):
        cases = (
            ("both", dict(FORM, defects_liability_days=["540"]), "defects_liability_days"),
            (
                "neither",
                dict(FORM, defects_liability_months=[""], defects_liability_days=[""]),
                "defects_liability_days",
            ),
            (
                "negative",
                dict(FORM, defects_liability_months=[""], defects_liability_days=["-1"]),
                "defects_liability_days",
            ),
            (
                "fraction",
                dict(FORM, defects_liability_months=[""], defects_liability_days=["1.5"]),
                "whole",
            ),
            (
                "absurd",
                dict(FORM, defects_liability_months=[""], defects_liability_days=["99999"]),
                "defects_liability_days",
            ),
        )
        for label, form, needle in cases:
            with self.subTest(label=label):
                status, _, payload, _ = self.post("/contracts", form)
                self.assertEqual(status, 400, payload.decode())
                self.assertIn(needle, payload.decode("utf-8"))
        self.assertEqual(self.store.list_contracts(), [])

    def test_exact_days_drive_defects_end_date(self):
        form = dict(
            CONTRACT_FORM,
            retention_release_mode=["half_at_completion"],
            defects_liability_months=[""],
            defects_liability_days=["540"],
        )
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
        self.assertEqual(status, 303, payload.decode())
        ids = {i["code"]: i["id"] for i in self.store.list_items(cid)}
        claim = {
            "period_from": ["2027-02-01"],
            "period_to": ["28/02/2027"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{ids['A']}": ["100"],
            f"current_{ids['B']}": ["200"],
            f"current_{ids['C']}": ["50"],
        }
        status, _, payload, headers = self.post(f"/contracts/{cid}/claims", claim)
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-03-01"]})
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", {"certificate_date": ["2027-03-05"]})
        self.assertEqual(status, 303, payload.decode())
        final = dict(
            claim,
            period_from=["2027-03-01"],
            period_to=["31/03/2027"],
            is_final=["yes"],
            completion_certificate_date=["2027-04-09"],
            **{f"current_{ids[c]}": ["0"] for c in "ABC"},
        )
        status, _, payload, headers = self.post(f"/contracts/{cid}/claims", final)
        self.assertEqual(status, 303, payload.decode())
        final_id = int(headers["Location"].rsplit("/", 1)[1])
        self.post(f"/claims/{final_id}/submit", {"submitted_date": ["2027-04-10"]})
        status, _, payload, _ = self.post(f"/claims/{final_id}/certify", {"certificate_date": ["2027-04-15"]})
        self.assertEqual(status, 303, payload.decode())
        row = self.store.portfolio("2028-09-01")["contracts"][0]
        self.assertEqual(row["retention_held"], Decimal("7500.00"))
        # 2027-04-09 + 540 exact days, not 18 calendar months.
        self.assertEqual(row["defects_end_date"], "2028-09-30")
        self.assertEqual(row["next_action_date"], "2028-09-30")
        self.assertEqual(row["defects_days_left"], 29)
        _, defects_page = self.get(f"/contracts/{cid}/defects")
        self.assertIn("2028-09-30", defects_page)

    def test_legacy_db_gains_empty_days_months_untouched(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "old.sqlite"
            store = Store(str(db))
            app = App(store)
            form = dict(FORM, csrf_token=[app.csrf_token])
            status, _, payload, headers = app.handle("POST", "/contracts", form, None)
            self.assertEqual(status, 303, payload.decode())
            cid = int(headers["Location"].rsplit("/", 1)[1])
            store.close()
            conn = sqlite3.connect(db)
            conn.execute("ALTER TABLE contracts DROP COLUMN defects_liability_days")
            conn.execute("PRAGMA user_version = 6")
            conn.commit()
            conn.close()
            reopened = Store(str(db))
            try:
                contract = reopened.get_contract(cid)
                self.assertEqual(contract["defects_liability_months"], "12")
                self.assertIsNone(contract["defects_liability_days"])
            finally:
                reopened.close()


if __name__ == "__main__":
    unittest.main()

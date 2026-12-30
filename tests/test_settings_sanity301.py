"""Contract-settings sanity bounds.

payment_due_days=999999 and ld_rate_value=1e-999 were accepted silently.
Absurd settings are refused by name with nothing created/saved; the
boundary values and an explicit zero still work, and a refused settings
correction leaves the stored contract untouched (correctable on screen).
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_country170 import FORM


class SettingsSanity301Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form):
        form = dict(form)
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def test_absurd_settings_refused_named_nothing_created(self):
        cases = (
            ("due days huge", {"payment_due_days": ["999999"]}, "payment_due_days"),
            ("due days over bound", {"payment_due_days": ["3651"]}, "payment_due_days"),
            ("defects months huge", {"defects_liability_months": ["99999"]}, "defects_liability_months"),
            # Exponent form is refused by the plain-number guard,
            # naming the entered value; nothing is recorded.
            ("ld amount tiny", {"ld_rate_kind": ["amount_per_day"], "ld_rate_value": ["1e-999"]}, "1e-999"),
            ("ld percent tiny", {"ld_rate_kind": ["percent_per_day"], "ld_rate_value": ["1e-999"]}, "1e-999"),
            ("ld percent over 100", {"ld_rate_kind": ["percent_per_day"], "ld_rate_value": ["101"]}, "ld_rate_value"),
            ("ld cap percent over 100", {"ld_cap_kind": ["percent"], "ld_cap_value": ["101"]}, "ld_cap_value"),
            ("recovery percent over 100", {"advance_recovery_value": ["101"]}, "advance_recovery_value"),
        )
        for label, overrides, field in cases:
            with self.subTest(label=label):
                status, _, payload, _ = self.post("/contracts", dict(FORM, **overrides))
                self.assertEqual(status, 400, payload.decode())
                self.assertIn(field, payload.decode("utf-8"))
        self.assertEqual(self.store.list_contracts(), [])

    def test_boundary_and_explicit_zero_accepted(self):
        status, _, payload, headers = self.post(
            "/contracts",
            dict(
                FORM,
                payment_due_days=["3650"],
                defects_liability_months=["600"],
                ld_rate_kind=["amount_per_day"],
                ld_rate_value=["0"],
                ld_cap_kind=["percent"],
                ld_cap_value=["100"],
                advance_recovery_value=["100"],
            ),
        )
        self.assertEqual(status, 303, payload.decode())
        cid = int(headers["Location"].rsplit("/", 1)[1])
        contract = self.store.get_contract(cid)
        self.assertEqual(contract["payment_due_days"], "3650")
        self.assertEqual(contract["defects_liability_months"], "600")
        # Smallest effective LD amounts still work.
        status, _, payload, _ = self.post(
            "/contracts", dict(FORM, name=["عقد 301 ب"], ld_rate_kind=["amount_per_day"], ld_rate_value=["0.01"])
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(
            "/contracts", dict(FORM, name=["عقد 301 ج"], ld_rate_kind=["percent_per_day"], ld_rate_value=["0.0001"])
        )
        self.assertEqual(status, 303, payload.decode())

    def test_refused_correction_leaves_stored_settings(self):
        status, _, payload, headers = self.post("/contracts", FORM)
        self.assertEqual(status, 303, payload.decode())
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(f"/contracts/{cid}/settings", dict(FORM, payment_due_days=["999999"]))
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("payment_due_days", payload.decode("utf-8"))
        self.assertEqual(self.store.get_contract(cid)["payment_due_days"], "28")


if __name__ == "__main__":
    unittest.main()

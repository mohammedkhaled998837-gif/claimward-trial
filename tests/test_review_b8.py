"""Defects-period end date and the retention-release label.

_add_months returned the 28th for any certificate day below 28,
so the defects-period end was stated false and retention release was
refused past the true end. The
retention-release pack/list/CSV also titled itself a final claim.
"""

import unittest

from claimward.store import Store
from claimward.web import App, _add_months
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class AddMonthsTest(unittest.TestCase):
    def test_keeps_day_when_target_month_has_it(self):
        self.assertEqual(_add_months("2027-04-09", 12), "2028-04-09")
        self.assertEqual(_add_months("2027-06-15", 12), "2028-06-15")
        self.assertEqual(_add_months("2027-01-01", 1), "2027-02-01")
        self.assertEqual(_add_months("2027-12-27", 2), "2028-02-27")

    def test_clamps_only_when_target_month_lacks_day(self):
        self.assertEqual(_add_months("2027-01-31", 1), "2027-02-28")
        self.assertEqual(_add_months("2028-01-31", 1), "2028-02-29")
        self.assertEqual(_add_months("2027-03-31", 1), "2027-04-30")
        self.assertEqual(_add_months("2028-02-29", 12), "2029-02-28")


class RetentionReleaseGateTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        # Browser forms now carry the recorded submission/certificate
        # dates; the test client fills them like the screen does.
        # Chronology guard (dates209): submitted on/after the claim
        # period start, certificate on/after submitted -- so fill from
        # this claim's own period, never a hardcoded date.
        if path.endswith(("/submit", "/certify")):
            claim = self.store.get_claim(int(path.split("/")[2]))
            period_to = claim["period_to"] if claim else "2027-02-01"
            if path.endswith("/submit"):
                form.setdefault("submitted_date", [period_to])
            else:
                submitted = (claim.get("submitted_date") or "") if claim else ""
                form.setdefault("certificate_date", [max(period_to, submitted)])
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def get(self, path):
        status, _, payload, _ = self.app.handle("GET", path, {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def setup_contract(self):
        form = dict(CONTRACT_FORM, retention_release_mode=["half_at_completion"])
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        contract_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ_CSV)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{contract_id}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303, payload.decode())
        return contract_id

    def claim_form(self, contract_id, current, period, **extra):
        ids = {i["code"]: i["id"] for i in self.store.list_items(contract_id)}
        form = {
            "period_from": [period[0]],
            "period_to": [period[1]],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
        }
        for code, qty in current.items():
            form[f"current_{ids[code]}"] = [str(qty)]
        form.update(extra)
        return form

    def create_claim(self, contract_id, current, period, **extra):
        status, _, payload, headers = self.post(
            f"/contracts/{contract_id}/claims", self.claim_form(contract_id, current, period, **extra)
        )
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1])

    def certify(self, claim_id):
        status, _, payload, _ = self.post(f"/claims/{claim_id}/submit", {"confirm_no_work": ["1"]})
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify")
        self.assertEqual(status, 303, payload.decode())

    def certified_final(self, contract_id):
        final = self.create_claim(
            contract_id,
            {"A": 100, "B": 200, "C": 50},
            ("2027-03-01", "2027-03-31"),
            is_final=["yes"],
            completion_certificate_date=["2027-04-09"],
            delay_days=["0"],
        )
        self.certify(final)
        return final

    def test_release_gate_true_end_date(self):
        contract_id = self.setup_contract()
        self.certified_final(contract_id)
        # Day before the true end (2028-04-09): refused, true date named.
        for start in ("2028-04-08", "2028-04-09"):
            status, _, payload, _ = self.post(
                f"/contracts/{contract_id}/claims",
                self.claim_form(contract_id, {}, (start, "2028-04-30"), is_final=["retention_release"]),
            )
            self.assertEqual(status, 400, payload.decode())
            self.assertIn("2028-04-09", payload.decode())
            self.assertNotIn("2028-04-28", payload.decode())
        self.assertEqual(len(self.store.list_claims(contract_id)), 1)
        # Day after the true end: allowed.
        release = self.create_claim(contract_id, {}, ("2028-04-10", "2028-04-30"), is_final=["retention_release"])
        self.certify(release)
        _, snapshot = self.store.last_certified(contract_id)
        self.assertEqual(str(snapshot["summary"]["retention_held_cum"]), "0.00")

    def test_release_titled_retention_release_not_final(self):
        contract_id = self.setup_contract()
        self.certified_final(contract_id)
        release = self.create_claim(contract_id, {}, ("2028-04-10", "2028-04-30"), is_final=["retention_release"])
        self.certify(release)
        pack = self.get(f"/claims/{release}")
        self.assertRegex(pack, r"<h1>Payment claim \d+ \(retention-release\)")
        self.assertIn("retention-release", pack)
        self.assertNotIn("final", pack.split("</h1>")[0])
        self.assertNotIn("(final)", pack.split("</h1>")[0])
        listing = self.get(f"/contracts/{contract_id}")
        # Anchor on the release claim's own link: the payment-allocation
        # form earlier on the page also says "Claim N", so splitting
        # on the bare claim label slices across the final claim's link.
        number = self.store.get_claim(release)["number"]
        self.assertIn(f"<a href='/claims/{release}'>Claim {number} (retention release)</a>", listing)
        csv_text = self.get(f"/claims/{release}/export.csv")
        self.assertIn("claim_kind,retention_release", csv_text)
        self.assertNotIn("claim_kind,final", csv_text)


if __name__ == "__main__":
    unittest.main()

"""Payment certificate register: claimed vs certified by claim.

Hand figures (retention 5%, advance recovery 10% of gross):
Claim 1 A40 gross 40,000, claimed net 34,000; consultant deduction
5,000 after submission, certified net 29,000; variance -5,000,
-14.7059% of claimed. Claim 2 B40 gross 20,000, claimed and
certified net 17,000, variance 0. Claim 3 C10 claimed net 17,000,
submitted and pending certification. Claim 4 draft, not submitted.
Certified totals: claimed 51,000, certified 46,000, variance -5,000.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class CertificatesTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})
        self.assertEqual(status, 303, payload.decode())
        self.ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    def make_claim(self, period_from, period_to, code, qty):
        status, _, payload, headers = self.post(
            f"/contracts/{self.cid}/claims",
            {
                "period_from": [period_from],
                "period_to": [period_to],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
                "delay_days": ["0"],
                **{f"current_{item_id}": ["0"] for item_id in self.ids.values()},
                f"current_{self.ids[code]}": [qty],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1])

    def build(self):
        claim1 = self.make_claim("2026-11-01", "2026-11-30", "A", "40")
        self.post(f"/claims/{claim1}/submit", {"submitted_date": ["2026-11-30"]})
        status, _, payload, _ = self.post(
            f"/claims/{claim1}/deductions",
            {"reason": ["cube results pending"], "amount_deducted": ["5000"]},
        )
        self.assertEqual(status, 303, payload.decode())
        self.post(f"/claims/{claim1}/certify", {"certificate_date": ["2026-12-10"]})
        claim2 = self.make_claim("2026-12-01", "2026-12-31", "B", "40")
        self.post(f"/claims/{claim2}/submit", {"submitted_date": ["2026-12-31"]})
        self.post(f"/claims/{claim2}/certify", {"certificate_date": ["2027-01-10"]})
        claim3 = self.make_claim("2027-01-01", "2027-01-31", "C", "10")
        self.post(f"/claims/{claim3}/submit", {"submitted_date": ["2027-01-31"]})
        self.make_claim("2027-02-01", "2027-02-28", "A", "40")

    def test_register_screen_and_csv(self):
        self.build()
        register = self.store.certificate_register(self.cid)
        rows = {r["claim_number"]: r for r in register["rows"]}
        self.assertEqual(rows[1]["claimed_net"], D("34000.00"))
        self.assertEqual(rows[1]["certified_net"], D("29000.00"))
        self.assertEqual(rows[1]["variance"], D("-5000.00"))
        self.assertEqual(rows[1]["variance_pct"], D("-14.7059"))
        self.assertEqual(rows[1]["certificate_date"], "2026-12-10")
        self.assertEqual(rows[2]["variance"], D("0.00"))
        self.assertEqual(rows[2]["variance_pct"], D("0.0000"))
        self.assertEqual(rows[3]["state"], "pending_certification")
        self.assertEqual(rows[3]["claimed_net"], D("17000.00"))
        self.assertIsNone(rows[3]["certified_net"])
        self.assertIsNone(rows[3]["variance"])
        self.assertEqual(rows[4]["state"], "not_submitted")
        self.assertIsNone(rows[4]["claimed_net"])
        totals = register["totals"]
        self.assertEqual(totals["certified_claims"], 2)
        self.assertEqual(totals["claimed_net"], D("51000.00"))
        self.assertEqual(totals["certified_net"], D("46000.00"))
        self.assertEqual(totals["variance"], D("-5000.00"))
        self.assertEqual(totals["pending_claimed_net"], D("17000.00"))

        status, _, payload, _ = self.get(f"/contracts/{self.cid}/certificates")
        self.assertEqual(status, 200, payload.decode())
        text = payload.decode()
        for needle in (
            "Payment certificate register",
            "34,000.00",
            "29,000.00",
            "-5,000.00",
            "-14.7059",
            "51,000.00",
            "46,000.00",
            "pending certification",
            "not submitted",
        ):
            self.assertIn(needle, text)

        status, _, payload, _ = self.get(f"/contracts/{self.cid}/certificates.csv")
        self.assertEqual(status, 200, payload.decode())
        lines = payload.decode().strip().splitlines()
        self.assertEqual(len(lines), 5)
        self.assertIn("claim_number", lines[0])
        self.assertIn("-5000.00", lines[1])
        self.assertIn("pending_certification", lines[3])
        self.assertIn("not_submitted", lines[4])

    def test_returned_claim_named_outside_pending(self):
        # B20 claimed net 8,500, submitted then returned for
        # correction: preserved as submitted, but it is not awaiting
        # certification, so pending stays 0 and nothing double-counts
        # when a reworked version is submitted.
        claim = self.make_claim("2026-12-01", "2026-12-31", "B", "20")
        self.post(f"/claims/{claim}/submit", {"submitted_date": ["2026-12-31"]})
        status, _, payload, _ = self.post(
            f"/claims/{claim}/return",
            {"return_date": ["2027-01-05"], "return_reason": ["fix sheets"]},
        )
        self.assertEqual(status, 303, payload.decode())
        register = self.store.certificate_register(self.cid)
        row = register["rows"][0]
        self.assertEqual(row["state"], "returned")
        self.assertEqual(row["claimed_net"], D("8500.00"))
        self.assertEqual(register["totals"]["pending_claims"], 0)
        self.assertEqual(register["totals"]["pending_claimed_net"], D("0"))
        self.assertEqual(register["totals"]["returned"], 1)

    def test_unknown_contract_named(self):
        status, _, payload, _ = self.get("/contracts/999999/certificates")
        self.assertEqual(status, 404, payload.decode())
        self.assertIn("contract not found", payload.decode())


if __name__ == "__main__":
    unittest.main()

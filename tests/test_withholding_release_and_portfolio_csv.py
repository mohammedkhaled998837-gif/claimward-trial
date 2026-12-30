"""Withholding release-date order and portfolio
CSV formula cells.

Hand calculation: claim 1 (period 2027-02, certificate 2027-03-10)
withholds 3,000; a release dated before that certificate cannot have
released money that was not yet held, so it is refused by name and the
withholding stays held.  A release dated the certificate day itself
is in order.  Portfolio CSV text cells starting with a spreadsheet
formula character (-, =, +, @) are neutralised with a leading quote,
exactly like the claim CSV.
"""

import csv
import io
import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class WithholdingReleaseAndPortfolioCsvTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        form = dict(CONTRACT_FORM)
        form["name"] = ["=2+5 contract"]
        form["owner"] = ["-2+3"]
        form["engineer"] = ["+engineer"]
        form["consultant"] = ["@consultant"]
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})
        self.ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def submitted_claim(self, current_a, period_from, period_to, submitted):
        form = {
            "period_from": [period_from],
            "period_to": [period_to],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{self.ids['A']}": [str(current_a)],
            f"current_{self.ids['B']}": ["0"],
            f"current_{self.ids['C']}": ["0"],
        }
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(f"/claims/{claim_id}/submit", {"submitted_date": [submitted]})
        self.assertEqual(status, 303, payload.decode())
        return claim_id

    def test_release_date_before_withholding_certificate_refused_named(self):
        claim1 = self.submitted_claim(20, "2027-02-01", "2027-02-28", "2027-03-03")
        status, _, payload, _ = self.post(
            f"/claims/{claim1}/withholdings",
            {
                "amount": ["3000"],
                "obligation_kind": ["gcc44_7"],
                "reason": ["ES obligation not performed"],
                "release_condition": ["obligation performed and inspected"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        wid = self.store.list_withholdings(self.cid)[0]["id"]
        status, _, payload, _ = self.post(f"/claims/{claim1}/certify", {"certificate_date": ["2027-03-10"]})
        self.assertEqual(status, 303, payload.decode())

        claim2 = self.submitted_claim(10, "2027-03-01", "2027-03-31", "2027-04-03")
        for bad_date in ("2020-01-01", "2027-03-09"):
            status, _, payload, _ = self.post(
                f"/claims/{claim2}/withholdings/{wid}/release",
                {"release_note": ["performed; ref ES-1148"], "release_date": [bad_date]},
            )
            text = payload.decode()
            self.assertEqual(status, 400, text)
            self.assertIn(bad_date, text)
            self.assertIn("2027-03-10", text)
            row = self.store.list_withholdings(self.cid)[0]
            self.assertEqual(row["status"], "held")
            self.assertEqual(row["release_date"], "")
        # The certificate day itself is in order and releases once.
        status, _, payload, _ = self.post(
            f"/claims/{claim2}/withholdings/{wid}/release",
            {"release_note": ["performed; ref ES-1148"], "release_date": ["2027-03-10"]},
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.list_withholdings(self.cid)[0]["status"], "released")

    def test_portfolio_csv_formula_cells_neutralised(self):
        status, _, payload, _ = self.app.handle("GET", "/portfolio.csv?as_of=2027-05-15", {}, None)
        self.assertEqual(status, 200, payload.decode())
        rows = list(csv.reader(io.StringIO(payload.decode("utf-8"))))
        contract_row = next(r for r in rows if r and "2+5 contract" in r[0])
        self.assertEqual(contract_row[0], "'=2+5 contract")
        self.assertEqual(contract_row[2], "'-2+3")
        self.assertEqual(contract_row[4], "'+engineer")
        self.assertEqual(contract_row[5], "'@consultant")
        for row in rows:
            for cell in row:
                self.assertFalse(
                    cell[:1] in ("=", "+", "-", "@") and not cell[1:2].isdigit(),
                    f"raw formula cell {cell!r} in {row!r}",
                )


if __name__ == "__main__":
    unittest.main()

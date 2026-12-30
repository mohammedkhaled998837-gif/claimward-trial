"""GCC 44.7-44.9 withholding: held from one certificate, released in a
later one when the named obligation is performed.

Hand calculation (contract form: retention 5%, advance 10% of 300,000
recovered at 10% of gross; BOQ A = 1,000/m3):
claim 1: A current 20 -> gross 20,000; retention 1,000; advance
recovery 2,000; withholding 3,000 (GCC 44.7) -> net 14,000, held 3,000.
claim 2: A current 10 -> gross 10,000; retention 500; advance recovery
1,000; withholding released +3,000 -> net 11,500, held 0.
Net paid cumulative 25,500 = 30,000 - 1,500 - 3,000 - 3,000 + 3,000.
"""

import csv
import io
import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class Withholding447Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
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

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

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

    def certify(self, claim_id, date):
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", {"certificate_date": [date]})
        self.assertEqual(status, 303, payload.decode())

    def csv_rows(self, claim_id):
        status, _, payload, _ = self.get(f"/claims/{claim_id}/export.csv")
        self.assertEqual(status, 200)
        text = payload.decode("utf-8-sig")
        return text, list(csv.reader(io.StringIO(text)))

    def summary_value(self, rows, key):
        for row in rows:
            if row and row[0] == key:
                return D(row[1])
        self.fail(f"CSV has no {key} row")

    def test_withheld_then_released_hand_calculation(self):
        claim1 = self.submitted_claim(20, "2027-02-01", "2027-02-28", "2027-03-03")
        # Nothing is preselected or defaulted: kind, reason and the
        # release condition are all required, named together.
        status, _, payload, _ = self.post(
            f"/claims/{claim1}/withholdings", {"amount": ["3000"], "reason": [""], "release_condition": [""]}
        )
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("obligation", text)
        self.assertIn("release condition", text)
        self.assertEqual(self.store.list_withholdings(self.cid), [])
        # "Other" must be named; a blank/zero amount is not a withholding.
        for form in (
            {
                "amount": ["3000"],
                "obligation_kind": ["other"],
                "obligation_name": [""],
                "reason": ["r"],
                "release_condition": ["c"],
            },
            {
                "amount": ["0"],
                "obligation_kind": ["gcc44_7"],
                "reason": ["r"],
                "release_condition": ["c"],
            },
            {
                "amount": [""],
                "obligation_kind": ["gcc44_7"],
                "reason": ["r"],
                "release_condition": ["c"],
            },
        ):
            status, _, payload, _ = self.post(f"/claims/{claim1}/withholdings", form)
            self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.list_withholdings(self.cid), [])

        form = {
            "amount": ["3000"],
            "obligation_kind": ["gcc44_7"],
            "reason": ["ES obligation: dust suppression not performed"],
            "release_condition": ["dust suppression performed and inspected"],
        }
        status, _, payload, _ = self.post(f"/claims/{claim1}/withholdings", form)
        self.assertEqual(status, 303, payload.decode())
        # The same withholding twice would hold the money twice.
        status, _, payload, _ = self.post(f"/claims/{claim1}/withholdings", form)
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(len(self.store.list_withholdings(self.cid)), 1)
        wid = self.store.list_withholdings(self.cid)[0]["id"]

        self.certify(claim1, "2027-03-10")
        text, rows = self.csv_rows(claim1)
        self.assertEqual(self.summary_value(rows, "net_current"), D("14000"))
        self.assertEqual(self.summary_value(rows, "withholding_withheld"), D("3000"))
        self.assertEqual(self.summary_value(rows, "withholding_held_cum"), D("3000"))
        self.assertIn("44.7", text)
        self.assertIn("dust suppression performed and inspected", text)
        status, _, payload, _ = self.get(f"/claims/{claim1}")
        page = payload.decode()
        self.assertIn("44.7", page)
        self.assertIn("dust suppression not performed", page)
        self.assertIn("3,000", page)
        # Certified: the withholding cannot be withdrawn away; the way
        # back is a release in a later claim.
        status, _, payload, _ = self.post(f"/claims/{claim1}/withholdings/{wid}/withdraw")
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.list_withholdings(self.cid)[0]["status"], "held")

        claim2 = self.submitted_claim(10, "2027-03-01", "2027-03-31", "2027-04-03")
        # Release needs the named act and its recorded date.
        status, _, payload, _ = self.post(f"/claims/{claim2}/withholdings/{wid}/release", {"release_note": [""]})
        self.assertEqual(status, 400, payload.decode())
        release = {
            "release_note": ["dust suppression performed; inspection ref ES-1041"],
            "release_date": ["2027-03-25"],
        }
        status, _, payload, _ = self.post(f"/claims/{claim2}/withholdings/{wid}/release", release)
        self.assertEqual(status, 303, payload.decode())
        # Releasing twice would pay the held money twice.
        status, _, payload, _ = self.post(f"/claims/{claim2}/withholdings/{wid}/release", release)
        self.assertEqual(status, 400, payload.decode())
        # Undo before certification returns it to held, then release again.
        status, _, payload, _ = self.post(f"/claims/{claim2}/withholdings/{wid}/undo-release")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.list_withholdings(self.cid)[0]["status"], "held")
        status, _, payload, _ = self.post(f"/claims/{claim2}/withholdings/{wid}/release", release)
        self.assertEqual(status, 303, payload.decode())

        self.certify(claim2, "2027-04-10")
        text, rows = self.csv_rows(claim2)
        self.assertEqual(self.summary_value(rows, "net_current"), D("11500"))
        self.assertEqual(self.summary_value(rows, "withholding_released"), D("3000"))
        self.assertEqual(self.summary_value(rows, "withholding_held_cum"), D("0"))
        self.assertEqual(self.summary_value(rows, "net_paid_cum"), D("25500"))
        self.assertIn("ES-1041", text)
        # After certification the release cannot be undone on screen.
        status, _, payload, _ = self.post(f"/claims/{claim2}/withholdings/{wid}/undo-release")
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.list_withholdings(self.cid)[0]["status"], "released")

    def test_withdraw_before_certification_and_named_other(self):
        claim1 = self.submitted_claim(20, "2027-02-01", "2027-02-28", "2027-03-03")
        status, _, payload, _ = self.post(
            f"/claims/{claim1}/withholdings",
            {
                "amount": ["2000"],
                "obligation_kind": ["other"],
                "obligation_name": ["permit renewal undertaking"],
                "reason": ["permit expired"],
                "release_condition": ["renewed permit filed"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        wid = self.store.list_withholdings(self.cid)[0]["id"]
        status, _, payload, _ = self.get(f"/claims/{claim1}")
        self.assertIn("permit renewal undertaking", payload.decode())
        status, _, payload, _ = self.post(f"/claims/{claim1}/withholdings/{wid}/withdraw")
        self.assertEqual(status, 303, payload.decode())
        self.certify(claim1, "2027-03-10")
        _, rows = self.csv_rows(claim1)
        # 20,000 - 1,000 retention - 2,000 advance; nothing withheld.
        self.assertEqual(self.summary_value(rows, "net_current"), D("17000"))
        self.assertEqual(self.summary_value(rows, "withholding_held_cum"), D("0"))

    def test_readme_cites_gcc_44_7_to_44_9(self):
        with open("docs/rules-and-their-sources.md", encoding="utf-8") as handle:
            readme = handle.read()
        for clause in ("44.7", "44.8", "44.9"):
            self.assertIn(clause, readme)


if __name__ == "__main__":
    unittest.main()

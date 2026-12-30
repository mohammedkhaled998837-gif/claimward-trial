"""Negative main-claim net naming.

claim 8 net -4794.42 showed only
"NET PAYABLE -4,794.42" with no word naming it overpaid / owed
back, while the subcontractor side names Overpaid. The claim
page and CSV export must name a negative net as overpaid /
amount owed back with the exact positive amount, totals
unchanged; a positive claim must not carry the wording.

Hand numbers: one item at 564.05, retention 5%, advance
recovery 10% of gross. Claim 1 current qty 20: gross 11281.00,
retention 564.05, advance 1128.10, net 9588.85. Claim 2
correction current qty -10: gross -5640.50, retention withheld
-282.03, advance recovery -564.05, net -4794.42 exactly
(-5640.50 + 282.03 + 564.05), net paid cum 4794.43.
"""

import json
import unittest
from decimal import Decimal

from claimward.domain import from_jsonable
from claimward.store import Store
from claimward.web import App
from tests.test_hand_calculation import CONTRACT_FORM

D = Decimal


class OverpaidNamingTest(unittest.TestCase):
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

    def make_claim(self, cid, item_id, period, current, extra=None, confirm_negative_net=False):
        form = {
            "period_from": [period[0]],
            "period_to": [period[1]],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{item_id}": [str(current)],
        }
        form.update(extra or {})
        status, _, payload, headers = self.post(f"/contracts/{cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/claims/{claim_id}/submit", {"submitted_date": [period[1]], "confirm_no_work": ["1"]}
        )
        self.assertEqual(status, 303, payload.decode())
        certify_form = {"certificate_date": [period[1]]}
        if confirm_negative_net:
            # Explicit screen confirmation for the negative net
            # only where hand numbers say so.
            certify_form["confirm_negative_net"] = ["1"]
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", certify_form)
        self.assertEqual(status, 303, payload.decode())
        return claim_id

    def summary(self, claim_id):
        snap = from_jsonable(json.loads(self.store.get_claim(claim_id)["certified_snapshot_json"]))
        return snap["summary"]

    def test_negative_net_named_overpaid_owed_back_page_and_export(self):
        status, _, payload, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303, payload.decode())
        cid = int(headers["Location"].rsplit("/", 1)[1])
        boq = b"code,description,unit,qty,rate\nA,Work,m2,100,564.05\n"
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", boq)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
        self.assertEqual(status, 303, payload.decode())
        item_id = self.store.list_items(cid)[0]["id"]

        claim1 = self.make_claim(cid, item_id, ("2027-01-01", "2027-01-31"), 20)
        self.assertEqual(D(self.summary(claim1)["net_current"]), D("9588.85"))
        status, page1 = self.get(f"/claims/{claim1}")
        self.assertEqual(status, 200)
        self.assertNotIn("amount owed back", page1)
        status, csv1 = self.get(f"/claims/{claim1}/export.csv")
        self.assertEqual(status, 200)
        self.assertNotIn("overpaid_amount_owed_back", csv1)
        self.assertIn("net_current,9588.85", csv1)

        claim2 = self.make_claim(
            cid,
            item_id,
            ("2027-02-01", "2027-02-28"),
            -10,
            extra={"correction_reason": ["Quantity double-counted in claim 1; corrected"]},
            confirm_negative_net=True,
        )
        s2 = self.summary(claim2)
        self.assertEqual(D(s2["gross_current"]), D("-5640.50"))
        self.assertEqual(D(s2["retention_withheld"]), D("-282.03"))
        self.assertEqual(D(s2["advance_recovery"]), D("-564.05"))
        self.assertEqual(D(s2["net_current"]), D("-4794.42"))
        self.assertEqual(D(s2["net_paid_cum"]), D("4794.43"))

        for path in (f"/claims/{claim2}", f"/claims/{claim2}/certified", f"/claims/{claim2}/print"):
            status, page = self.get(path)
            self.assertEqual(status, 200, path)
            self.assertIn("NET PAYABLE THIS CLAIM", page)
            self.assertIn("-4,794.42", page)
            self.assertIn("Overpaid — amount owed back", page, path)
            self.assertIn("Overpaid — amount owed back</td>", page, path)
            self.assertIn("4,794.42", page, path)

        for path in (f"/claims/{claim2}/export.csv", f"/claims/{claim2}/certified.csv"):
            status, csv_text = self.get(path)
            self.assertEqual(status, 200, path)
            self.assertIn("net_current,-4794.42", csv_text, path)
            self.assertIn("overpaid_amount_owed_back,4794.42", csv_text, path)
            self.assertIn("gross_current,-5640.50", csv_text, path)
            self.assertIn("net_paid_cum,4794.43", csv_text, path)


if __name__ == "__main__":
    unittest.main()

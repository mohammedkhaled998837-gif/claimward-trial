"""Item 7: a zero retention withheld line states why it is zero.

Hand figures: BOQ A 100x1000. Interim claim 100 -> gross 100,000,
retention 5% = 5,000 held. Final claim, half-at-completion mode:
no new retention is withheld (0.00) and half the held 2,500 is
released; the printed 0.00 must carry that reason beside it.
Under rule_set 'other' the same zero is explained by the rule the
user chose in the contract settings, never by an imposed regime
rule, and the new-contract form preselects no regime, retention
percentage, or release mode.
"""

import re
import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

BOQ = b"code,description,unit,qty,rate\nA,Excavation,m3,100,1000\n"


class ZeroRetentionReasonTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def make_final_claim(self, rule_set):
        form = dict(CONTRACT_FORM)
        form["name"] = [f"عقد {rule_set}"]
        form["rule_set"] = [rule_set]
        form["retention_release_mode"] = ["half_at_completion"]
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
        self.assertEqual(status, 303, payload.decode())
        item_id = self.store.list_items(cid)[0]["id"]
        interim = {
            "period_from": ["2027-02-01"],
            "period_to": ["2027-02-28"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{item_id}": ["100"],
        }
        status, _, payload, headers = self.post(f"/contracts/{cid}/claims", interim)
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-03-01"]})
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", {"certificate_date": ["2027-03-05"]})
        self.assertEqual(status, 303, payload.decode())
        final = {
            "period_from": ["2027-03-01"],
            "period_to": ["2027-03-31"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["yes"],
            "completion_certificate_date": ["2027-04-09"],
            f"current_{item_id}": ["0"],
        }
        status, _, payload, headers = self.post(f"/contracts/{cid}/claims", final)
        self.assertEqual(status, 303, payload.decode())
        final_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.app.handle("GET", f"/claims/{final_id}/print", {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def withheld_row(self, page):
        match = re.search(r"Retention withheld .*?</tr>", page, re.S)
        self.assertIsNotNone(match, page)
        return match.group(0)

    def test_final_zero_retention_states_reason(self):
        page = self.make_final_claim("World Bank SPD Small Works (Dec 2019)")
        row = self.withheld_row(page)
        self.assertIn("0.00", row)
        self.assertIn(
            "zero because this is the final claim and the contract release rule releases half at completion",
            row,
        )
        self.assertIn("zero because this is the final claim", row)
        self.assertIn("nothing new is withheld", row)

    def test_other_regime_zero_uses_user_chosen_rule(self):
        page = self.make_final_claim("other")
        row = self.withheld_row(page)
        self.assertIn("0.00", row)
        self.assertIn("contract regime &#x27;other&#x27;", row)
        self.assertIn("your chosen rule from the contract settings", row)
        self.assertIn("your chosen rule", row)
        self.assertNotIn("GCC", row)

    def test_new_contract_form_preselects_no_retention_rule(self):
        status, _, payload, _ = self.app.handle("GET", "/", {}, None)
        self.assertEqual(status, 200)
        page = payload.decode()
        pct = re.search(r"<input name='retention_pct'[^>]*>", page)
        self.assertIsNotNone(pct)
        self.assertNotIn("value=", pct.group(0))
        for name in ("rule_set", "retention_release_mode"):
            select = re.search(rf"<select name='{name}'[^>]*>(.*?)</select>", page, re.S)
            self.assertIsNotNone(select, name)
            self.assertNotIn("selected", select.group(1), name)


if __name__ == "__main__":
    unittest.main()

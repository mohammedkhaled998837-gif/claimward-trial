"""Sub-claim printed lines sum to net; penalty is per claim month.

Hand calculation: 40 x 2,700 = 108,000.00 measured/certified gross.
Retention 5% = 5,400.00; advance recovery 10% = 10,800.00;
tax withholding 1% = 1,080.00; delay penalty written on this claim
3,000.00. Net = 108,000 - 5,400 - 10,800 - 1,080 - 3,000 = 87,720.00.
The next month starts with penalty zero. An old draft whose subcontract
carried a fixed 3,000 penalty warns with that amount and deducts nothing
until the owner writes it on the claim or leaves zero. An old certified
claim keeps its frozen net to the piastre.
"""

import csv
import io
import re
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from claimward.store import Store
from claimward.web import App
from tests.test_hand_calculation import CONTRACT_FORM

BOQ = b"code,description,unit,qty,rate\n03.02,Plaster,m2,2400,185.35\n"


def money(text):
    return Decimal(text.replace(",", ""))


class SubClaimLinesPenalty4096Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def ok(self, path, form=None, files=None):
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def get(self, path):
        status, _, payload, _ = self.app.handle("GET", path)
        return status, payload.decode("utf-8")

    def build(self, subcontract_penalty="3000"):
        headers = self.ok("/contracts", CONTRACT_FORM)
        cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", BOQ)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [preview]})
        item_id = self.store.list_items(cid)[0]["id"]
        headers = self.ok(
            f"/contracts/{cid}/claims",
            {
                "period_from": ["2027-01-01"],
                "period_to": ["2027-01-31"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
                f"current_{item_id}": ["600"],
            },
        )
        main_claim = int(headers["Location"].rsplit("/", 1)[1])
        self.ok(f"/claims/{main_claim}/submit", {"submitted_date": ["2027-01-31"], "confirm_no_work": ["1"]})
        self.ok(f"/claims/{main_claim}/certify", {"certificate_date": ["2027-01-31"]})
        headers = self.ok(
            f"/contracts/{cid}/subcontractors",
            {
                "code": ["SUB-4096"],
                "name_ar": ["باطن"],
                "name_en": ["SUB-4096"],
                "scope_ar": ["نطاق"],
                "scope_en": ["scope"],
                "currency": ["EGP"],
                "due_rule": ["after_certification"],
                "due_days": ["14"],
                "retention_pct": ["5"],
                "retention_release": ["as written"],
                "advance_amount": ["50000"],
                "advance_recovery_pct": ["10"],
                "rounding_rule": ["line_half_up_2"],
                "interest_basis": ["Not agreed - show days late only"],
                "delay_damages": ["per claim month"],
                "tax_withholding": ["1%"],
                "stated_price": ["500000"],
                "completion_date": ["2027-03-31"],
                "defects_end_date": ["2028-03-31"],
                "negative_net_rule": ["carry_forward_excess"],
                "tax_pct": ["1"],
                "delay_damages_amount": [subcontract_penalty],
            },
        )
        sub_id = int(headers["Location"].rsplit("/", 1)[1])
        self.ok(
            f"/subcontractors/{sub_id}/items",
            {
                "code": ["S-01"],
                "description_ar": ["بند"],
                "description_en": ["S-01"],
                "unit": ["m3"],
                "contract_qty": ["100"],
                "rate": ["2700"],
                "main_item_code": ["03.02"],
            },
        )
        return sub_id

    def claim(self, sub_id, period_from, period_to, qty, penalty=None):
        headers = self.ok(
            f"/subcontractors/{sub_id}/claims",
            {"period_from": [period_from], "period_to": [period_to]},
        )
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        item_id = self.store.list_sub_items(sub_id)[0]["id"]
        form = {f"qty_{item_id}": [qty], f"sheet_{item_id}": ["sheet-1"]}
        if penalty is not None:
            form["delay_damages_amount"] = [penalty]
        self.ok(f"/subclaims/{claim_id}/quantities", form)
        return claim_id

    def page_rows(self, claim_id):
        status, text = self.get(f"/subclaims/{claim_id}")
        self.assertEqual(status, 200, text)
        rows = {}
        for label, amount in re.findall(r"<tr><td>([^<]+)</td><td class='num'>([\d,.-]+)</td></tr>", text):
            rows[label] = money(amount)
        return text, rows

    def assert_lines_sum_to_net(self, rows):
        def find(part):
            matches = [v for k, v in rows.items() if part in k]
            self.assertEqual(len(matches), 1, rows)
            return matches[0]

        certified = find("Certified gross")
        net = find("Net payable")
        total = (
            certified
            - find("Retention")
            - find("Advance recovery")
            - find("Back-charges")
            - find("Tax withholding")
            - find("Delay damages")
            - find("Carried forward previous")
            - find("Overpayment offset")
        )
        self.assertEqual(total, net, rows)
        return net

    def test_printed_lines_sum_to_net_and_penalty_month_only(self):
        sub_id = self.build()
        claim_id = self.claim(sub_id, "2027-01-01", "2027-01-31", "40", penalty="3000")
        _, rows = self.page_rows(claim_id)
        self.assertEqual(self.assert_lines_sum_to_net(rows), Decimal("87720.00"))
        # Certify; statement CSV lines sum to the same net.
        self.ok(f"/subclaims/{claim_id}/submit", {})
        self.ok(
            f"/subclaims/{claim_id}/certify",
            {"certified_date": ["2027-02-05"], "certifier": ["Engineer"]},
        )
        status, text = self.get(f"/subclaims/{claim_id}/statement.csv")
        self.assertEqual(status, 200, text)
        keys = {
            "certified_gross",
            "retention_withheld",
            "advance_recovery",
            "back_charges",
            "tax_withholding",
            "delay_damages",
            "carried_forward_prev",
            "overpayment_offset",
            "net_payable",
        }
        csv_rows = {r[0]: Decimal(r[1]) for r in csv.reader(io.StringIO(text)) if len(r) == 2 and r[0] in keys}
        self.assertEqual(csv_rows["tax_withholding"], Decimal("1080.00"))
        self.assertEqual(csv_rows["delay_damages"], Decimal("3000"))
        self.assertEqual(
            csv_rows["certified_gross"]
            - csv_rows["retention_withheld"]
            - csv_rows["advance_recovery"]
            - csv_rows["back_charges"]
            - csv_rows["tax_withholding"]
            - csv_rows["delay_damages"]
            - csv_rows["carried_forward_prev"]
            - csv_rows["overpayment_offset"],
            csv_rows["net_payable"],
        )
        self.assertEqual(csv_rows["net_payable"], Decimal("87720.00"))
        # Next month: penalty starts at zero, nothing deducted again.
        claim2 = self.claim(sub_id, "2027-02-01", "2027-02-28", "0")
        text2, rows2 = self.page_rows(claim2)
        self.assertIn("name='delay_damages_amount' value='0", text2)
        self.assertEqual(self.assert_lines_sum_to_net(rows2), Decimal("0.00"))

    def test_old_certified_unchanged_and_old_draft_warns(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "old.db")
            self.store.close()
            self.store = Store(path)
            self.app = App(self.store)
            sub_id = self.build()
            certified = self.claim(sub_id, "2027-01-01", "2027-01-31", "40", penalty="3000")
            self.ok(f"/subclaims/{certified}/submit", {})
            self.ok(
                f"/subclaims/{certified}/certify",
                {"certified_date": ["2027-02-05"], "certifier": ["Engineer"]},
            )
            draft = self.claim(sub_id, "2027-02-01", "2027-02-28", "10")
            # Simulate the old file: fixed penalty on the subcontract,
            # no per-claim columns, schema version before this change.
            conn = self.store.conn
            conn.execute("UPDATE subcontracts SET delay_damages_amount='3000'")
            cols = {r[1] for r in conn.execute("PRAGMA table_info(sub_claims)")}
            for col in ("delay_damages_amount", "legacy_delay_damages_amount"):
                if col in cols:
                    conn.execute(f"ALTER TABLE sub_claims DROP COLUMN {col}")
            conn.execute("PRAGMA user_version = 182")
            conn.commit()
            self.store.close()
            self.store = Store(path)
            self.app = App(self.store)
            # Certified keeps frozen net exactly.
            _, rows = self.page_rows(certified)
            self.assertEqual(self.assert_lines_sum_to_net(rows), Decimal("87720.00"))
            # Draft: warning names old 3,000, nothing deducted silently:
            # 10 x 2,700 = 27,000; retention 1,350; advance 2,700;
            # tax 270; penalty 0 until written -> net 22,680.00.
            text, rows = self.page_rows(draft)
            self.assertIn("3,000.00", text)
            self.assertIn("legacy", text.lower())
            self.assertEqual(self.assert_lines_sum_to_net(rows), Decimal("22680.00"))
            # Owner leaves zero explicitly: warning clears, net unchanged.
            item_id = self.store.list_sub_items(sub_id)[0]["id"]
            self.ok(
                f"/subclaims/{draft}/quantities",
                {f"qty_{item_id}": ["10"], f"sheet_{item_id}": ["s"], "delay_damages_amount": ["0"]},
            )
            text, rows = self.page_rows(draft)
            self.assertNotIn("legacy", text.lower())
            self.assertEqual(self.assert_lines_sum_to_net(rows), Decimal("22680.00"))


if __name__ == "__main__":
    unittest.main()

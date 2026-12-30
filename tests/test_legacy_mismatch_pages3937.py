"""Legacy rate-parts mismatch must not lock the contract with a 500.

Hand case (2026-12-30 02:19): a certified snapshot without
``rate_parts`` prints cumulative 90.00 for item X, but the approved
chain rebuilds 20.02 @ 1.25 = 25.03.  Every page opens with a
warning naming the item and both numbers; only calculating,
submitting or certifying a claim containing X is refused by name.
After the printed number is corrected, everything works again.
"""

import json
import re
from decimal import Decimal

from tests.review_blockers_base import ReviewBlockerBase

D = Decimal
BOQ = "code,description,unit,qty,rate\nX,بند Item,m,100,1.25\n"


class LegacyMismatchPages3937Test(ReviewBlockerBase):
    def get(self, path):
        return self.app.handle("GET", path)

    def setup_legacy(self, cum_amount="90.00"):
        """Real certified claim, then strip rate_parts (pre-update
        snapshot) and print the given cumulative amount."""
        contract_id = self.create_contract(contract_amount=["125"])
        self.import_boq(contract_id, BOQ.encode())
        claim_id = self.create_claim(contract_id, {"X": "20.02"}, ("2027-01-01", "2027-01-31"))
        self.certify(claim_id)
        claim = self.store.get_claim(claim_id)
        snapshot = json.loads(claim["certified_snapshot_json"])
        for line in snapshot["lines"]:
            line.pop("rate_parts", None)
            line.pop("prev_rate_parts", None)
        self.store.conn.execute(
            "UPDATE claims SET certified_snapshot_json=? WHERE id=?", (json.dumps(snapshot), claim_id)
        )
        self.store.conn.commit()
        if cum_amount != "25.03":
            self.set_certified_amount(claim_id, cum_amount)
        return contract_id, claim_id

    def set_certified_amount(self, claim_id, amount):
        claim = self.store.get_claim(claim_id)
        snapshot = json.loads(claim["certified_snapshot_json"])
        snapshot["lines"][0]["cum_amount"] = {"__decimal__": amount}
        snapshot["lines"][0]["current_amount"] = {"__decimal__": amount}
        for key in ("gross_cum", "gross_current"):
            if key in snapshot["summary"]:
                snapshot["summary"][key] = {"__decimal__": amount}
        self.store.conn.execute(
            "UPDATE claims SET certified_snapshot_json=? WHERE id=?", (json.dumps(snapshot), claim_id)
        )
        self.store.conn.commit()

    def test_pages_open_with_warning_submit_refused_then_fixed(self):
        contract_id, legacy_claim = self.setup_legacy()
        status, _, payload, _ = self.get(f"/contracts/{contract_id}")
        self.assertEqual(status, 200, payload.decode())
        page = payload.decode()
        for needle in ("X", "90.00", "25.03"):
            self.assertIn(needle, page)
        self.assertTrue("صحّح" in page or "correct" in page.lower(), page)
        # Every page linked from the contract page opens.
        hrefs = sorted(set(re.findall(r"href='(/[^']*)'", page)))
        self.assertGreater(len(hrefs), 10)
        for href in hrefs:
            status, _, payload, _ = self.get(href)
            self.assertEqual(status, 200, f"{href}: {payload.decode()[:300]}")
        # New-claim page opens with the same warning.
        status, _, payload, _ = self.get(f"/contracts/{contract_id}/claims/new")
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("90.00", payload.decode())
        self.assertIn("25.03", payload.decode())
        # A draft can be created and viewed; submitting it is refused
        # by name, not with a 500, and nothing is submitted.
        claim_id = self.create_claim(contract_id, {"X": "10.01"}, ("2027-02-01", "2027-02-28"))
        status, _, payload, _ = self.get(f"/claims/{claim_id}")
        self.assertEqual(status, 200, payload.decode())
        status, _, payload, _ = self.submit(claim_id)
        self.assertNotEqual(status, 500, payload.decode())
        self.assertNotEqual(status, 303, payload.decode())
        text = payload.decode()
        for needle in ("X", "90.00", "25.03"):
            self.assertIn(needle, text)
        self.assertEqual(self.store.get_claim(claim_id)["status"], "draft")
        # Correct the printed certified number: all works again.
        self.set_certified_amount(legacy_claim, "25.03")
        status, _, payload, _ = self.submit(claim_id)
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify")
        self.assertEqual(status, 303, payload.decode())

    def test_certify_refused_by_name_not_500(self):
        contract_id, legacy_claim = self.setup_legacy(cum_amount="25.03")
        claim_id = self.create_claim(contract_id, {"X": "10.01"}, ("2027-02-01", "2027-02-28"))
        status, _, payload, _ = self.submit(claim_id)
        self.assertEqual(status, 303, payload.decode())
        self.set_certified_amount(legacy_claim, "90.00")
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify")
        self.assertNotEqual(status, 500, payload.decode())
        self.assertNotEqual(status, 303, payload.decode())
        text = payload.decode()
        for needle in ("X", "90.00", "25.03"):
            self.assertIn(needle, text)
        self.assertEqual(self.store.get_claim(claim_id)["status"], "submitted")
        self.set_certified_amount(legacy_claim, "25.03")
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify")
        self.assertEqual(status, 303, payload.decode())

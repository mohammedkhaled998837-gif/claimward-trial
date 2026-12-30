"""Defect check / search register (SPD GCC 36.1).

Hand figures: CH-1469 check notification 2027-02-01, outcome
defect found. CH-1469B search instruction 2027-02-03, outcome
no defect 2027-02-10. CH-1469C search instruction 2027-02-05,
no outcome yet. Standing totals: checks 3, defect found 1,
no defect 1, awaiting outcome 1.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class DefectChecks1469Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    def create(self, **over):
        form = {
            "reference": ["CH-1469"],
            "kind": ["check_notification"],
            "check_date": ["2027-02-01"],
            "work_description": ["raft concrete cover checked, honeycombing found"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/defect-checks", form)

    def outcome(self, check_id, **over):
        form = {"outcome": ["defect_found"], "outcome_date": ["2027-02-01"]}
        form.update(over)
        return self.post(f"/defect-checks/{check_id}/outcome", form)

    def build(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference=["CH-1469B"],
                kind=["search_instruction"],
                check_date=["2027-02-03"],
                work_description=["uncover and test column C4 reinforcement"],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["CH-1469C"],
                kind=["search_instruction"],
                check_date=["2027-02-05"],
                work_description=["search for defect in slab soffit"],
            )[0],
            303,
        )
        rows = self.store.list_defect_checks(self.cid)
        self.assertEqual([r["reference"] for r in rows], ["CH-1469", "CH-1469B", "CH-1469C"])
        self.assertEqual(self.outcome(rows[0]["id"])[0], 303)
        self.assertEqual(
            self.outcome(rows[1]["id"], outcome=["no_defect"], outcome_date=["2027-02-10"])[0],
            303,
        )
        return rows

    def test_hand_figures_and_page(self):
        self.build()
        totals = self.store.defect_check_totals(self.cid)
        self.assertEqual(
            totals,
            {"standing": 3, "defect_found": 1, "no_defect": 1, "awaiting_outcome": 1},
        )
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/defect-checks")
        self.assertEqual(status, 200)
        text = payload.decode()
        for needle in ("CH-1469", "CH-1469B", "CH-1469C", "GCC 36.1", "awaiting"):
            self.assertIn(needle, text)

    def test_duplicate_identity_variant_refused(self):
        self.build()
        status, _, payload, _ = self.create(reference=["ch-1469\u2060"])
        self.assertEqual(status, 400)
        self.assertIn("nothing stored", payload.decode())
        self.assertEqual(len(self.store.list_defect_checks(self.cid)), 3)

    def test_blank_kind_and_bad_dates_refused(self):
        status, _, payload, _ = self.create(kind=[""])
        self.assertEqual(status, 400)
        self.assertIn("kind", payload.decode())
        self.assertEqual(self.store.list_defect_checks(self.cid), [])
        self.assertEqual(self.create()[0], 303)
        row = self.store.list_defect_checks(self.cid)[0]
        status, _, payload, _ = self.outcome(row["id"], outcome_date=["2027-01-31"])
        self.assertEqual(status, 400)
        self.assertIn("before", payload.decode())
        self.assertIsNone(self.store.get_defect_check(row["id"])["outcome"])

    def test_second_outcome_withdraw_cancel_restore(self):
        rows = self.build()
        first = rows[0]["id"]
        status, _, payload, _ = self.outcome(first, outcome=["no_defect"], outcome_date=["2027-02-02"])
        self.assertEqual(status, 400)
        self.assertIn("withdraw", payload.decode())
        status, _, _, _ = self.post(f"/defect-checks/{first}/withdraw-outcome", {"reason": ["recorded in error"]})
        self.assertEqual(status, 303)
        self.assertIsNone(self.store.get_defect_check(first)["outcome"])
        self.assertEqual(self.store.defect_check_totals(self.cid)["awaiting_outcome"], 2)
        self.assertEqual(self.outcome(first)[0], 303)
        status, _, _, _ = self.post(f"/defect-checks/{first}/cancel", {"reason": ["duplicate of notice"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.store.defect_check_totals(self.cid)["standing"], 2)
        status, _, _, _ = self.post(f"/defect-checks/{first}/restore", {"reason": ["not a duplicate"]})
        self.assertEqual(status, 303)
        totals = self.store.defect_check_totals(self.cid)
        self.assertEqual(totals, {"standing": 3, "defect_found": 1, "no_defect": 1, "awaiting_outcome": 1})
        history = self.store.get_defect_check(first)["history"]
        self.assertIn("recorded in error", history)
        self.assertIn("duplicate of notice", history)


if __name__ == "__main__":
    unittest.main()

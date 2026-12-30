"""Insurance conditions compliance register (SPD GCC 13.4).

Hand figures: IC-1 contractor complied; IC-2 employer complied;
IC-3 contractor not_yet; IC-4 employer non_compliance; IC-5
contractor complied. Standing 5, employer 2, contractor 3,
complied 3, not yet 1, non-compliance 1. Cancel IC-4: standing
4, employer 1, non-compliance 0; restore back. Correct IC-3 to
complied: complied 4, not yet 0, history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class InsuranceConditions2304Test(unittest.TestCase):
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
            "reference": ["IC-1"],
            "policy": ["CAR policy 7781"],
            "condition_text": ["notify insurer within 7 days of any incident"],
            "party": ["contractor"],
            "compliance_state": ["complied"],
            "state_date": ["2027-02-10"],
            "evidence": ["notification letter N-12 filed"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/insurance-conditions", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.create(reference="IC-2", party="employer")[0], 303)
        self.assertEqual(self.create(reference="IC-3", compliance_state="not_yet", state_date="", evidence="")[0], 303)
        self.assertEqual(
            self.create(
                reference="IC-4",
                party="employer",
                compliance_state="non_compliance",
                evidence="premium instalment unpaid at due date",
            )[0],
            303,
        )
        self.assertEqual(self.create(reference="IC-5")[0], 303)

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/insurance-conditions")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        totals = self.store.insurance_conditions_totals(self.cid)
        self.assertEqual(
            (
                totals["standing"],
                totals["employer"],
                totals["contractor"],
                totals["complied"],
                totals["not_yet"],
                totals["non_compliance"],
            ),
            (5, 2, 3, 3, 1, 1),
        )
        body = self.page()
        self.assertIn("GCC 13.4", body)
        self.assertIn("not yet checked", body)
        rows = {r["reference"]: r for r in self.store.list_insurance_conditions(self.cid)}
        status, *_ = self.post(f"/insurance-conditions/{rows['IC-4']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        totals = self.store.insurance_conditions_totals(self.cid)
        self.assertEqual((totals["standing"], totals["employer"], totals["non_compliance"]), (4, 1, 0))
        status, *_ = self.post(f"/insurance-conditions/{rows['IC-4']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/insurance-conditions/{rows['IC-3']['id']}/correct",
            {
                "compliance_state": ["complied"],
                "state_date": ["2027-03-05"],
                "evidence": ["site notice board photographed"],
                "reason": ["condition checked"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.insurance_conditions_totals(self.cid)
        self.assertEqual((totals["complied"], totals["not_yet"]), (4, 0))
        row = self.store.get_insurance_conditions(rows["IC-3"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "IC-9", "policy": ""},
            {"reference": "IC-9", "condition_text": ""},
            {"reference": "IC-9", "party": ""},
            {"reference": "IC-9", "party": "insurer"},
            {"reference": "IC-9", "compliance_state": ""},
            {"reference": "IC-9", "compliance_state": "assumed"},
            {"reference": "IC-9", "state_date": ""},
            {"reference": "IC-9", "state_date": "10/02/2027"},
            {"reference": "IC-9", "evidence": ""},
            {"reference": "IC-9", "compliance_state": "non_compliance", "evidence": ""},
            {"reference": " ic-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        status, _, payload, _ = self.create(
            reference="IC-9", compliance_state="not_yet", state_date="2027-02-10", evidence=""
        )
        self.assertEqual(status, 400, payload.decode())
        status, _, payload, _ = self.create(
            reference="IC-9", compliance_state="not_yet", state_date="", evidence="letter"
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.insurance_conditions_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/insurance-conditions",
            {"reference": ["IC-1"]},
            None,
        )
        self.assertEqual(status, 403)
        self.assertEqual(self.store.insurance_conditions_totals(self.cid)["standing"], 0)


if __name__ == "__main__":
    unittest.main()

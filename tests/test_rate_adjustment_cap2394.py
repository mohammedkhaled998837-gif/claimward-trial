"""Rate adjustment cap register (SPD GCC 41.1).

Hand figures: RA-1 1,000,000 -> 1,100,000 EGP = +10% within,
not_yet. RA-2 1,000,000 -> 1,150,000 EGP = exactly +15%
within, not_approved. RA-3 2,000,000 -> 2,400,000 EGP = +20%
over, approved before adjustment. RA-4 500,000 -> 600,000
USD = +20% over, not_yet. RA-5 800,000 -> 760,000 EGP = -5%
within, not_yet. Standing 5, within 3, over 2, approved 1,
not_approved 1, not_yet 3, over without approval 1. Cancel
RA-4: 4/3/1, not_yet 2, over without approval 0; restore
back. Correct RA-4 to approved: approved 2, not_yet 2, over
without approval 0, history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class RateAdjustmentCap2394Test(unittest.TestCase):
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
            "reference": ["RA-1"],
            "item": ["Concrete C30"],
            "adjustment_date": ["2027-03-01"],
            "initial_price": ["1000000"],
            "adjusted_price": ["1100000"],
            "currency": ["EGP"],
            "approval_state": ["not_yet"],
            "approval_reference": [""],
            "approval_date": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/rate-adjustment-cap", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="RA-2",
                item="Plaster",
                adjusted_price="1150000",
                approval_state="not_approved",
                approval_reference="Employer letter 7",
                approval_date="2027-03-05",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="RA-3",
                item="Steel",
                adjustment_date="2027-04-01",
                initial_price="2000000",
                adjusted_price="2400000",
                approval_state="approved",
                approval_reference="Employer approval 3",
                approval_date="2027-03-25",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="RA-4",
                item="Pumps",
                adjustment_date="2027-04-10",
                initial_price="500000",
                adjusted_price="600000",
                currency="USD",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="RA-5",
                item="Paint",
                adjustment_date="2027-05-01",
                initial_price="800000",
                adjusted_price="760000",
            )[0],
            303,
        )

    def totals(self):
        return self.store.rate_adjustment_cap_totals(self.cid)

    def test_totals_cancel_restore_correct(self):
        self.seed()
        totals = self.totals()
        self.assertEqual(
            (
                totals["standing"],
                totals["within_cap"],
                totals["over_cap"],
                totals["approved"],
                totals["not_approved"],
                totals["not_yet"],
                totals["over_without_approval"],
            ),
            (5, 3, 2, 1, 1, 3, 1),
        )
        rows = {r["reference"]: r for r in self.store.list_rate_adjustment_cap(self.cid)}
        status, _, payload, _ = self.post(
            f"/rate-adjustment-cap/{rows['RA-4']['id']}/cancel",
            {"reason": ["entered twice"]},
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual(
            (
                totals["standing"],
                totals["within_cap"],
                totals["over_cap"],
                totals["not_yet"],
                totals["over_without_approval"],
            ),
            (4, 3, 1, 2, 0),
        )
        status, _, payload, _ = self.post(
            f"/rate-adjustment-cap/{rows['RA-4']['id']}/restore",
            {"reason": ["not a duplicate after all"]},
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(
            f"/rate-adjustment-cap/{rows['RA-4']['id']}/correct",
            {
                "approval_state": ["approved"],
                "approval_reference": ["Employer approval 9"],
                "approval_date": ["2027-04-09"],
                "reason": ["prior approval found"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual(
            (totals["approved"], totals["not_yet"], totals["over_without_approval"]),
            (2, 2, 0),
        )
        row = self.store.get_rate_adjustment_cap(rows["RA-4"]["id"])
        self.assertIn("not_yet", row["history"])
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/rate-adjustment-cap")
        self.assertEqual(status, 200)
        self.assertIn("GCC 41.1", payload.decode())
        self.assertIn("15", payload.decode())

    def test_refusals_store_nothing(self):
        cases = [
            {"item": ""},
            {"approval_state": ""},
            {"approval_state": "maybe"},
            {"approval_reference": "Employer approval 1"},
            {"initial_price": "0"},
            {"initial_price": "-5"},
            {"adjusted_price": "abc"},
            {"currency": ""},
            {"adjustment_date": "01/03/2027"},
            {
                "approval_state": "approved",
                "approval_reference": "Employer approval 1",
                "approval_date": "2027-03-02",
            },
            {"approval_state": "approved", "approval_reference": "", "approval_date": "2027-02-01"},
            {"approval_state": "not_approved", "approval_reference": "Letter 1", "approval_date": ""},
        ]
        for over in cases:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.totals()["standing"], 0)
        self.assertEqual(self.create()[0], 303)
        status, _, payload, _ = self.create(reference=" ra-1 ")
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.totals()["standing"], 1)

    def test_no_token_refused(self):
        status, _, _, _ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/rate-adjustment-cap",
            {"reference": ["RA-9"]},
            None,
        )
        self.assertEqual(status, 403)
        self.assertEqual(self.totals()["standing"], 0)


if __name__ == "__main__":
    unittest.main()

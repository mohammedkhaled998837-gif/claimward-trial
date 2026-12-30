"""Completion certificate request register (SPD GCC 57.1).

Hand figures: CR-1 issued 9 days, CR-2 issued 0, CR-3 not_yet, CR-4 issued
20, CR-5 not_yet. Standing 5, issued 3, not yet 2. Cancel
CR-4: 4/2/2; restore back. Correct CR-3 to issued: 4/1,
history keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class CompletionRequests2341Test(unittest.TestCase):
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
            "reference": ["CR-1"],
            "scope": ["Whole of the Works"],
            "request_date": ["2027-03-01"],
            "decision_state": ["issued"],
            "certificate_reference": ["Completion Certificate 1"],
            "certificate_date": ["2027-03-10"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/completion-requests", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="CR-3",
                scope="Whole of the Works",
                request_date="2027-03-20",
                decision_state="not_yet",
                certificate_reference="",
                certificate_date="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="CR-2",
                request_date="2027-03-05",
                certificate_reference="Completion Certificate 2",
                certificate_date="2027-03-05",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="CR-5",
                scope="Whole of the Works",
                request_date="2027-04-15",
                decision_state="not_yet",
                certificate_reference="",
                certificate_date="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="CR-4",
                request_date="2027-04-01",
                certificate_reference="Completion Certificate 4",
                certificate_date="2027-04-21",
            )[0],
            303,
        )

    def totals(self):
        return self.store.completion_requests_totals(self.cid)

    def test_totals_cancel_restore_correct(self):
        self.seed()
        totals = self.totals()
        self.assertEqual(
            (totals["standing"], totals["issued"], totals["not_yet"]),
            (5, 3, 2),
        )
        rows = {r["reference"]: r for r in self.store.list_completion_requests(self.cid)}
        status, _, payload, _ = self.post(
            f"/completion-requests/{rows['CR-4']['id']}/cancel",
            {"reason": ["entered twice"]},
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual(
            (totals["standing"], totals["issued"], totals["not_yet"]),
            (4, 2, 2),
        )
        status, _, payload, _ = self.post(
            f"/completion-requests/{rows['CR-4']['id']}/restore",
            {"reason": ["not a duplicate after all"]},
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(
            f"/completion-requests/{rows['CR-3']['id']}/correct",
            {
                "decision_state": ["issued"],
                "certificate_reference": ["Completion Certificate 3"],
                "certificate_date": ["2027-05-02"],
                "reason": ["certificate issued"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual(
            (totals["standing"], totals["issued"], totals["not_yet"]),
            (5, 4, 1),
        )
        row = self.store.get_completion_requests(rows["CR-3"]["id"])
        self.assertIn("not_yet", row["history"])
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/completion-requests")
        self.assertEqual(status, 200)
        self.assertIn("GCC 57.1", payload.decode())
        self.assertIn("Certificate of Completion", payload.decode())

    def test_refusals_store_nothing(self):
        cases = [
            {"scope": ""},
            {"decision_state": ""},
            {"decision_state": "maybe"},
            {"certificate_reference": ""},
            {"certificate_date": ""},
            {"certificate_date": "2027-02-28"},
            {"decision_state": "not_yet"},
            {"request_date": "01/03/2027"},
        ]
        for over in cases:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.totals()["standing"], 0)
        self.assertEqual(self.create()[0], 303)
        status, _, payload, _ = self.create(reference=" cr-1 ")
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.totals()["standing"], 1)

    def test_no_token_refused(self):
        status, _, _, _ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/completion-requests",
            {"reference": ["CR-9"]},
            None,
        )
        self.assertEqual(status, 403)
        self.assertEqual(self.totals()["standing"], 0)


if __name__ == "__main__":
    unittest.main()

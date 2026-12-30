"""Quarry relocation and compensation register (Appendix B(d)(ii)).

Hand figures: QR-1 completed, QR-2 not_completed,
QR-3 not_completed, QR-4 completed, QR-5 not_completed.
Standing 5, completed 2, not_completed 3. Cancel QR-5:
4/2/2, restore back. Correct QR-3 to completed:
completed 3, not_completed 2, history keeps not_completed.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class QuarryRelocation2463Test(unittest.TestCase):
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
            "reference": ["QR-1"],
            "quarry": ["North quarry"],
            "reporting_period": ["2027-02"],
            "relocation_state": ["completed"],
            "details": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/quarry-relocation", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="QR-2",
                quarry="East quarry",
                relocation_state="not_completed",
                details="12 households moved, compensation for 3 plots pending",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="QR-3",
                quarry="South quarry",
                relocation_state="not_completed",
                details="valuations agreed, payments started",
            )[0],
            303,
        )
        self.assertEqual(self.create(reference="QR-4", quarry="West quarry")[0], 303)
        self.assertEqual(
            self.create(
                reference="QR-5",
                quarry="Hill quarry",
                relocation_state="not_completed",
                details="access road households surveyed",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/quarry-relocation")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.quarry_relocation_totals(self.cid)
        return (t["standing"], t["completed"], t["not_completed"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 2, 3))
        body = self.page()
        self.assertIn("Appendix B(d)(ii)", body)
        self.assertIn("relocation and compensation", body)
        rows = {r["reference"]: r for r in self.store.list_quarry_relocation(self.cid)}
        status, *_ = self.post(f"/quarry-relocation/{rows['QR-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 2, 2))
        status, *_ = self.post(f"/quarry-relocation/{rows['QR-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/quarry-relocation/{rows['QR-3']['id']}/correct",
            {
                "relocation_state": ["completed"],
                "details": [""],
                "reason": ["last payment made"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 3, 2))
        row = self.store.get_quarry_relocation(rows["QR-3"]["id"])
        self.assertIn("not_completed", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "QR-9", "quarry": ""},
            {"reference": "QR-9", "reporting_period": ""},
            {"reference": "QR-9", "relocation_state": ""},
            {"reference": "QR-9", "relocation_state": "assumed"},
            {"reference": "QR-9", "details": "all paid"},
            {
                "reference": "QR-9",
                "relocation_state": "not_completed",
                "details": "",
            },
            {"reference": " qr-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.quarry_relocation_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/quarry-relocation",
            {"reference": ["QR-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

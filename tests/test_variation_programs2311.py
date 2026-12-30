"""Variation in updated Program register (SPD GCC 42.1).

Hand figures: VP-1 included, VP-2 not_yet, VP-3 included,
VP-4 not_yet, VP-5 included. Standing 5, included 3, not yet 2.
Cancel VP-4: standing 4, included 3, not yet 1; restore back.
Correct VP-2 to included: included 4, not yet 1, history keeps
not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class VariationPrograms2311Test(unittest.TestCase):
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
            "reference": ["VP-1"],
            "variation": ["VO-01 extra drainage run"],
            "ordered_date": ["2027-03-01"],
            "inclusion_state": ["included"],
            "program_reference": ["Updated Program rev 4"],
            "program_date": ["2027-03-15"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/variation-programs", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="VP-2",
                variation="VO-02 deeper foundations",
                inclusion_state="not_yet",
                program_reference="",
                program_date="",
            )[0],
            303,
        )
        self.assertEqual(self.create(reference="VP-3", variation="VO-03 pump room")[0], 303)
        self.assertEqual(
            self.create(
                reference="VP-4",
                variation="VO-04 facade change",
                inclusion_state="not_yet",
                program_reference="",
                program_date="",
            )[0],
            303,
        )
        self.assertEqual(self.create(reference="VP-5", variation="VO-05 road widening")[0], 303)

    def totals(self):
        return self.store.variation_programs_totals(self.cid)

    def test_totals_cancel_restore_correct(self):
        self.seed()
        totals = self.totals()
        self.assertEqual(
            (totals["standing"], totals["included"], totals["not_yet"]),
            (5, 3, 2),
        )
        rows = {r["reference"]: r for r in self.store.list_variation_programs(self.cid)}
        status, _, payload, _ = self.post(
            f"/variation-programs/{rows['VP-4']['id']}/cancel",
            {"reason": ["entered twice"]},
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual(
            (totals["standing"], totals["included"], totals["not_yet"]),
            (4, 3, 1),
        )
        status, _, payload, _ = self.post(
            f"/variation-programs/{rows['VP-4']['id']}/restore",
            {"reason": ["not a duplicate after all"]},
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(
            f"/variation-programs/{rows['VP-2']['id']}/correct",
            {
                "inclusion_state": ["included"],
                "program_reference": ["Updated Program rev 5"],
                "program_date": ["2027-04-01"],
                "reason": ["included in rev 5"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual(
            (totals["standing"], totals["included"], totals["not_yet"]),
            (5, 4, 1),
        )
        row = self.store.get_variation_programs(rows["VP-2"]["id"])
        self.assertIn("not_yet", row["history"])
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/variation-programs")
        self.assertEqual(status, 200)
        self.assertIn("GCC 42.1", payload.decode())
        self.assertIn("updated Programs", payload.decode())

    def test_refusals_store_nothing(self):
        cases = [
            {"variation": ""},
            {"inclusion_state": ""},
            {"inclusion_state": "maybe"},
            {"program_reference": ""},
            {"program_date": ""},
            {"program_date": "2027-02-28"},
            {"inclusion_state": "not_yet"},
            {"ordered_date": "01/03/2027"},
        ]
        for over in cases:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.totals()["standing"], 0)
        self.assertEqual(self.create()[0], 303)
        status, _, payload, _ = self.create(reference=" vp-1 ")
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.totals()["standing"], 1)

    def test_no_token_refused(self):
        status, _, _, _ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/variation-programs",
            {"reference": ["VP-9"]},
            None,
        )
        self.assertEqual(status, 403)
        self.assertEqual(self.totals()["standing"], 0)


if __name__ == "__main__":
    unittest.main()

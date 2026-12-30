"""Sectional completion register (SPD GCC 2.2).

Hand figures: SC-1 intended 2027-03-31 completed 2027-03-31 on
time; SC-2 intended 2027-04-30 completed 2027-05-09 late 9 days;
SC-3 intended 2027-06-30 not yet; SC-4 intended 2027-02-28
completed 2027-02-20 on time; SC-5 intended 2027-08-31 not yet.
Totals standing 5, completed 3, not_yet 2, on_time 2, late 1,
late_days 9. Cancel SC-4 -> standing 4, completed 2, on_time 1;
restore -> back. Correct SC-3 to completed 2027-07-05 ->
completed 4, not_yet 1, late 2, late_days 14, history keeps
not yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class SectionalCompletion2260Test(unittest.TestCase):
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
            "reference": ["SC-1"],
            "section_name": ["Section A north wing"],
            "scope": ["north wing structure and finishes"],
            "pcc_reference": ["PCC sectional completion schedule as typed"],
            "intended_completion_date": ["2027-03-31"],
            "completion_state": ["completed"],
            "completion_date": ["2027-03-31"],
            "certificate_reference": ["section completion certificate 1"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/sectional-completion", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference=["SC-2"],
                section_name=["Section B south wing"],
                intended_completion_date=["2027-04-30"],
                completion_date=["2027-05-09"],
                certificate_reference=["section completion certificate 2"],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["SC-3"],
                section_name=["Section C plant room"],
                intended_completion_date=["2027-06-30"],
                completion_state=["not_yet"],
                completion_date=[""],
                certificate_reference=[""],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["SC-4"],
                section_name=["Section D external works"],
                intended_completion_date=["2027-02-28"],
                completion_date=["2027-02-20"],
                certificate_reference=["section completion certificate 4"],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["SC-5"],
                section_name=["Section E roof"],
                intended_completion_date=["2027-08-31"],
                completion_state=["not_yet"],
                completion_date=[""],
                certificate_reference=[""],
            )[0],
            303,
        )

    def test_hand_totals_cancel_restore_correct(self):
        self.seed()
        totals = self.store.sectional_completion_totals(self.cid)
        self.assertEqual(
            totals,
            {
                "standing": 5,
                "completed": 3,
                "not_yet": 2,
                "on_time": 2,
                "late": 1,
                "late_days": 9,
            },
        )
        rows = {r["reference"]: r for r in self.store.list_sectional_completion(self.cid)}
        status, _, payload, _ = self.post(
            f"/sectional-completion/{rows['SC-4']['id']}/cancel", {"reason": ["duplicate section"]}
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.sectional_completion_totals(self.cid)
        self.assertEqual((totals["standing"], totals["completed"], totals["on_time"]), (4, 2, 1))
        status, _, payload, _ = self.post(
            f"/sectional-completion/{rows['SC-4']['id']}/restore", {"reason": ["section stands"]}
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(
            f"/sectional-completion/{rows['SC-3']['id']}/correct",
            {
                "completion_state": ["completed"],
                "completion_date": ["2027-07-05"],
                "certificate_reference": ["section completion certificate 3"],
                "reason": ["section completed"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.sectional_completion_totals(self.cid)
        self.assertEqual(
            (totals["completed"], totals["not_yet"], totals["late"], totals["late_days"]),
            (4, 1, 2, 14),
        )
        row = self.store.get_sectional_completion(rows["SC-3"]["id"])
        self.assertIn("not yet completed", row["history"])
        page = self.get(f"/contracts/{self.cid}/sectional-completion")[2].decode()
        self.assertIn("GCC 2.2", page)
        self.assertIn("SC-2", page)
        self.assertIn("late by 9 days", page)

    def test_refusals_store_nothing(self):
        self.seed()
        bad = [
            {"reference": ["SC-6"], "section_name": ["whole Works"]},
            {"reference": ["SC-7"], "section_name": ["the whole of the Works"]},
            {"reference": [" sc-1 "]},
            {"reference": ["SC-8"], "completion_state": [""]},
            {"reference": ["SC-9"], "certificate_reference": [""]},
            {"reference": ["SC-10"], "completion_date": [""]},
            {
                "reference": ["SC-11"],
                "completion_state": ["not_yet"],
            },
            {"reference": ["SC-12"], "pcc_reference": [""]},
            {"reference": ["SC-13"], "intended_completion_date": ["31/03/2027"]},
            {"reference": ["SC-14"], "scope": [""]},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.sectional_completion_totals(self.cid)["standing"], 5)
        form = {"reference": ["SC-15"]}
        status, _, _, _ = self.app.handle("POST", f"/contracts/{self.cid}/sectional-completion", form, None)
        self.assertEqual(status, 403)
        self.assertEqual(self.store.sectional_completion_totals(self.cid)["standing"], 5)

    def test_archived_contract_refuses(self):
        self.seed()
        self.store.set_archived(self.cid, True, "contract closed")
        status, _, payload, _ = self.create(reference=["SC-20"])
        self.assertEqual(status, 400, payload.decode())
        rows = self.store.list_sectional_completion(self.cid)
        status, _, payload, _ = self.post(f"/sectional-completion/{rows[0]['id']}/cancel", {"reason": ["x"]})
        self.assertEqual(status, 400, payload.decode())
        status, _, payload, _ = self.post(
            f"/sectional-completion/{rows[0]['id']}/correct",
            {
                "completion_state": ["not_yet"],
                "completion_date": [""],
                "certificate_reference": [""],
                "reason": ["x"],
            },
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(len(self.store.list_sectional_completion(self.cid)), 5)


if __name__ == "__main__":
    unittest.main()

"""Worker accommodations metric register (Appendix B(f)).

Hand figures: WA-1 12 expats 48 locals inspected taken,
WA-2 8/36 inspected not_yet, WA-3 0/25 not_inspected none,
WA-4 5/30 inspected taken, WA-5 3/18 not_inspected not_yet.
Standing 5, expats 28, locals 157, housed 185, inspected 3,
not_inspected 2, taken 2, not_yet 2, none 1. Cancel WA-5:
4, expats 25, locals 139, housed 164, inspected 3, not 1,
taken 2, not_yet 1, none 1; restore back. Correct WA-3 to
2/27 inspected taken: expats 30, locals 159, housed 189,
inspected 4, not 1, taken 3, not_yet 2, none 0, history
keeps not_inspected.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class WorkerAccommodations2492Test(unittest.TestCase):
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
            "reference": ["WA-1"],
            "accommodation": ["Camp A block 1"],
            "reporting_period": ["2027-02"],
            "expats_housed": ["12"],
            "locals_housed": ["48"],
            "inspection_state": ["inspected"],
            "last_inspection_date": ["2027-02-10"],
            "inspection_highlights": ["sanitation and space comply; kitchen roster posted"],
            "actions_state": ["taken"],
            "actions_taken": ["added two showers and weekly cleaning roster"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/worker-accommodations", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="WA-2",
                accommodation="Camp A block 2",
                expats_housed="8",
                locals_housed="36",
                last_inspection_date="2027-02-11",
                inspection_highlights="space tight in two rooms; sanitation complies",
                actions_state="not_yet",
                actions_taken="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="WA-3",
                accommodation="Camp B",
                expats_housed="0",
                locals_housed="25",
                inspection_state="not_inspected",
                last_inspection_date="",
                inspection_highlights="",
                actions_state="none",
                actions_taken="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="WA-4",
                accommodation="Camp C",
                expats_housed="5",
                locals_housed="30",
                last_inspection_date="2027-02-12",
                inspection_highlights="water points comply; bedding replaced",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="WA-5",
                accommodation="Camp D",
                expats_housed="3",
                locals_housed="18",
                inspection_state="not_inspected",
                last_inspection_date="",
                inspection_highlights="",
                actions_state="not_yet",
                actions_taken="",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/worker-accommodations")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.worker_accommodations_totals(self.cid)
        return (
            t["standing"],
            t["expats_housed"],
            t["locals_housed"],
            t["housed"],
            t["inspected"],
            t["not_inspected"],
            t["actions_taken"],
            t["actions_not_yet"],
            t["actions_none"],
        )

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 28, 157, 185, 3, 2, 2, 2, 1))
        body = self.page()
        self.assertIn("Appendix B(f)", body)
        self.assertIn("worker accommodations", body)
        rows = {r["reference"]: r for r in self.store.list_worker_accommodations(self.cid)}
        status, *_ = self.post(f"/worker-accommodations/{rows['WA-5']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 25, 139, 164, 3, 1, 2, 1, 1))
        status, *_ = self.post(f"/worker-accommodations/{rows['WA-5']['id']}/restore", {"reason": ["entry stands"]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/worker-accommodations/{rows['WA-3']['id']}/correct",
            {
                "expats_housed": ["2"],
                "locals_housed": ["27"],
                "inspection_state": ["inspected"],
                "last_inspection_date": ["2027-02-20"],
                "inspection_highlights": ["sanitation complies; space measured"],
                "actions_state": ["taken"],
                "actions_taken": ["repaired two taps"],
                "reason": ["inspection done and counts recounted"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 30, 159, 189, 4, 1, 3, 2, 0))
        row = self.store.get_worker_accommodations(rows["WA-3"]["id"])
        self.assertIn("not_inspected", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "WA-9", "accommodation": ""},
            {"reference": "WA-9", "reporting_period": ""},
            {"reference": "WA-9", "expats_housed": "-1"},
            {"reference": "WA-9", "locals_housed": "1.5"},
            {"reference": "WA-9", "expats_housed": "1_0"},
            {"reference": "WA-9", "inspection_state": ""},
            {"reference": "WA-9", "inspection_state": "assumed"},
            {"reference": "WA-9", "last_inspection_date": "2027-02-30"},
            {"reference": "WA-9", "last_inspection_date": ""},
            {"reference": "WA-9", "inspection_highlights": ""},
            {
                "reference": "WA-9",
                "inspection_state": "not_inspected",
            },
            {"reference": "WA-9", "actions_state": ""},
            {"reference": "WA-9", "actions_state": "not_yet"},
            {"reference": "WA-9", "actions_taken": ""},
            {"reference": " wa-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.worker_accommodations_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/worker-accommodations",
            {"reference": ["WA-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

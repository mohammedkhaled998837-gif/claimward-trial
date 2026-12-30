"""Extension-of-time days and delay-event link (GCC 31/32).

Hand figures: original completion 2027-03-31. EOT-1 links delay
event EV-7, claimed 21, assessed 14, granted 10, new date
2027-04-10 (03-31 + 10). EOT-2 claimed 5, assessed 5, granted 5,
new 2027-04-15. Standing totals 26/19/15, revised 2027-04-15.
Cancelling EOT-2 leaves 21/14/10 and revised 2027-04-10.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Eot2947Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        form = dict(CONTRACT_FORM, completion_date=["2027-03-31"])
        status, _, payload, headers = self.post("/contracts", form)
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/claim-events",
            {"number": ["EV-7"], "event_start": ["2027-02-01"], "event_end": ["2027-02-21"]},
        )
        self.assertEqual(status, 303, payload.decode())

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def record(self, **over):
        form = {
            "reference": ["EOT-1"],
            "decision_date": ["2027-03-01"],
            "cause_kind": ["compensation_event"],
            "new_intended_date": ["2027-04-10"],
            "reason": ["PM decision"],
            "delay_event_number": ["EV-7"],
            "days_claimed": ["21"],
            "days_assessed": ["14"],
            "days_granted": ["10"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/extensions", form)

    def test_days_link_totals_and_export(self):
        status, _, payload, _ = self.record()
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.record(
            reference=["EOT-2"],
            decision_date=["2027-03-20"],
            new_intended_date=["2027-04-15"],
            days_claimed=["5"],
            days_assessed=["5"],
            days_granted=["5"],
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.eot_totals(self.cid)
        self.assertEqual(
            (totals["days_claimed"], totals["days_assessed"], totals["days_granted"]),
            (26, 19, 15),
        )
        self.assertEqual(totals["revised_completion_date"], "2027-04-15")
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/extensions", {}, None)
        self.assertEqual(status, 200)
        self.assertIn("EV-7", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/extensions.csv", {}, None)
        self.assertEqual(status, 200, payload.decode())
        lines = payload.decode().strip().splitlines()
        self.assertEqual(len(lines), 3)
        self.assertIn("EV-7", lines[1])
        self.assertIn("21", lines[1])
        rows = self.store.list_completion_extensions(self.cid)
        status, _, payload, _ = self.post(f"/extensions/{rows[1]['id']}/cancel", {"reason": ["withdrawn"]})
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.eot_totals(self.cid)
        self.assertEqual(
            (totals["days_claimed"], totals["days_assessed"], totals["days_granted"]),
            (21, 14, 10),
        )
        self.assertEqual(totals["revised_completion_date"], "2027-04-10")

    def test_refusals_store_nothing(self):
        for over, needle in (
            ({"delay_event_number": ["EV-99"]}, "EV-99"),
            ({"days_granted": ["9"]}, "days_granted"),
            ({"days_claimed": ["-1"]}, "days_claimed"),
            ({"days_assessed": ["1.5"]}, "days_assessed"),
            ({"days_claimed": ["99999999999999999999"]}, "days_claimed"),
        ):
            status, _, payload, _ = self.record(**over)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(needle, payload.decode())
        self.assertEqual(self.store.list_completion_extensions(self.cid), [])


if __name__ == "__main__":
    unittest.main()

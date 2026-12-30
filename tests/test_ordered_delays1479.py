"""Ordered-delay register (SPD GCC 33.1).

Hand figures: DO-1479 delays progress from 2027-02-03, resumed
2027-02-17: 14 ordered-delay days. DO-1479B delays a start from
2027-03-01, resumed 2027-03-11: 10 days. Resumed total 24 days.
DO-1479C delays progress from 2027-03-05, not resumed: ongoing,
15 days so far at as-of 2027-03-20, unjudged without an as-of.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class OrderedDelays1479Test(unittest.TestCase):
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
            "reference": ["DO-1479"],
            "instruction_date": ["2027-02-01"],
            "scope": ["progress"],
            "activity": ["raft concrete pour"],
            "delayed_from": ["2027-02-03"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/ordered-delays", form)

    def resume(self, delay_id, **over):
        form = {"resume_date": ["2027-02-17"], "resume_reference": ["RS-1"]}
        form.update(over)
        return self.post(f"/ordered-delays/{delay_id}/resume", form)

    def build(self):
        for over in (
            {},
            {
                "reference": ["DO-1479B"],
                "instruction_date": ["2027-02-25"],
                "scope": ["start"],
                "activity": ["blockwork"],
                "delayed_from": ["2027-03-01"],
            },
            {
                "reference": ["DO-1479C"],
                "instruction_date": ["2027-03-04"],
                "activity": ["finishes"],
                "delayed_from": ["2027-03-05"],
            },
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())
        first, second, third = self.store.list_ordered_delays(self.cid)
        status, _, payload, _ = self.resume(first["id"])
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.resume(second["id"], resume_date=["2027-03-11"], resume_reference=["RS-2"])
        self.assertEqual(status, 303, payload.decode())
        return first, second, third

    def test_totals_and_ongoing_as_of(self):
        self.build()
        totals = self.store.ordered_delay_totals(self.cid)
        self.assertEqual(totals["standing"], 3)
        self.assertEqual(totals["resumed"], 2)
        self.assertEqual(totals["ongoing"], 1)
        self.assertEqual(totals["resumed_days"], 24)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/ordered-delays?as_of=2027-03-20")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("14", text)
        self.assertIn("24", text)
        self.assertIn("15", text)
        self.assertIn("ongoing", text)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/ordered-delays")
        self.assertEqual(status, 200)
        self.assertIn("as_of", payload.decode())

    def test_duplicate_variant_and_blank_scope_refused(self):
        self.build()
        status, _, payload, _ = self.create(reference=[" do\u2060-1479 "])
        self.assertEqual(status, 400)
        self.assertIn("DO-1479", payload.decode())
        self.assertEqual(len(self.store.list_ordered_delays(self.cid)), 3)
        status, _, payload, _ = self.create(reference=["DO-9"], scope=[""])
        self.assertEqual(status, 400)
        self.assertIn("scope", payload.decode())
        self.assertEqual(len(self.store.list_ordered_delays(self.cid)), 3)

    def test_date_order_second_resume_and_withdraw(self):
        first, _, third = self.build()
        status, _, payload, _ = self.create(
            reference=["DO-8"], instruction_date=["2027-03-10"], delayed_from=["2027-03-09"]
        )
        self.assertEqual(status, 400)
        self.assertIn("2027-03-10", payload.decode())
        status, _, payload, _ = self.resume(third["id"], resume_date=["2027-03-04"])
        self.assertEqual(status, 400)
        self.assertIn("2027-03-05", payload.decode())
        self.assertIsNone(self.store.get_ordered_delay(third["id"])["resume_date"])
        status, _, payload, _ = self.resume(first["id"])
        self.assertEqual(status, 400)
        self.assertIn("already", payload.decode())
        status, _, payload, _ = self.post(
            f"/ordered-delays/{first['id']}/withdraw-resume", {"reason": ["wrong letter"]}
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.ordered_delay_totals(self.cid)
        self.assertEqual(totals["resumed_days"], 10)
        self.assertEqual(totals["ongoing"], 2)
        self.assertIn("wrong letter", self.store.get_ordered_delay(first["id"])["history"])

    def test_cancel_restore_and_archive_guard(self):
        first, _, _ = self.build()
        status, _, payload, _ = self.post(f"/ordered-delays/{first['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.ordered_delay_totals(self.cid)["resumed_days"], 10)
        status, _, payload, _ = self.post(f"/ordered-delays/{first['id']}/restore", {"reason": ["was correct"]})
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.ordered_delay_totals(self.cid)["resumed_days"], 24)
        self.store.set_archived(self.cid, True, "closed 1479")
        with self.assertRaises(ValueError):
            self.store.create_ordered_delay(
                self.cid,
                {
                    "reference": "DO-9",
                    "instruction_date": "2027-03-09",
                    "scope": "start",
                    "activity": "x",
                    "delayed_from": "2027-03-10",
                },
            )
        with self.assertRaises(ValueError):
            self.store.set_ordered_delay_status(first["id"], "cancelled", "no")

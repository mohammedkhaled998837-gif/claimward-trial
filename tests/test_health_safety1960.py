"""Health and safety register (SPD GCC 18.1-18.2).

Hand figures: MAN manual submitted 2028-01-10 approved
2028-01-20; TRN duty (g) completed 2028-01-28; REV duty (l)
completed 2028-01-31, next six-monthly review due
2028-07-31; FEN duty (e) due 2028-02-10 open; UNS unsafe
report removed=yes, return before remedial completion
refused, completed 2028-02-06, returned 2028-02-07; UNS2
unsafe removed=no due 2028-02-20 open. Totals standing 6,
manuals 1 approved 1, duties 3 done 2 open 1, unsafe 2
unsafe_open 1, workers_away 0, returned 1, overdue 1 at
as_of 2028-02-15. Cancel FEN: standing 5, overdue 0.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class HealthSafety1960Test(unittest.TestCase):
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
            "reference": ["MAN-HS"],
            "kind": ["manual"],
            "duty_code": [""],
            "worker_removed": [""],
            "place": ["whole Site"],
            "recorded_date": ["2028-01-10"],
            "due_date": [""],
            "description": ["health and safety manual for the Works and Site"],
            "responsible_person": ["Safety Officer"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/health-safety", form)

    def act(self, entry_id, action, **form):
        return self.post(f"/health-safety/{entry_id}/{action}", {k: [v] for k, v in form.items()})

    def by_ref(self, reference):
        for row in self.store.list_health_safety(self.cid):
            if row["reference"] == reference:
                return row
        raise AssertionError(reference)

    def build(self):
        rows = (
            {},
            {
                "reference": ["TRN-HS"],
                "kind": ["duty"],
                "duty_code": ["g"],
                "place": ["training room"],
                "recorded_date": ["2028-01-15"],
                "due_date": ["2028-02-01"],
                "description": ["health and safety training, records kept"],
            },
            {
                "reference": ["REV-HS"],
                "kind": ["duty"],
                "duty_code": ["l"],
                "recorded_date": ["2028-01-25"],
                "description": ["six-monthly review of health and safety performance"],
            },
            {
                "reference": ["FEN-HS"],
                "kind": ["duty"],
                "duty_code": ["e"],
                "place": ["north boundary"],
                "recorded_date": ["2028-02-01"],
                "due_date": ["2028-02-10"],
                "description": ["fencing, lighting, safe access and guarding"],
            },
            {
                "reference": ["UNS-HS"],
                "kind": ["unsafe_report"],
                "worker_removed": ["yes"],
                "place": ["scaffold bay 3"],
                "recorded_date": ["2028-02-05"],
                "due_date": ["2028-02-07"],
                "description": ["missing guardrail reported, worker removed themselves"],
            },
            {
                "reference": ["UNS2-HS"],
                "kind": ["unsafe_report"],
                "worker_removed": ["no"],
                "place": ["store yard"],
                "recorded_date": ["2028-02-06"],
                "due_date": ["2028-02-20"],
                "description": ["blocked access route reported"],
            },
        )
        for over in rows:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())

    def test_hand_figures_and_facts(self):
        self.build()
        man = self.by_ref("MAN-HS")
        status, _, payload, _ = self.act(
            man["id"], "approve-manual", approval_date="2028-01-20", approval_reference="PM-HS-1"
        )
        self.assertEqual(status, 303, payload.decode())
        trn = self.by_ref("TRN-HS")
        status, _, payload, _ = self.act(
            trn["id"], "complete", completed_date="2028-01-28", completed_by="Safety Officer"
        )
        self.assertEqual(status, 303, payload.decode())
        rev = self.by_ref("REV-HS")
        status, _, payload, _ = self.act(
            rev["id"], "complete", completed_date="2028-01-31", completed_by="Safety Officer"
        )
        self.assertEqual(status, 303, payload.decode())
        uns = self.by_ref("UNS-HS")
        # Return before remedial action: refused named GCC 18.2(j).
        status, _, payload, _ = self.act(uns["id"], "record-return", returned_date="2028-02-06")
        self.assertEqual(status, 400)
        self.assertIn("18.2(j)", payload.decode())
        totals = self.store.health_safety_totals(self.cid)
        self.assertEqual(totals["workers_away"], 1)
        status, _, payload, _ = self.act(uns["id"], "complete", completed_date="2028-02-06", completed_by="Site Agent")
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.act(uns["id"], "record-return", returned_date="2028-02-07")
        self.assertEqual(status, 303, payload.decode())

        totals = self.store.health_safety_totals(self.cid)
        self.assertEqual(totals["standing"], 6)
        self.assertEqual(totals["manuals"], 1)
        self.assertEqual(totals["manuals_approved"], 1)
        self.assertEqual(totals["manuals_awaiting_approval"], 0)
        self.assertEqual(totals["duties"], 3)
        self.assertEqual(totals["duties_done"], 2)
        self.assertEqual(totals["duties_open"], 1)
        self.assertEqual(totals["unsafe_reports"], 2)
        self.assertEqual(totals["unsafe_open"], 1)
        self.assertEqual(totals["workers_away"], 0)
        self.assertEqual(totals["returned"], 1)
        self.assertIsNone(totals["overdue"])
        self.assertEqual(self.store.health_safety_totals(self.cid, "2028-02-15")["overdue"], 1)

        status, _, payload, _ = self.get(f"/contracts/{self.cid}/health-safety?as_of=2028-02-15")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("2028-07-31", text)  # next six-monthly review due
        self.assertIn("GCC 18.2", text)

        fen = self.by_ref("FEN-HS")
        status, _, payload, _ = self.act(fen["id"], "cancel", reason="fencing moved to another entry")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.health_safety_totals(self.cid, "2028-02-15")
        self.assertEqual(totals["standing"], 5)
        self.assertEqual(totals["overdue"], 0)
        status, _, payload, _ = self.act(fen["id"], "restore", reason="cancelled in error")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.health_safety_totals(self.cid)["standing"], 6)

    def test_refusals_store_nothing(self):
        self.build()
        bad = (
            {"reference": ["MAN\u2060-HS"]},  # invisible duplicate variant
            {"reference": ["NEW-1"], "kind": [""]},
            {"reference": ["NEW-2"], "kind": ["duty"], "duty_code": [""]},
            {"reference": ["NEW-3"], "kind": ["duty"], "duty_code": ["m"]},
            {"reference": ["NEW-4"], "duty_code": ["a"]},  # letter on manual
            {"reference": ["NEW-5"], "worker_removed": ["yes"]},  # removal on manual
            {"reference": ["NEW-6"], "kind": ["unsafe_report"], "worker_removed": [""]},
            {"reference": ["NEW-7"], "place": [""]},
            {"reference": ["NEW-8"], "recorded_date": [""]},
            {"reference": ["NEW-9"], "description": [""]},
            {"reference": ["NEW-10"], "responsible_person": [""]},
            {"reference": ["NEW-11"], "due_date": ["2028-01-01"]},  # due before recorded
        )
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.health_safety_totals(self.cid)["standing"], 6)

        man = self.by_ref("MAN-HS")
        # Approval before submission, completion on manual refused.
        status, _, _, _ = self.act(man["id"], "approve-manual", approval_date="2028-01-09", approval_reference="PM-X")
        self.assertEqual(status, 400)
        status, _, _, _ = self.act(man["id"], "complete", completed_date="2028-01-20", completed_by="Safety Officer")
        self.assertEqual(status, 400)
        trn = self.by_ref("TRN-HS")
        status, _, _, _ = self.act(trn["id"], "approve-manual", approval_date="2028-01-20", approval_reference="PM-X")
        self.assertEqual(status, 400)
        status, _, _, _ = self.act(trn["id"], "complete", completed_date="2028-01-14", completed_by="Safety Officer")
        self.assertEqual(status, 400)  # before recorded
        uns2 = self.by_ref("UNS2-HS")
        status, _, _, _ = self.act(uns2["id"], "record-return", returned_date="2028-02-07")
        self.assertEqual(status, 400)  # nobody removed themselves

    def test_withdraw_and_correct(self):
        self.build()
        fen = self.by_ref("FEN-HS")
        status, _, payload, _ = self.act(
            fen["id"],
            "correct",
            description="fencing and lighting at north boundary",
            place="north boundary gate",
            responsible_person="Site Agent",
            due_date="2028-02-12",
            reason="place named more exactly",
        )
        self.assertEqual(status, 303, payload.decode())
        row = self.by_ref("FEN-HS")
        self.assertEqual(row["due_date"], "2028-02-12")
        self.assertIn("2028-02-10", row["history"])
        status, _, payload, _ = self.act(fen["id"], "complete", completed_date="2028-02-11", completed_by="Site Agent")
        self.assertEqual(status, 303, payload.decode())
        # Correct after a fact is refused; withdraw completion first.
        status, _, _, _ = self.act(
            fen["id"],
            "correct",
            description="x",
            place="y",
            responsible_person="z",
            due_date="",
            reason="late correction",
        )
        self.assertEqual(status, 400)
        status, _, payload, _ = self.act(fen["id"], "withdraw-completion", reason="recorded on wrong entry")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.health_safety_totals(self.cid)["duties_done"], 0)

        man = self.by_ref("MAN-HS")
        self.act(man["id"], "approve-manual", approval_date="2028-01-20", approval_reference="PM-HS-1")
        status, _, _, _ = self.act(
            man["id"], "approve-manual", approval_date="2028-01-21", approval_reference="PM-HS-2"
        )
        self.assertEqual(status, 400)  # already approved
        status, _, payload, _ = self.act(man["id"], "withdraw-approval", reason="approval letter superseded")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.health_safety_totals(self.cid)
        self.assertEqual(totals["manuals_approved"], 0)
        self.assertEqual(totals["manuals_awaiting_approval"], 1)


if __name__ == "__main__":
    unittest.main()

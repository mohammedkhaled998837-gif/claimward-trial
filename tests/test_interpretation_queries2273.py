"""Interpretation queries register (SPD GCC 2.1).

Hand figures: IQ-1 defined_term instructed; IQ-2 normal_meaning
not_yet; IQ-3 heading instructed; IQ-4 singular_plural not_yet;
IQ-5 gender instructed. Standing 5, instructed 3, not yet 2.
Cancel IQ-4: standing 4, instructed 3, not yet 1; restore back.
Correct IQ-2 to instructed: instructed 4, not yet 1, history
keeps not_yet.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class InterpretationQueries2273Test(unittest.TestCase):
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
            "reference": ["IQ-1"],
            "subject": ["GCC 44.1 'certified' as defined"],
            "basis": ["defined_term"],
            "query_text": ["Does the defined meaning cover the deduction?"],
            "asked_by": ["technical office engineer"],
            "query_date": ["2027-02-01"],
            "instruction_state": ["instructed"],
            "instruction_date": ["2027-02-05"],
            "instruction_text": ["The defined meaning applies as written."],
            "instruction_reference": ["PM letter 12"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/interpretation-queries", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="IQ-2",
                subject="GCC 51 'delay' normal meaning",
                basis="normal_meaning",
                instruction_state="not_yet",
                instruction_date="",
                instruction_text="",
                instruction_reference="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(reference="IQ-3", subject="heading of GCC 46", basis="heading")[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="IQ-4",
                subject="GCC 30 'report' singular and plural",
                basis="singular_plural",
                instruction_state="not_yet",
                instruction_date="",
                instruction_text="",
                instruction_reference="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(reference="IQ-5", subject="GCC 9.2 'his' gender", basis="gender")[0],
            303,
        )

    def totals(self):
        return self.store.interpretation_queries_totals(self.cid)

    def test_totals_cancel_restore_correct(self):
        self.seed()
        totals = self.totals()
        self.assertEqual(
            (totals["standing"], totals["instructed"], totals["not_yet"]),
            (5, 3, 2),
        )
        rows = {r["reference"]: r for r in self.store.list_interpretation_queries(self.cid)}
        status, _, payload, _ = self.post(
            f"/interpretation-queries/{rows['IQ-4']['id']}/cancel",
            {"reason": ["entered twice"]},
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual(
            (totals["standing"], totals["instructed"], totals["not_yet"]),
            (4, 3, 1),
        )
        status, _, payload, _ = self.post(
            f"/interpretation-queries/{rows['IQ-4']['id']}/restore",
            {"reason": ["not a duplicate after all"]},
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(
            f"/interpretation-queries/{rows['IQ-2']['id']}/correct",
            {
                "instruction_state": ["instructed"],
                "instruction_date": ["2027-02-20"],
                "instruction_text": ["Normal meaning under the contract language."],
                "instruction_reference": ["PM letter 19"],
                "reason": ["instruction received"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual(
            (totals["standing"], totals["instructed"], totals["not_yet"]),
            (5, 4, 1),
        )
        row = self.store.get_interpretation_queries(rows["IQ-2"]["id"])
        self.assertIn("not_yet", row["history"])
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/interpretation-queries")
        self.assertEqual(status, 200)
        self.assertIn("GCC 2.1", payload.decode())
        self.assertIn("headings have no significance", payload.decode())

    def test_refusals_store_nothing(self):
        cases = [
            {"basis": ""},
            {"basis": "custom"},
            {"subject": ""},
            {"query_text": ""},
            {"instruction_state": ""},
            {"instruction_text": ""},
            {"instruction_reference": ""},
            {"instruction_date": "2027-01-31"},
            {
                "instruction_state": "not_yet",
            },
            {"query_date": "01/02/2027"},
        ]
        for over in cases:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.totals()["standing"], 0)
        self.assertEqual(self.create()[0], 303)
        status, _, payload, _ = self.create(reference=" iq-1 ")
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.totals()["standing"], 1)

    def test_no_token_refused(self):
        status, _, _, _ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/interpretation-queries",
            {"reference": ["IQ-9"]},
            None,
        )
        self.assertEqual(status, 403)
        self.assertEqual(self.totals()["standing"], 0)


if __name__ == "__main__":
    unittest.main()

"""Temporary works / drawings approval register (SPD GCC 17).

Hand figures: TW-1526 temporary works submitted 2027-02-01,
third party not required, PM approved 2027-02-05. TW-1526B
drawing submitted 2027-02-03, third party required, PM approved
2027-02-06, third-party approval not yet recorded. TW-1526C
temporary works submitted 2027-02-04, PM rejected 2027-02-07.
TW-1526D drawing submitted 2027-02-08, no PM decision yet.
Standing totals: 4, approved 1, rejected 1, awaiting PM 1,
awaiting third party 1.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class TemporaryWorks1526Test(unittest.TestCase):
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
            "reference": ["TW-1526"],
            "kind": ["temporary_works"],
            "submitted_date": ["2027-02-01"],
            "description": ["Shoring design, north trench"],
            "third_party": ["not_required"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/temporary-works", form)

    def decision(self, sub_id, **over):
        form = {"decision": ["approved"], "decision_date": ["2027-02-05"]}
        form.update(over)
        return self.post(f"/temporary-works/{sub_id}/decision", form)

    def build(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference=["TW-1526B"],
                kind=["contractor_drawing"],
                submitted_date=["2027-02-03"],
                description=["Formwork drawing F-9"],
                third_party=["required"],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["TW-1526C"],
                submitted_date=["2027-02-04"],
                description=["Dewatering layout"],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["TW-1526D"],
                kind=["contractor_drawing"],
                submitted_date=["2027-02-08"],
                description=["Scaffold drawing S-2"],
                third_party=["required"],
            )[0],
            303,
        )
        rows = self.store.list_temporary_works(self.cid)
        self.assertEqual(
            [r["reference"] for r in rows],
            ["TW-1526", "TW-1526B", "TW-1526C", "TW-1526D"],
        )
        self.assertEqual(self.decision(rows[0]["id"])[0], 303)
        self.assertEqual(self.decision(rows[1]["id"], decision_date=["2027-02-06"])[0], 303)
        self.assertEqual(
            self.decision(rows[2]["id"], decision=["rejected"], decision_date=["2027-02-07"])[0],
            303,
        )
        return rows

    def test_hand_figures_and_page(self):
        self.build()
        totals = self.store.temporary_works_totals(self.cid)
        self.assertEqual(
            totals,
            {
                "standing": 4,
                "approved": 1,
                "rejected": 1,
                "awaiting_pm": 1,
                "awaiting_third_party": 1,
                "overdue": 0,
            },
        )
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/temporary-works")
        self.assertEqual(status, 200)
        text = payload.decode()
        for needle in ("TW-1526", "TW-1526D", "GCC 17", "awaiting", "17.3"):
            self.assertIn(needle, text)

    def test_duplicate_identity_variant_refused(self):
        self.build()
        status, _, payload, _ = self.create(reference=["tw-1526\u2060"])
        self.assertEqual(status, 400)
        self.assertIn("nothing stored", payload.decode())
        self.assertEqual(len(self.store.list_temporary_works(self.cid)), 4)

    def test_blank_choices_and_bad_dates_refused(self):
        status, _, payload, _ = self.create(kind=[""])
        self.assertEqual(status, 400)
        self.assertIn("kind", payload.decode())
        status, _, payload, _ = self.create(third_party=[""])
        self.assertEqual(status, 400)
        self.assertIn("third_party", payload.decode())
        self.assertEqual(self.store.list_temporary_works(self.cid), [])
        self.assertEqual(self.create()[0], 303)
        row = self.store.list_temporary_works(self.cid)[0]
        status, _, payload, _ = self.decision(row["id"], decision_date=["2027-01-31"])
        self.assertEqual(status, 400)
        self.assertIn("before", payload.decode())
        self.assertIsNone(self.store.get_temporary_work(row["id"])["decision"])
        # Third-party approval on a not-required submittal is refused.
        status, _, payload, _ = self.post(
            f"/temporary-works/{row['id']}/third-party",
            {"third_party_date": ["2027-02-03"]},
        )
        self.assertEqual(status, 400)
        self.assertIn("not required", payload.decode())

    def test_third_party_second_decision_withdraw_cancel_restore(self):
        rows = self.build()
        second = rows[1]["id"]
        status, _, _, _ = self.post(
            f"/temporary-works/{second}/third-party",
            {"third_party_date": ["2027-02-09"]},
        )
        self.assertEqual(status, 303)
        totals = self.store.temporary_works_totals(self.cid)
        self.assertEqual(totals["approved"], 2)
        self.assertEqual(totals["awaiting_third_party"], 0)
        status, _, _, _ = self.post(
            f"/temporary-works/{second}/withdraw-third-party",
            {"reason": ["approval letter was for another drawing"]},
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.store.temporary_works_totals(self.cid)["awaiting_third_party"], 1)
        first = rows[0]["id"]
        status, _, payload, _ = self.decision(first, decision=["rejected"], decision_date=["2027-02-06"])
        self.assertEqual(status, 400)
        self.assertIn("withdraw", payload.decode())
        status, _, _, _ = self.post(
            f"/temporary-works/{first}/withdraw-decision",
            {"reason": ["recorded against wrong submittal"]},
        )
        self.assertEqual(status, 303)
        self.assertIsNone(self.store.get_temporary_work(first)["decision"])
        self.assertEqual(self.store.temporary_works_totals(self.cid)["awaiting_pm"], 2)
        self.assertEqual(self.decision(first)[0], 303)
        status, _, _, _ = self.post(f"/temporary-works/{first}/cancel", {"reason": ["superseded design"]})
        self.assertEqual(status, 303)
        self.assertEqual(self.store.temporary_works_totals(self.cid)["standing"], 3)
        status, _, _, _ = self.post(f"/temporary-works/{first}/restore", {"reason": ["still current"]})
        self.assertEqual(status, 303)
        totals = self.store.temporary_works_totals(self.cid)
        self.assertEqual(
            totals,
            {
                "standing": 4,
                "approved": 1,
                "rejected": 1,
                "awaiting_pm": 1,
                "awaiting_third_party": 1,
                "overdue": 0,
            },
        )
        history = self.store.get_temporary_work(first)["history"]
        self.assertIn("recorded against wrong submittal", history)
        self.assertIn("superseded design", history)


if __name__ == "__main__":
    unittest.main()

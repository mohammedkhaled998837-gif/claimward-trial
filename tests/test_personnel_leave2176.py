"""Personnel leave register (SPD GCC 9.4.7).

Hand figures: LV-1 annual law 21 taken 5; LV-2 sick Specification
15 taken 15; LV-3 maternity law 90 taken 30; LV-4 family
Specification 7 taken 0; LV-5 annual Specification 21 taken 21.
Standing 5, annual 2, sick 1, maternity 1, family 1, entitlement
154, taken 71, remaining 83, exhausted 2. Cancel LV-4: standing
4, entitlement 147, remaining 76; restore back. Correct LV-1
taken 5 -> 8: taken 74, remaining 80, history keeps 5.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class PersonnelLeave2176Test(unittest.TestCase):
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
            "reference": ["LV-1"],
            "person_name": ["Mona Adel"],
            "leave_type": ["annual"],
            "basis": ["applicable_law"],
            "basis_reference": ["Labor Law art. 47 annual leave"],
            "festival_custom": ["Eid al-Fitr and Eid al-Adha official holidays"],
            "period_start": ["2027-01-01"],
            "period_end": ["2027-12-31"],
            "entitlement_days": ["21"],
            "taken_days": ["5"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/personnel-leave", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/personnel-leave/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def seed(self):
        rows = [
            {},
            {
                "reference": ["LV-2"],
                "person_name": ["Karim Samy"],
                "leave_type": ["sick"],
                "basis": ["specification"],
                "basis_reference": ["Specification section 01 31 00 para 4"],
                "entitlement_days": ["15"],
                "taken_days": ["15"],
            },
            {
                "reference": ["LV-3"],
                "person_name": ["Sara Nabil"],
                "leave_type": ["maternity"],
                "basis_reference": ["Labor Law art. 91 maternity leave"],
                "entitlement_days": ["90"],
                "taken_days": ["30"],
            },
            {
                "reference": ["LV-4"],
                "person_name": ["Omar Fathy"],
                "leave_type": ["family"],
                "basis": ["specification"],
                "basis_reference": ["Specification section 01 31 00 para 5"],
                "entitlement_days": ["7"],
                "taken_days": ["0"],
            },
            {
                "reference": ["LV-5"],
                "person_name": ["Laila Hassan"],
                "basis": ["specification"],
                "basis_reference": ["Specification section 01 31 00 para 3"],
                "taken_days": ["21"],
            },
        ]
        for row in rows:
            status, _, payload, _ = self.create(**row)
            self.assertEqual(status, 303, payload.decode())

    def totals(self):
        return self.store.personnel_leave_totals(self.cid)

    def test_hand_figures_cancel_restore_correct(self):
        self.seed()
        totals = self.totals()
        self.assertEqual(totals["standing"], 5)
        self.assertEqual(totals["annual"], 2)
        self.assertEqual(totals["sick"], 1)
        self.assertEqual(totals["maternity"], 1)
        self.assertEqual(totals["family"], 1)
        self.assertEqual(totals["entitlement_days"], "154")
        self.assertEqual(totals["taken_days"], "71")
        self.assertEqual(totals["remaining_days"], "83")
        self.assertEqual(totals["exhausted"], 2)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/personnel-leave")
        self.assertEqual(status, 200)
        self.assertIn("exhausted", payload.decode())
        rows = {r["reference"]: r for r in self.store.list_personnel_leave(self.cid)}
        status, _, payload, _ = self.act(rows["LV-4"]["id"], "cancel", reason="recorded twice")
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(totals["entitlement_days"], "147")
        self.assertEqual(totals["remaining_days"], "76")
        status, _, payload, _ = self.act(rows["LV-4"]["id"], "restore", reason="cancel was wrong")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals()["standing"], 5)
        status, _, payload, _ = self.act(
            rows["LV-1"]["id"], "correct", taken_days="8", reason="three more days taken in March"
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual(totals["taken_days"], "74")
        self.assertEqual(totals["remaining_days"], "80")
        row = self.store.get_personnel_leave(rows["LV-1"]["id"])
        self.assertIn("taken 5", row["history"])

    def test_refusals_store_nothing(self):
        self.seed()
        bad = [
            {"reference": ["LV-6"], "person_name": ["New Person"], "leave_type": [""]},
            {"reference": ["LV-6"], "person_name": ["New Person"], "basis": [""]},
            {"reference": ["LV-6"], "person_name": ["New Person"], "basis_reference": [""]},
            {"reference": ["LV-6"], "person_name": ["New Person"], "festival_custom": [""]},
            {"reference": [" lv-1 "], "person_name": ["New Person"]},
            # same person + type, overlapping period: counted twice
            {"reference": ["LV-6"], "period_start": ["2027-06-01"], "period_end": ["2028-05-31"]},
            {"reference": ["LV-6"], "person_name": ["New Person"], "entitlement_days": ["0"]},
            {"reference": ["LV-6"], "person_name": ["New Person"], "taken_days": ["22"]},
            {"reference": ["LV-6"], "person_name": ["New Person"], "taken_days": ["-1"]},
            {"reference": ["LV-6"], "person_name": ["New Person"], "taken_days": ["five"]},
            {
                "reference": ["LV-6"],
                "person_name": ["New Person"],
                "period_start": ["2027-12-31"],
                "period_end": ["2027-01-01"],
            },
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.totals()["standing"], 5)

    def test_archived_contract_refuses(self):
        self.seed()
        rows = self.store.list_personnel_leave(self.cid)
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/archive",
            {"archived": ["1"], "reason": ["works complete"]},
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.create(reference=["LV-9"], person_name=["New Person"])
        self.assertEqual(status, 400, payload.decode())
        status, _, payload, _ = self.act(rows[0]["id"], "cancel", reason="try")
        self.assertEqual(status, 400, payload.decode())
        status, _, payload, _ = self.act(rows[0]["id"], "correct", taken_days="6", reason="try")
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.totals()["standing"], 5)


if __name__ == "__main__":
    unittest.main()

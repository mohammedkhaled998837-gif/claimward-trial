"""Site access, PM instructions & Bank audit (SPD GCC 21.1, 22.1-22.3).

Hand figures: ACC-1634 site_access event 2027-02-01 due
2027-02-03, access given 2027-02-03 on time. ACC-1634B
pm_instruction event 2027-02-05 due 2027-02-10, carried out
2027-02-14: 4 days late. ACC-1634C bank_audit event 2027-03-01
due 2027-03-08, no completion: 7 days overdue at as-of
2027-03-15, unjudged without as-of. ACC-1634D pm_instruction
not carried out (unlawful) 2027-03-05. Totals standing 4,
completed 3, awaiting 1, late 1, overdue 1 at that as-of,
access_given 1, instruction_carried_out 1,
unlawful_not_carried_out 1, records_provided 0, refused 0.
"""

import unittest
from datetime import date

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class SiteAccess1634Test(unittest.TestCase):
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

    def record(self, **over):
        form = {
            "reference": ["ACC-1634"],
            "kind": ["site_access"],
            "party_name": ["PM-authorized visitor"],
            "purpose": ["environmental and social audit visit"],
            "event_date": ["2027-02-01"],
            "due_date": ["2027-02-03"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/site-access", form)

    def complete(self, row_id, outcome, when):
        return self.post(
            f"/site-access/{row_id}/complete",
            {"outcome": [outcome], "completed_date": [when]},
        )

    def test_register_access_instruction_audit_and_overdue(self):
        status, _, payload, _ = self.record()
        self.assertEqual(status, 303, payload.decode())
        # duplicate identity variant refused, nothing stored
        status, _, payload, _ = self.record(reference=[" acc\u2060-1634 "])
        self.assertEqual(status, 400)
        self.assertIn("ACC-1634", payload.decode())
        self.assertEqual(len(self.store.list_site_access_events(self.cid)), 1)
        # blank kind refused: explicit choice, no default
        status, _, _, _ = self.record(reference=["ACC-X"], kind=[""])
        self.assertEqual(status, 400)
        # due before event refused, nothing stored
        status, _, _, _ = self.record(reference=["ACC-Y"], due_date=["2027-01-31"])
        self.assertEqual(status, 400)
        self.assertEqual(len(self.store.list_site_access_events(self.cid)), 1)

        self.assertEqual(
            self.record(
                reference=["ACC-1634B"],
                kind=["pm_instruction"],
                party_name=["Project Manager"],
                purpose=["shore the trench before backfill"],
                event_date=["2027-02-05"],
                due_date=["2027-02-10"],
            )[0],
            303,
        )
        self.assertEqual(
            self.record(
                reference=["ACC-1634C"],
                kind=["bank_audit"],
                party_name=["Bank-appointed auditor"],
                purpose=["inspect accounts and records"],
                event_date=["2027-03-01"],
                due_date=["2027-03-08"],
            )[0],
            303,
        )
        self.assertEqual(
            self.record(
                reference=["ACC-1634D"],
                kind=["pm_instruction"],
                party_name=["Project Manager"],
                purpose=["instruction the engineer records as unlawful"],
                event_date=["2027-03-02"],
                due_date=["2027-03-06"],
            )[0],
            303,
        )
        rows = {r["reference"]: r for r in self.store.list_site_access_events(self.cid)}

        # outcome not matching kind refused, nothing changed
        status, _, _, _ = self.complete(rows["ACC-1634"]["id"], "records_provided", "2027-02-03")
        self.assertEqual(status, 400)
        # blank outcome refused, no default
        status, _, _, _ = self.complete(rows["ACC-1634"]["id"], "", "2027-02-03")
        self.assertEqual(status, 400)
        # completion before event refused
        status, _, _, _ = self.complete(rows["ACC-1634"]["id"], "access_given", "2027-01-31")
        self.assertEqual(status, 400)

        self.assertEqual(self.complete(rows["ACC-1634"]["id"], "access_given", "2027-02-03")[0], 303)
        # second completion over a recorded one refused
        status, _, _, _ = self.complete(rows["ACC-1634"]["id"], "access_refused", "2027-02-04")
        self.assertEqual(status, 400)
        self.assertEqual(
            self.complete(rows["ACC-1634B"]["id"], "instruction_carried_out", "2027-02-14")[0],
            303,
        )
        self.assertEqual(
            self.complete(rows["ACC-1634D"]["id"], "not_carried_out_unlawful", "2027-03-05")[0],
            303,
        )

        counts = self.store.site_access_counts(self.cid, date(2027, 3, 15))
        self.assertEqual(
            counts,
            {
                "standing": 4,
                "completed": 3,
                "awaiting": 1,
                "late": 1,
                "overdue": 1,
                "access_given": 1,
                "instruction_carried_out": 1,
                "unlawful_not_carried_out": 1,
                "records_provided": 0,
                "refused": 0,
            },
        )
        # without as-of, overdue is not judged
        self.assertEqual(self.store.site_access_counts(self.cid, None)["overdue"], 0)

        status, _, payload, _ = self.get(f"/contracts/{self.cid}/site-access?as_of=2027-03-15")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("GCC 21.1", text)
        self.assertIn("4 day(s) late", text)
        self.assertIn("7 day(s) overdue", text)
        self.assertIn("not carried out", text)

        # withdraw completion with reason, then records provided
        status, _, _, _ = self.post(
            f"/site-access/{rows['ACC-1634C']['id']}/complete",
            {"outcome": ["records_provided"], "completed_date": ["2027-03-16"]},
        )
        self.assertEqual(status, 303)
        counts = self.store.site_access_counts(self.cid, date(2027, 3, 15))
        self.assertEqual(counts["awaiting"], 0)
        self.assertEqual(counts["records_provided"], 1)
        self.assertEqual(counts["late"], 2)  # 8 days after due 2027-03-08
        status, _, _, _ = self.post(
            f"/site-access/{rows['ACC-1634C']['id']}/withdraw-completion",
            {"reason": ["recorded against the wrong audit"]},
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.store.site_access_counts(self.cid, None)["awaiting"], 1)

        # correct party/purpose, cancel/restore with reason
        status, _, _, _ = self.post(
            f"/site-access/{rows['ACC-1634C']['id']}/correct",
            {
                "party_name": ["Bank-appointed auditor (named)"],
                "purpose": ["inspect site, accounts and records"],
                "reason": ["name as in the appointment letter"],
            },
        )
        self.assertEqual(status, 303)
        status, _, _, _ = self.post(
            f"/site-access/{rows['ACC-1634C']['id']}/cancel",
            {"reason": ["audit visit postponed by the Bank"]},
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.store.site_access_counts(self.cid, None)["standing"], 3)
        status, _, _, _ = self.post(
            f"/site-access/{rows['ACC-1634C']['id']}/restore",
            {"reason": ["visit reinstated"]},
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.store.site_access_counts(self.cid, None)["standing"], 4)
        row = self.store.get_site_access_event(rows["ACC-1634C"]["id"])
        self.assertIn("postponed", row["history"])
        self.assertIn("reinstated", row["history"])


if __name__ == "__main__":
    unittest.main()

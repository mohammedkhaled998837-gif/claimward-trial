"""As-built drawings & O&M manuals register (SPD GCC 60.1-60.2).

Hand figures: AB-1359 as-built due 2027-04-30, PCC withholding
25,000 EGP, supplied 2027-05-06 = late by 6 days, unapproved.
OM-1359 manuals due 2027-04-30, withholding 10,000 EGP, supplied
2027-04-28, approved 2027-05-02 = released.
SP-1359 other due 2027-05-01, withholding 5,000 EGP, unsupplied:
at as-of 2027-05-10 overdue by 9 days.
Withholding exposure at as-of = 25,000 + 5,000 = 30,000 EGP.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class HandoverDocuments1359Test(unittest.TestCase):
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
            "reference": ["AB-1359"],
            "kind": ["as_built"],
            "kind_other": [""],
            "due_date": ["2027-04-30"],
            "withholding_amount": ["25000"],
            "currency": ["EGP"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/handover-documents", form)

    def page(self, query=""):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/handover-documents{query}")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_register_late_unapproved_overdue_and_exposure(self):
        status, _, payload, _ = self.record()
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.record(reference=["OM-1359"], kind=["manuals"], withholding_amount=["10000"])
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.record(
            reference=["SP-1359"],
            kind=["other"],
            kind_other=["spare parts list"],
            due_date=["2027-05-01"],
            withholding_amount=["5000"],
        )
        self.assertEqual(status, 303, payload.decode())
        docs = {d["reference"]: d for d in self.store.list_handover_documents(self.cid)}
        ab, om = docs["AB-1359"], docs["OM-1359"]
        status, _, payload, _ = self.post(f"/handover-documents/{ab['id']}/supply", {"supplied_date": ["2027-05-06"]})
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/handover-documents/{om['id']}/supply", {"supplied_date": ["2027-04-28"]})
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/handover-documents/{om['id']}/approve", {"approved_date": ["2027-05-02"]})
        self.assertEqual(status, 303, payload.decode())
        body = self.page("?as_of=2027-05-10")
        self.assertIn("late by 6 days", body)
        self.assertIn("overdue by 9 days", body)
        self.assertIn("awaiting PM approval", body)
        self.assertIn("released from withholding", body)
        self.assertIn("30,000.00", body)
        self.assertIn("GCC 60.2", body)

    def test_refusals_store_nothing(self):
        status, _, payload, _ = self.record()
        self.assertEqual(status, 303, payload.decode())
        for over in (
            {"reference": [" ab\u2060-1359 "]},
            {"kind": [""]},
            {"kind": ["other"], "kind_other": [""]},
            {"due_date": [""]},
            {"due_date": ["2027-13-01"]},
            {"withholding_amount": [""]},
            {"withholding_amount": ["-1"]},
            {"currency": [""]},
        ):
            status, _, payload, _ = self.record(**over)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn("nothing stored", payload.decode())
        self.assertEqual(len(self.store.list_handover_documents(self.cid)), 1)

    def test_approval_before_supply_refused_and_undo_paths(self):
        status, _, _, _ = self.record()
        self.assertEqual(status, 303)
        doc = self.store.list_handover_documents(self.cid)[0]
        status, _, payload, _ = self.post(f"/handover-documents/{doc['id']}/approve", {"approved_date": ["2027-05-02"]})
        self.assertEqual(status, 400, payload.decode())
        self.post(f"/handover-documents/{doc['id']}/supply", {"supplied_date": ["2027-05-06"]})
        status, _, payload, _ = self.post(f"/handover-documents/{doc['id']}/approve", {"approved_date": ["2027-05-01"]})
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("before", payload.decode())
        # Correct supply with reason, then withdraw approval path.
        self.post(f"/handover-documents/{doc['id']}/approve", {"approved_date": ["2027-05-08"]})
        status, _, payload, _ = self.post(
            f"/handover-documents/{doc['id']}/withdraw-approval", {"reason": ["approval letter was for OM"]}
        )
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_handover_document(doc["id"])
        self.assertFalse(row["approved_date"])
        self.assertIn("approval letter was for OM", row["history"])
        status, _, payload, _ = self.post(
            f"/handover-documents/{doc['id']}/cancel", {"reason": ["PCC does not require it"]}
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(
            f"/handover-documents/{doc['id']}/restore", {"reason": ["PCC does require it"]}
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.get_handover_document(doc["id"])["status"], "standing")


if __name__ == "__main__":
    unittest.main()

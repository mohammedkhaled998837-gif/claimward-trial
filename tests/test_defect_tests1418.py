"""Defect-test instruction register (SPD GCC 37.1).

Hand figures: T-1418 instructed 2027-03-01, test cost 12,500 EGP
and samples 1,500 EGP, result defect found, so the contractor
bears 12,500 + 1,500 = 14,000.00 EGP.
T-2 cost 8,000, samples 0 written explicitly, no defect, so the
test is a Compensation Event of 8,000.00 EGP.
T-3 instructed, no result yet: pending, cost not allocated.
Totals EGP: contractor-borne 14,000.00, compensation-event
8,000.00, pending 1 test.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class DefectTests1418Test(unittest.TestCase):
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
            "reference": ["T-1418"],
            "instruction_date": ["2027-03-01"],
            "work_description": ["cube tests on raft concrete"],
            "currency": ["EGP"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/defect-tests", form)

    def result(self, test_id, **over):
        form = {
            "result": ["defect"],
            "result_date": ["2027-03-05"],
            "test_cost": ["12500"],
            "samples_cost": ["1500"],
        }
        form.update(over)
        return self.post(f"/defect-tests/{test_id}/result", form)

    def build(self):
        for over in (
            {},
            {"reference": ["T-2"], "instruction_date": ["2027-03-02"]},
            {"reference": ["T-3"], "instruction_date": ["2027-03-03"]},
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())
        first, second, third = self.store.list_defect_tests(self.cid)
        status, _, payload, _ = self.result(first["id"])
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.result(
            second["id"],
            result=["no_defect"],
            result_date=["2027-03-06"],
            test_cost=["8000"],
            samples_cost=["0"],
        )
        self.assertEqual(status, 303, payload.decode())
        return first, second, third

    def test_totals_follow_result(self):
        self.build()
        totals = self.store.defect_test_totals(self.cid)
        self.assertEqual(totals["EGP"]["contractor_borne"], Decimal("14000"))
        self.assertEqual(totals["EGP"]["compensation_event"], Decimal("8000"))
        self.assertEqual(totals["EGP"]["pending"], 1)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/defect-tests")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("14,000.00", text)
        self.assertIn("8,000.00", text)
        self.assertIn("Compensation Event", text)
        self.assertIn("pending", text)

    def test_duplicate_variant_and_blank_cost_refused(self):
        first, _, _ = self.build()
        status, _, payload, _ = self.create(reference=[" t\u2060-1418 "])
        self.assertEqual(status, 400)
        self.assertIn("T-1418", payload.decode())
        self.assertEqual(len(self.store.list_defect_tests(self.cid)), 3)
        third = self.store.list_defect_tests(self.cid)[2]
        status, _, payload, _ = self.result(third["id"], test_cost=[""])
        self.assertEqual(status, 400)
        self.assertIn("test_cost", payload.decode())
        self.assertIsNone(self.store.get_defect_test(third["id"])["result"])
        status, _, payload, _ = self.result(first["id"])
        self.assertEqual(status, 400)
        self.assertIn("already", payload.decode())

    def test_result_before_instruction_and_withdraw(self):
        _, _, third = self.build()
        status, _, payload, _ = self.result(third["id"], result_date=["2027-02-01"])
        self.assertEqual(status, 400)
        self.assertIn("2027-03-03", payload.decode())
        status, _, payload, _ = self.result(third["id"], result=["maybe"])
        self.assertEqual(status, 400)
        first = self.store.list_defect_tests(self.cid)[0]
        status, _, payload, _ = self.post(f"/defect-tests/{first['id']}/withdraw-result", {"reason": ["lab mix-up"]})
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.defect_test_totals(self.cid)
        self.assertEqual(totals["EGP"]["contractor_borne"], Decimal("0"))
        self.assertEqual(totals["EGP"]["pending"], 2)
        self.assertIn("lab mix-up", self.store.get_defect_test(first["id"])["history"])

    def test_cancel_restore_and_archive_guard(self):
        first, _, _ = self.build()
        status, _, payload, _ = self.post(f"/defect-tests/{first['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.defect_test_totals(self.cid)
        self.assertEqual(totals["EGP"]["contractor_borne"], Decimal("0"))
        status, _, payload, _ = self.post(f"/defect-tests/{first['id']}/restore", {"reason": ["was correct"]})
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.defect_test_totals(self.cid)
        self.assertEqual(totals["EGP"]["contractor_borne"], Decimal("14000"))
        self.store.set_archived(self.cid, True, "closed 1418")
        with self.assertRaises(ValueError):
            self.store.create_defect_test(
                self.cid,
                {
                    "reference": "T-9",
                    "instruction_date": "2027-03-09",
                    "work_description": "x",
                    "currency": "EGP",
                },
            )
        with self.assertRaises(ValueError):
            self.store.set_defect_test_status(first["id"], "cancelled", "no")

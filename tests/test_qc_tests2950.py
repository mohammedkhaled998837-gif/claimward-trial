"""Concrete cube / material QC tests against the specification value
the user writes; no strength or limit is invented by the program.

Hand calculation (sheet 2950): QC-1 cubes BOQ A required 30 MPa
at_least measured 33.5 -> pass, margin +3.5, 111.67% of required.
QC-2 cubes A required 30 measured 27 -> fail, margin -3. QC-3 slump
B required 120 mm at_most measured 100 -> pass. QC-4 cubes A
required 30, no result yet -> pending. Totals standing 4, pending 1,
passed 2, failed 1 (QC-2); item A 3 standing 1 failed, B 1/0.
Recording QC-4 = 31 -> pass (pending 0, passed 3). Cancelling QC-2
-> standing 3, failed 0; restoring -> failed 1. Correcting QC-2
measured to 29.5 -> still fail, margin -0.5.
"""

import unittest
from decimal import Decimal
from typing import Any

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal


class QcTestsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.store = Store(":memory:")
        self.app = App(self.store)
        headers = self.ok("/contracts", dict(CONTRACT_FORM))
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.ok(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview_id]})

    def tearDown(self) -> None:
        self.store.close()

    def post(self, path: str, form: dict[str, Any] | None = None, files: Any = None) -> Any:
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def ok(self, path: str, form: dict[str, Any] | None = None) -> Any:
        status, _, payload, headers = self.post(path, form)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def add(self, ref: str, **over: str) -> None:
        form = {
            "reference": [ref],
            "material": ["concrete cubes"],
            "boq_code": ["A"],
            "location": ["columns C1-C4"],
            "sample_date": ["2027-01-04"],
            "test_date": ["2027-01-11"],
            "required_value": ["30"],
            "unit": ["MPa"],
            "comparison": ["at_least"],
            "measured_value": [""],
        }
        form.update({k: [v] for k, v in over.items()})
        self.ok(f"/contracts/{self.cid}/qc-tests", form)

    def qc(self, ref: str) -> dict[str, Any]:
        return next(t for t in self.store.list_qc_tests(self.cid) if t["reference"] == ref)

    def test_qc_hand_calc(self) -> None:
        self.add("QC-1", measured_value="33.5")
        self.add("QC-2", measured_value="27")
        self.add(
            "QC-3",
            material="slump",
            boq_code="B",
            required_value="120",
            unit="mm",
            comparison="at_most",
            measured_value="100",
        )
        self.add("QC-4", test_date="")
        totals = self.store.qc_test_totals(self.cid)
        self.assertEqual(
            (totals["standing"], totals["pending"], totals["passed"], totals["failed"]),
            (4, 1, 2, 1),
        )
        self.assertEqual(totals["failed_refs"], ["QC-2"])
        self.assertEqual(totals["by_item"]["A"], {"standing": 3, "failed": 1})
        self.assertEqual(totals["by_item"]["B"], {"standing": 1, "failed": 0})
        qc1 = self.qc("QC-1")
        self.assertEqual(qc1["verdict"], "pass")
        self.assertEqual(qc1["margin"], D("3.5"))
        self.assertEqual(qc1["percent_of_required"], D("111.67"))
        self.assertEqual(self.qc("QC-2")["margin"], D("-3"))
        self.assertEqual(self.qc("QC-4")["verdict"], "pending")

        # Record the pending result: 31 >= 30 passes.
        qc4 = self.qc("QC-4")
        self.ok(
            f"/qc-tests/{qc4['id']}/result",
            {"measured_value": ["31"], "test_date": ["2027-01-11"]},
        )
        totals = self.store.qc_test_totals(self.cid)
        self.assertEqual((totals["pending"], totals["passed"], totals["failed"]), (0, 3, 1))
        # A second result without correction is refused, nothing changes.
        status, _, payload, _ = self.post(
            f"/qc-tests/{qc4['id']}/result",
            {"measured_value": ["20"], "test_date": ["2027-01-12"]},
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.qc("QC-4")["measured_value"], "31")

        # Cancel the failed test: out of totals; restore brings it back.
        qc2 = self.qc("QC-2")
        self.ok(f"/qc-tests/{qc2['id']}/cancel", {"reason": ["cube damaged in transit"]})
        totals = self.store.qc_test_totals(self.cid)
        self.assertEqual((totals["standing"], totals["failed"], totals["cancelled"]), (3, 0, 1))
        self.ok(f"/qc-tests/{qc2['id']}/restore", {"reason": ["lab confirmed the result"]})
        self.assertEqual(self.store.qc_test_totals(self.cid)["failed"], 1)

        # Correct the measured value with a reason: still a fail.
        self.ok(
            f"/qc-tests/{qc2['id']}/correct",
            {"measured_value": ["29.5"], "reason": ["lab reissued certificate"]},
        )
        qc2 = self.qc("QC-2")
        self.assertEqual(qc2["verdict"], "fail")
        self.assertEqual(qc2["margin"], D("-0.5"))
        self.assertIn("27", qc2["history"])
        self.assertIn("29.5", qc2["history"])

        # Screen and CSV carry the verdicts.
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/qc-tests")
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("QC-2", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/qc-tests.csv")
        self.assertEqual(status, 200, payload.decode())
        lines = payload.decode("utf-8-sig").strip().splitlines()
        self.assertEqual(len(lines), 5)
        self.assertIn("QC-1", lines[1])
        self.assertIn("pass", lines[1])

    def test_refusals_store_nothing(self) -> None:
        self.add("QC-1", measured_value="33.5")
        for over, named in (
            ({"required_value": ""}, "required_value"),
            ({"boq_code": "ZZ"}, "ZZ"),
            ({"reference": "qc-1"}, "QC-1"),
            ({"measured_value": "-1"}, "measured_value"),
            ({"test_date": "2027-01-03"}, "test_date"),
            ({"comparison": ""}, "comparison"),
            ({"unit": ""}, "unit"),
        ):
            form = {
                "reference": ["QC-9"],
                "material": ["concrete cubes"],
                "boq_code": ["A"],
                "location": ["columns"],
                "sample_date": ["2027-01-04"],
                "test_date": ["2027-01-11"],
                "required_value": ["30"],
                "unit": ["MPa"],
                "comparison": ["at_least"],
                "measured_value": ["31"],
            }
            form.update({k: [v] for k, v in over.items()})
            status, _, payload, _ = self.post(f"/contracts/{self.cid}/qc-tests", form)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(named, payload.decode())
        self.assertEqual(len(self.store.list_qc_tests(self.cid)), 1)


if __name__ == "__main__":
    unittest.main()

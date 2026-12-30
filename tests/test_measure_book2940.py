"""Measurement book: dimensional lines checking claim quantities.

Hand calculation: MB-1 add A 10x2x1.5x2=60, MB-2 deduct A
2x1x0.5x1=1, book A=59. MB-3 add B 4x0.5x0.25x8=4, book B=4.
Claim 1 cumulative A=55, so A difference book-claim=+4 against
BOQ 100; B has no claim line yet, difference +4.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

D = Decimal

MB1 = {
    "reference": ["MB-1"],
    "item_code": ["A"],
    "kind": ["add"],
    "location": ["axis-a"],
    "sketch_ref": ["SK-01"],
    "measured_on": ["2027-01-05"],
    "measured_by": ["site engineer"],
    "length": ["10"],
    "width": ["2"],
    "depth": ["1.5"],
    "count": ["2"],
}
MB2 = dict(
    MB1,
    reference=["MB-2"],
    kind=["deduct"],
    sketch_ref=["SK-02"],
    length=["2"],
    width=["1"],
    depth=["0.5"],
    count=["1"],
)
MB3 = dict(
    MB1,
    reference=["MB-3"],
    item_code=["B"],
    sketch_ref=["SK-03"],
    length=["4"],
    width=["0.5"],
    depth=["0.25"],
    count=["8"],
)


class MeasureBookTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_items(self.cid)), 3)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def test_book_totals_check_claim_and_refusals(self):
        for form in (MB1, MB2, MB3):
            status, _, payload, _ = self.post(f"/contracts/{self.cid}/measure-book", form)
            self.assertEqual(status, 303, payload.decode())
        check = {row["code"]: row for row in self.store.measure_book_check(self.cid)}
        self.assertEqual(check["A"]["book_qty"], D("59"))
        self.assertEqual(check["A"]["boq_qty"], D("100"))
        self.assertEqual(check["B"]["book_qty"], D("4"))
        self.assertEqual(check["C"]["book_qty"], D("0"))

        # Claim 1 measures A=55 cumulative; the book is 4 ahead.
        meas = (
            b"claim_no,item_code,quantity_current,measured_date,location,notes\n1,A,55,2027-01-05,axis-a,excavation\n"
        )
        status, _, payload, headers = self.post(
            f"/contracts/{self.cid}/claims",
            {
                "period_from": ["2027-01-04"],
                "period_to": ["2027-01-05"],
                "delay_days": ["0"],
                "retention_release": ["0"],
                "advance_recovery": ["0"],
                "is_final": ["no"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        claim1 = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/claims/{claim1}/import-measurements",
            {"encoding": ["utf-8"]},
            files={"measurements_file": ("m.csv", meas)},
        )
        self.assertEqual(status, 303, payload.decode())
        check = {row["code"]: row for row in self.store.measure_book_check(self.cid)}
        self.assertEqual(check["A"]["claim_qty"], D("55"))
        self.assertEqual(check["A"]["difference"], D("4"))
        self.assertIsNone(check["B"]["claim_qty"])
        self.assertEqual(check["B"]["difference"], D("4"))

        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/measure-book")
        self.assertEqual(status, 200)
        self.assertIn("SK-01", payload.decode())
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/measure-book.csv")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("MB-1", text)
        self.assertIn("59", text)

        bad = [
            dict(MB1),
            dict(MB1, reference=["MB-9"], item_code=["ZZ"]),
            dict(MB1, reference=["MB-10"], depth=[""]),
            dict(MB1, reference=["MB-11"], length=["0"]),
            dict(MB1, reference=["MB-12"], kind=["guess"]),
        ]
        for form in bad:
            status, _, payload, _ = self.post(f"/contracts/{self.cid}/measure-book", form)
            self.assertEqual(status, 400, payload.decode())
        self.assertEqual(len(self.store.list_measure_book(self.cid)), 3)

        mb2 = next(r for r in self.store.list_measure_book(self.cid) if r["reference"] == "MB-2")
        status, _, payload, _ = self.post(f"/measure-book/{mb2['id']}/cancel", {"reason": ["wrong sketch"]})
        self.assertEqual(status, 303, payload.decode())
        check = {row["code"]: row for row in self.store.measure_book_check(self.cid)}
        self.assertEqual(check["A"]["book_qty"], D("60"))
        status, _, payload, _ = self.post(f"/measure-book/{mb2['id']}/restore", {"reason": ["sketch confirmed"]})
        self.assertEqual(status, 303, payload.decode())
        check = {row["code"]: row for row in self.store.measure_book_check(self.cid)}
        self.assertEqual(check["A"]["book_qty"], D("59"))

    def test_archived_contract_refuses_create_and_cancel(self):
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/measure-book", MB1)
        self.assertEqual(status, 303, payload.decode())
        entry = self.store.list_measure_book(self.cid)[0]
        self.store.set_archived(self.cid, True, "contract closed")
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/measure-book", MB3)
        self.assertEqual(status, 400, payload.decode())
        status, _, payload, _ = self.post(f"/measure-book/{entry['id']}/cancel", {"reason": ["probe"]})
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.get_measure_book(entry["id"])["status"], "standing")


if __name__ == "__main__":
    unittest.main()

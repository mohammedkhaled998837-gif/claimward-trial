"""Loan/credit suspension register (SPD GCC 65.1).

Hand figures: A loan, Employer received Bank notice 2027-01-01,
notify deadline 2027-01-08 (7 days), notified 2027-01-08 on
time; sums EGP 250000, payment period start 2027-01-01, payment
deadline 2027-01-29 (28 days GCC 45.1), unreceived, termination
notice 2027-01-30, effective 2027-02-13 (14 days). B credit
received 2027-01-01, notified 2027-01-10, late by 2 days.
C loan received 2027-02-01, notify deadline 2027-02-08,
unnotified; sums USD 40000 start 2027-02-01 received
2027-02-20 within 28 days, notice refused. Totals standing 3,
notified 2, on_time 1, late 1, notices 1.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class LoanSuspensions2021Test(unittest.TestCase):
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
            "reference": ["SUS-A"],
            "facility_kind": ["loan"],
            "bank_notice_reference": ["BN-2027-01"],
            "employer_received_date": ["2027-01-01"],
            "description": ["Bank suspended the loan funding part of payments"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/loan-suspensions", form)

    def act(self, entry_id, action, **form):
        return self.post(f"/loan-suspensions/{entry_id}/{action}", {k: [v] for k, v in form.items()})

    def by_ref(self, reference):
        for row in self.store.list_loan_suspensions(self.cid):
            if row["reference"] == reference:
                return row
        raise AssertionError(reference)

    def build(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference=["SUS-B"],
                facility_kind=["credit"],
                bank_notice_reference=["BN-2027-02"],
                description=["Bank suspended the credit"],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["SUS-C"],
                bank_notice_reference=["BN-2027-03"],
                employer_received_date=["2027-02-01"],
                description=["Bank suspended the loan again"],
            )[0],
            303,
        )
        a, b, c = (self.by_ref(r)["id"] for r in ("SUS-A", "SUS-B", "SUS-C"))
        self.assertEqual(self.act(a, "notify", notified_date="2027-01-08")[0], 303)
        self.assertEqual(self.act(b, "notify", notified_date="2027-01-10")[0], 303)
        self.assertEqual(
            self.act(
                a,
                "record-sums",
                payment_period_start="2027-01-01",
                amount="250000",
                currency="EGP",
                received="no",
                received_date="",
            )[0],
            303,
        )
        self.assertEqual(
            self.act(
                c,
                "record-sums",
                payment_period_start="2027-02-01",
                amount="40000",
                currency="USD",
                received="yes",
                received_date="2027-02-20",
            )[0],
            303,
        )
        return a, b, c

    def test_hand_figures_and_notice(self):
        a, b, c = self.build()
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/loan-suspensions?as_of=2027-02-09")
        self.assertEqual(status, 200)
        text = payload.decode()
        for needle in ("2027-01-08", "on time", "late by 2 days", "2027-01-29", "GCC 65.1", "250000", "EGP"):
            self.assertIn(needle, text)
        # notice before deadline refused; after, effective +14
        status, _, payload, _ = self.act(a, "termination-notice", notice_date="2027-01-29")
        self.assertEqual(status, 400)
        self.assertIn("65.1", payload.decode())
        self.assertEqual(self.act(a, "termination-notice", notice_date="2027-01-30")[0], 303)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/loan-suspensions")
        self.assertIn("2027-02-13", payload.decode())
        # C received within 28 days: notice refused
        status, _, payload, _ = self.act(c, "termination-notice", notice_date="2027-03-05")
        self.assertEqual(status, 400)
        totals = self.store.loan_suspension_totals(self.cid)
        self.assertEqual(totals, {"standing": 3, "notified": 2, "on_time": 1, "late": 1, "notices": 1, "unpaid": 1})

    def test_refusals_store_nothing(self):
        a, b, c = self.build()
        bad = [
            dict(reference=["SUS-A"]),  # duplicate
            dict(reference=["SUS-\u2060A"]),  # invisible variant
            dict(reference=["SUS-D"], facility_kind=[""]),  # no default
            dict(reference=["SUS-D"], facility_kind=["grant"]),
            dict(reference=["SUS-D"], bank_notice_reference=[""]),
            dict(reference=["SUS-D"], employer_received_date=[""]),
            dict(reference=["SUS-D"], description=[""]),
        ]
        for form in bad:
            self.assertEqual(self.create(**form)[0], 400, form)
        self.assertEqual(len(self.store.list_loan_suspensions(self.cid)), 3)
        # notify before receipt / twice
        self.assertEqual(self.act(c, "notify", notified_date="2027-01-15")[0], 400)
        self.assertEqual(self.act(a, "notify", notified_date="2027-01-09")[0], 400)
        # sums guards on B
        for form in (
            dict(payment_period_start="2027-01-01", amount="-5", currency="EGP", received="no", received_date=""),
            dict(payment_period_start="2027-01-01", amount="5", currency="", received="no", received_date=""),
            dict(payment_period_start="2027-01-01", amount="5", currency="EGP", received="", received_date=""),
            dict(payment_period_start="2027-01-01", amount="5", currency="EGP", received="yes", received_date=""),
            dict(
                payment_period_start="2027-01-01", amount="5", currency="EGP", received="no", received_date="2027-01-02"
            ),
            dict(payment_period_start="", amount="5", currency="EGP", received="no", received_date=""),
        ):
            self.assertEqual(self.act(b, "record-sums", **form)[0], 400, form)
        self.assertIsNone(self.by_ref("SUS-B")["sums_amount"])
        # notice with no sums recorded
        self.assertEqual(self.act(b, "termination-notice", notice_date="2027-03-01")[0], 400)

    def test_withdraw_correct_cancel(self):
        a, b, c = self.build()
        self.assertEqual(self.act(a, "termination-notice", notice_date="2027-01-30")[0], 303)
        self.assertEqual(self.act(a, "withdraw-notice", reason="")[0], 400)
        self.assertEqual(self.act(a, "withdraw-notice", reason="sums paid meanwhile")[0], 303)
        self.assertIsNone(self.by_ref("SUS-A")["notice_date"])
        self.assertEqual(self.act(a, "withdraw-sums", reason="wrong certificate")[0], 303)
        self.assertIsNone(self.by_ref("SUS-A")["sums_amount"])
        self.assertEqual(self.act(b, "withdraw-notification", reason="wrong date")[0], 303)
        self.assertIsNone(self.by_ref("SUS-B")["notified_date"])
        self.assertEqual(self.act(c, "correct", description="corrected wording", reason="typo")[0], 303)
        self.assertIn("corrected wording", self.by_ref("SUS-C")["description"])
        self.assertEqual(self.act(c, "cancel", reason="duplicate file")[0], 303)
        self.assertEqual(self.store.loan_suspension_totals(self.cid)["standing"], 2)
        self.assertEqual(self.act(c, "restore", reason="file confirmed")[0], 303)
        self.assertEqual(self.store.loan_suspension_totals(self.cid)["standing"], 3)
        self.assertIn("duplicate file", self.by_ref("SUS-C")["history"])


if __name__ == "__main__":
    unittest.main()

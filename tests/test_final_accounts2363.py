"""Final account submissions register (SPD GCC 59.1).

Hand figures: FA-1 certified, EGP claimed 500000, submitted
2027-01-10 before DLP end 2027-02-01, response 2027-02-20
(41 days, within 56), final payment 480000. FA-2 corrections
schedule, EGP 300000, submitted 2027-01-15, response
2027-03-20 (64 days, 8 days after the 56-day deadline
2027-03-12). FA-3 PM decided after resubmission, EGP 100000,
decided 300000. FA-4 awaiting, USD 5000. FA-5 awaiting, EGP 0
typed, submitted 2027-02-05 after DLP end 2027-02-01, named
late. Standing 5, awaiting 2, certified 1, corrections 1,
pm_decided 1, claimed EGP 900000 / USD 5000, final EGP 780000.
Cancel FA-5: standing 4, awaiting 1; restore back. Correct
FA-4 to certified USD 4500: certified 2, awaiting 1, final
USD 4500, history keeps awaiting.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

AWAITING = {
    "response_state": ["awaiting"],
    "response_date": [""],
    "dlc_reference": [""],
    "final_amount": [""],
    "schedule_reference": [""],
    "schedule_scope": [""],
    "resubmitted_date": [""],
    "payment_certificate_reference": [""],
}


class FinalAccounts2363Test(unittest.TestCase):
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
            "reference": ["FA-1"],
            "submitted_date": ["2027-01-10"],
            "dlp_end_date": ["2027-02-01"],
            "claimed_amount": ["500000"],
            "currency": ["EGP"],
            "response_state": ["certified"],
            "response_date": ["2027-02-20"],
            "dlc_reference": ["DLC-1 as typed"],
            "final_amount": ["480000"],
            "schedule_reference": [""],
            "schedule_scope": [""],
            "resubmitted_date": [""],
            "payment_certificate_reference": [""],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/final-accounts", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/final-accounts/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def seed(self):
        rows = [
            {},
            {
                "reference": ["FA-2"],
                "submitted_date": ["2027-01-15"],
                "claimed_amount": ["300000"],
                "response_state": ["corrections_schedule"],
                "response_date": ["2027-03-20"],
                "dlc_reference": [""],
                "final_amount": [""],
                "schedule_reference": ["SCH-2 as typed"],
                "schedule_scope": ["Reprice VO-7 and add retention release as typed"],
            },
            {
                "reference": ["FA-3"],
                "submitted_date": ["2027-01-05"],
                "dlp_end_date": ["2027-01-20"],
                "claimed_amount": ["100000"],
                "response_state": ["pm_decided"],
                "response_date": ["2027-03-10"],
                "dlc_reference": [""],
                "final_amount": ["300000"],
                "resubmitted_date": ["2027-03-01"],
                "payment_certificate_reference": ["PC-FINAL as typed"],
            },
            {
                "reference": ["FA-4"],
                "claimed_amount": ["5000"],
                "currency": ["USD"],
                **AWAITING,
            },
            {
                "reference": ["FA-5"],
                "submitted_date": ["2027-02-05"],
                "claimed_amount": ["0"],
                **AWAITING,
            },
        ]
        for row in rows:
            status, _, payload, _ = self.create(**row)
            self.assertEqual(status, 303, payload.decode())

    def totals(self):
        return self.store.final_account_totals(self.cid)

    def test_hand_calc_cancel_restore_correct(self):
        self.seed()
        totals = self.totals()
        self.assertEqual(totals["standing"], 5)
        self.assertEqual(totals["awaiting"], 2)
        self.assertEqual(totals["certified"], 1)
        self.assertEqual(totals["corrections_schedule"], 1)
        self.assertEqual(totals["pm_decided"], 1)
        self.assertEqual(totals["submitted_late"], 1)
        self.assertEqual(totals["response_late"], 1)
        self.assertEqual(
            totals["claimed_by_currency"],
            {"EGP": Decimal("900000"), "USD": Decimal("5000")},
        )
        self.assertEqual(totals["final_by_currency"], {"EGP": Decimal("780000")})
        rows = self.store.list_final_accounts(self.cid)
        by_ref = {r["reference"]: r for r in rows}
        status, _, payload, _ = self.act(by_ref["FA-5"]["id"], "cancel", reason="account withdrawn")
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual((totals["standing"], totals["awaiting"]), (4, 1))
        status, _, payload, _ = self.act(by_ref["FA-5"]["id"], "restore", reason="account reinstated")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals()["standing"], 5)
        status, _, payload, _ = self.act(
            by_ref["FA-4"]["id"],
            "correct",
            response_state="certified",
            response_date="2027-02-25",
            dlc_reference="DLC-4 as typed",
            final_amount="4500",
            schedule_reference="",
            schedule_scope="",
            resubmitted_date="",
            payment_certificate_reference="",
            reason="PM certified correct and complete",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.totals()
        self.assertEqual((totals["certified"], totals["awaiting"]), (2, 1))
        self.assertEqual(totals["final_by_currency"]["USD"], Decimal("4500"))
        row = self.store.get_final_account(by_ref["FA-4"]["id"])
        self.assertIn("awaiting", row["history"])
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/final-accounts")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("GCC 59.1", text)
        self.assertIn("56", text)
        self.assertIn("FA-2", text)
        self.assertIn("8 days after", text)
        self.assertIn("after the end of the Defects Liability Period", text)

    def test_refusals_store_nothing(self):
        self.seed()
        cases = [
            {"reference": [" fa-1 "]},
            {"reference": ["FA-9"], "submitted_date": [""]},
            {"reference": ["FA-9"], "dlp_end_date": [""]},
            {"reference": ["FA-9"], "claimed_amount": [""]},
            {"reference": ["FA-9"], "claimed_amount": ["-5"]},
            {"reference": ["FA-9"], "currency": [""]},
            {"reference": ["FA-9"], "response_state": [""]},
            {"reference": ["FA-9"], **AWAITING, "response_date": ["2027-02-01"]},
            {"reference": ["FA-9"], **AWAITING, "final_amount": ["10"]},
            {"reference": ["FA-9"], "response_date": ["2027-01-09"]},
            {"reference": ["FA-9"], "dlc_reference": [""]},
            {"reference": ["FA-9"], "final_amount": [""]},
            {"reference": ["FA-9"], "final_amount": ["-1"]},
            {"reference": ["FA-9"], "schedule_reference": ["typed"]},
            {
                "reference": ["FA-9"],
                "response_state": ["corrections_schedule"],
                "dlc_reference": [""],
                "final_amount": [""],
                "schedule_reference": ["SCH-9 as typed"],
                "schedule_scope": [""],
            },
            {
                "reference": ["FA-9"],
                "response_state": ["pm_decided"],
                "dlc_reference": [""],
                "resubmitted_date": [""],
                "payment_certificate_reference": ["PC-9 as typed"],
            },
            {
                "reference": ["FA-9"],
                "response_state": ["pm_decided"],
                "dlc_reference": [""],
                "response_date": ["2027-02-01"],
                "resubmitted_date": ["2027-02-02"],
                "payment_certificate_reference": ["PC-9 as typed"],
            },
            {
                "reference": ["FA-9"],
                "response_state": ["pm_decided"],
                "dlc_reference": [""],
                "resubmitted_date": ["2027-02-01"],
                "payment_certificate_reference": [""],
            },
        ]
        for case in cases:
            status, _, payload, _ = self.create(**case)
            self.assertEqual(status, 400, (case, payload.decode()))
        self.assertEqual(self.totals()["standing"], 5)

    def test_no_token_refused(self):
        status, _, _, _ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/final-accounts",
            {"reference": ["FA-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

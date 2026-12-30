"""A route id beyond SQLite's int64 range is a named 404, not a 500.

An id such as 99999999999999999999 in a contract, claim,
subcontractor or variation URL reached SQLite, which raised an
unhandled OverflowError ("Python int too large to convert to SQLite
INTEGER") — a 500 or a dropped connection on the real server, on
GET pages and on POST actions alike.  No record can ever carry such
an id, so every id route answers the same named not-found as an
ordinary missing record, and nothing is saved.  The largest int64
id itself is still an ordinary missing record.
"""

import unittest

from claimward.store import Store
from claimward.web import App

HUGE = "99999999999999999999"  # > 2**63 - 1
MAX_INT64 = "9223372036854775807"
OVER_INT64 = "9223372036854775808"

GET_PATHS = [
    "/contracts/{id}",
    "/contracts/{id}/claims/new",
    "/contracts/{id}/settings",
    "/contracts/{id}/subcontractors",
    "/contracts/{id}/claim-events",
    "/contracts/{id}/final-checklist",
    "/claims/{id}",
    "/claims/{id}/print",
    "/claims/{id}/export.csv",
    "/claims/{id}/claimed",
    "/claims/{id}/certified",
    "/claims/{id}/claimed.csv",
    "/claims/{id}/certified.csv",
    "/subcontractors/{id}",
    "/subclaims/{id}",
]

POST_PATHS = [
    "/contracts/{id}/import-boq",
    "/contracts/{id}/import-boq/confirm",
    "/contracts/{id}/variations",
    "/variations/{id}/approve",
    "/variations/{id}/withdraw",
    "/variations/{id}/amend",
    "/contracts/{id}/claims",
    "/contracts/{id}/check-measurements",
    "/claims/{id}/quantities",
    "/claims/{id}/import-measurements",
    "/claims/{id}/measurement-sheets",
    "/claims/{id}/submit",
    "/claims/{id}/deductions",
    "/claims/{id}/certify",
    "/contracts/{id}/import-variation",
    "/contracts/{id}/reverse-boq",
    "/contracts/{id}/settings",
    "/claims/{id}/cancel",
    "/claims/{id}/supersede",
    "/claims/{id}/unsubmit",
    "/claims/{id}/return",
    "/claims/{id}/undo-return",
    "/claims/{id}/rework",
    "/contracts/{id}/subcontractors",
    "/subcontractors/{id}/delete",
    "/subcontractors/{id}/items",
    "/subcontractors/{id}/claims",
    "/subclaims/{id}/quantities",
    "/subclaims/{id}/deductions",
    "/subclaims/{id}/submit",
    "/subclaims/{id}/certify",
    "/subclaims/{id}/withdraw",
    "/subclaims/{id}/supersede",
    "/subclaims/{id}/cancel",
    "/subclaims/{id}/payments",
    "/contracts/{id}/claim-events",
    "/claim-events/{id}/lines",
    "/claim-events/{id}/decide",
    "/claim-events/{id}/withdraw",
    "/claim-events/{id}/reopen",
    "/contracts/{id}/final-checklist/general",
    "/contracts/{id}/payments",
    "/contracts/{id}/archive",
    "/contracts/{id}/delete",
]

# Routes carrying two ids: the huge one in either position.
TWO_ID_POST_PATHS = [
    "/contracts/{id}/items/1/delete",
    "/contracts/1/items/{id}/delete",
    "/claims/{id}/deductions/1/delete",
    "/claims/1/deductions/{id}/delete",
    "/claims/{id}/measurement-sheets/1/delete",
    "/claims/1/measurement-sheets/{id}/delete",
    "/subcontractors/{id}/items/1/delete",
    "/subcontractors/1/items/{id}/delete",
    "/subclaims/{id}/deductions/1/delete",
    "/subclaims/1/deductions/{id}/delete",
    "/subclaims/{id}/payments/1/reverse",
    "/subclaims/1/payments/{id}/reverse",
    "/contracts/{id}/payments/1/reverse",
    "/contracts/1/payments/{id}/reverse",
    "/contracts/{id}/payments/1/correct",
    "/contracts/1/payments/{id}/correct",
]


class HugeId590Fix597Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path):
        return self.app.handle("POST", path, {"csrf_token": [self.app.csrf_token]})

    def assert_named_404(self, method, path):
        if method == "GET":
            status, _, payload, _ = self.app.handle("GET", path)
        else:
            status, _, payload, _ = self.post(path)
        body = payload.decode()
        self.assertEqual(status, 404, (method, path, body))
        self.assertIn("not found", body, (method, path, body))

    def test_huge_id_get_routes_named_404(self):
        for template in GET_PATHS:
            with self.subTest(path=template):
                self.assert_named_404("GET", template.format(id=HUGE))

    def test_huge_id_post_routes_named_404_nothing_saved(self):
        for template in POST_PATHS + TWO_ID_POST_PATHS:
            with self.subTest(path=template):
                self.assert_named_404("POST", template.format(id=HUGE))
        self.assertEqual(self.store.list_contracts(), [])

    def test_int64_boundary(self):
        # The largest storable id is an ordinary missing record...
        self.assert_named_404("GET", f"/contracts/{MAX_INT64}")
        self.assert_named_404("POST", f"/claims/{MAX_INT64}/submit")
        # ...and one past it must not reach SQLite either.
        self.assert_named_404("GET", f"/contracts/{OVER_INT64}")
        self.assert_named_404("POST", f"/claims/{OVER_INT64}/submit")

    def test_leading_zeros_and_absurd_length(self):
        self.assert_named_404("GET", f"/contracts/000{HUGE}")
        self.assert_named_404("GET", "/contracts/" + "9" * 5000)
        self.assert_named_404("POST", "/claims/" + "9" * 5000 + "/cancel")


if __name__ == "__main__":
    unittest.main()

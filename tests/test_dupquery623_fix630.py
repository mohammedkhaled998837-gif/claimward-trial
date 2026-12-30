"""A query parameter sent twice with conflicting values must be
refused naming the parameter, never silently first-wins.

GET /portfolio?as_of=2027-02-01&as_of=2099-01-01 showed the
portfolio "as of 2027-02-01" and dropped the second date unnamed,
so the numbers on screen were for a date the address itself also
contradicted.  Every query parameter is single-valued (as_of, fy,
period, archived, the saved/imported notices), so a repeated
parameter carrying two different values is ambiguous input of the
same class as a duplicate form field: the request is refused
naming each such parameter and its conflicting values.  A repeat
carrying the identical value is unambiguous and still works, and
a single blank value keeps meaning "not chosen".
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class DuplicateQuery623Fix630Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def get(self, path):
        return self.app.handle("GET", path)

    def test_conflicting_as_of_refused_naming_both_values(self):
        status, _, payload, _ = self.get("/portfolio?as_of=2027-02-01&as_of=2099-01-01")
        self.assertEqual(status, 400, payload.decode())
        text = payload.decode()
        self.assertIn("as_of", text)
        self.assertIn("2027-02-01", text)
        self.assertIn("2099-01-01", text)

    def test_every_conflicting_parameter_named_at_once(self):
        status, _, payload, _ = self.get("/report?fy=2027&fy=2028&period=annual&period=monthly")
        self.assertEqual(status, 400, payload.decode())
        text = payload.decode()
        for name in ("fy", "period"):
            self.assertIn(name, text)
        for value in ("2027", "2028", "annual", "monthly"):
            self.assertIn(value, text)

    def test_blank_against_a_value_is_a_conflict(self):
        status, _, payload, _ = self.get("/portfolio?as_of=&as_of=2027-02-01")
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("as_of", payload.decode())
        self.assertIn("2027-02-01", payload.decode())

    def test_identical_repeat_is_unambiguous_and_works(self):
        status, _, payload, _ = self.get("/portfolio?as_of=2027-02-01&as_of=2027-02-01")
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("2027-02-01", payload.decode())

    def test_single_blank_value_still_means_not_chosen(self):
        status, _, payload, _ = self.get("/portfolio?as_of=")
        self.assertEqual(status, 200, payload.decode())

    def test_conflicting_query_on_post_refused_nothing_saved(self):
        form = dict(CONTRACT_FORM)
        form["csrf_token"] = [self.app.csrf_token]
        status, _, payload, _ = self.app.handle("POST", "/contracts?as_of=2027-02-01&as_of=2099-01-01", form)
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("as_of", payload.decode())
        self.assertEqual(self.store.list_contracts(), [])


if __name__ == "__main__":
    unittest.main()

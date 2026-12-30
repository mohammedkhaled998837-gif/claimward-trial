"""Bad fiscal-year / period report parameters.

GET /report?fy=99999 and fy=-5 crashed the connection with an
unhandled ValueError in _fiscal_period; fy=garbage and
period=garbage/Q9 silently returned 200 as if nothing was wrong.
Every bad value must be a named 400; a real fiscal year and period
keep working, and no fy at all still just asks for one.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Fy283Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        form = dict(CONTRACT_FORM)
        form["csrf_token"] = [self.app.csrf_token]
        status, _, payload, _ = self.app.handle("POST", "/contracts", form, None)
        self.assertEqual(status, 303, payload.decode())

    def tearDown(self):
        self.store.close()

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    def test_out_of_range_fy_named_400_not_crash(self):
        for fy in ("99999", "-5", "0", "10000", "9999"):
            status, _, payload, _ = self.get(f"/report?fy={fy}")
            self.assertEqual(status, 400, (fy, payload.decode()))
            self.assertIn(fy, payload.decode(), fy)
            self.assertIn("fiscal year", payload.decode().lower(), fy)

    def test_garbage_fy_named_400_not_silent_200(self):
        for fy in ("garbage283", "2027.5", "2_027"):
            status, _, payload, _ = self.get(f"/report?fy={fy}")
            self.assertEqual(status, 400, (fy, payload.decode()))
            self.assertIn(fy, payload.decode(), fy)

    def test_garbage_period_named_400_not_silent_annual(self):
        for period in ("garbage283", "Q9", "q5"):
            status, _, payload, _ = self.get(f"/report?fy=2027&period={period}")
            self.assertEqual(status, 400, (period, payload.decode()))
            self.assertIn(period, payload.decode(), period)

    def test_valid_fy_and_period_still_work(self):
        for path in ("/report?fy=2027", "/report?fy=2027&period=q1", "/report?fy=2027&period=annual", "/report"):
            status, _, payload, _ = self.get(path)
            self.assertEqual(status, 200, (path, payload.decode()))


if __name__ == "__main__":
    unittest.main()

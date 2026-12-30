"""One contract, one full week, through the screen.

Hand calculation (done before the program is asked):
BOQ A 100x1000 + B 200x500 + C 50x2000 = 300,000. Retention 5%
released in full at final; advance 10% = 30,000 recovered at 10% of
gross; delay damages 1,000/day.
Claim 1: A40 B100 C10 -> gross 110,000, retention 5,500, advance
recovery 11,000, net 93,500. Partial payment 50,000; a 10,000 payment
is recorded then reversed, so active paid stays 50,000 and claim 1
still owes 43,500.
Approved VO-01 adds D 100x300 = 30,000 (revised 330,000); unapproved
VO-02 is withdrawn and never enters the money.
Final claim 2: a measurement file first says B90, the corrected file
says A60 B100 C40 D100. Cumulative A100 B200 C50 D100, gross
cumulative 330,000, gross current 220,000. A consultant deduction of
10 of B is recorded then deleted before certification. Retention
withheld 11,000 and released 16,500 (held 0); advance recovery capped
at the remaining 19,000 (balance 0); delay 2 days = 2,000.
Final net 220,000 - 11,000 + 16,500 - 19,000 - 2,000 = 204,500.
Total certified net 298,000 = 330,000 - 30,000 advance - 2,000 damages.
Last payment 200,000 (claim 1: 43,500, claim 2: 156,500) leaves
active paid 250,000 and 48,000 still due on the final claim. The
reversed 10,000 counts nowhere.
"""

import json
import unittest

from claimward.domain import from_jsonable
from claimward.store import Store
from claimward.web import App
from tests.week_claims import WeekClaimsPhase
from tests.week_registers import WeekRegistersPhase
from tests.week_site import WeekSitePhase


class WeekTest(WeekClaimsPhase, WeekSitePhase, WeekRegistersPhase, unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def ok(self, path, form=None, files=None):
        status, _, payload, headers = self.post(path, form, files)
        self.assertEqual(status, 303, payload.decode())
        return headers

    def summary(self, claim_id):
        claim = self.store.get_claim(claim_id)
        return from_jsonable(json.loads(claim["certified_snapshot_json"]))["summary"]

    def test_one_contract_one_week(self):
        cid, claim2 = self.week_claims_phase()
        self.week_site_phase(cid, claim2)
        self.week_registers_phase(cid, claim2)


if __name__ == "__main__":
    unittest.main()

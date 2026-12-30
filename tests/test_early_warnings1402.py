"""Early warning register (SPD GCC 35).

Hand figures: EW-1402 delay warning 2027-02-01, estimate requested
2027-02-03, estimate 2027-02-10: price effect +45,000 EGP, delay
12 days. EW-1402B price warning estimate +5,000 EGP, delay 0.
Standing estimated price exposure EGP 45,000+5,000 = 50,000.00.
EW-1402C requested 2027-02-05, no estimate: at as_of 2027-02-15 it
has awaited an estimate 10 days.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class EarlyWarnings1402Test(unittest.TestCase):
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
            "reference": ["EW-1402"],
            "effect_kind": ["delay"],
            "warned_date": ["2027-02-01"],
            "description": ["Rock1402 may delay foundations"],
            "estimate_requested_date": ["2027-02-03"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/early-warnings", form)

    def test_register_estimate_exposure_and_awaiting(self):
        status, _, payload, _ = self.record()
        self.assertEqual(status, 303, payload.decode())
        wid = self.store.list_early_warnings(self.cid)[0]["id"]
        # duplicate identity variant refused, nothing stored
        status, _, payload, _ = self.record(reference=[" ew\u2060-1402 "])
        self.assertEqual(status, 400)
        self.assertIn("EW-1402", payload.decode())
        self.assertEqual(len(self.store.list_early_warnings(self.cid)), 1)
        # estimate before the warning refused
        status, _, payload, _ = self.post(
            f"/early-warnings/{wid}/estimate",
            {
                "estimate_date": ["2027-01-31"],
                "estimate_price_effect": ["45000"],
                "estimate_currency": ["EGP"],
                "estimate_delay_days": ["12"],
            },
        )
        self.assertEqual(status, 400)
        self.assertIn("2027-02-01", payload.decode())
        status, _, payload, _ = self.post(
            f"/early-warnings/{wid}/estimate",
            {
                "estimate_date": ["2027-02-10"],
                "estimate_price_effect": ["45000"],
                "estimate_currency": ["EGP"],
                "estimate_delay_days": ["12"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.record(
            reference=["EW-1402B"],
            effect_kind=["price"],
            description=["Steel1402 price rise"],
            estimate_requested_date=[""],
        )
        wid_b = self.store.list_early_warnings(self.cid)[1]["id"]
        self.post(
            f"/early-warnings/{wid_b}/estimate",
            {
                "estimate_date": ["2027-02-11"],
                "estimate_price_effect": ["5000"],
                "estimate_currency": ["EGP"],
                "estimate_delay_days": ["0"],
            },
        )
        self.record(
            reference=["EW-1402C"],
            effect_kind=["quality"],
            description=["Curing1402 quality risk"],
            estimate_requested_date=["2027-02-05"],
        )
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/early-warnings?as_of=2027-02-15")
        self.assertEqual(status, 200, payload.decode())
        text = payload.decode()
        self.assertIn("50,000.00", text)
        self.assertIn("awaiting estimate 10 days", text)
        self.assertIn("12", text)
        # PM instruction recorded, then withdrawn with reason
        status, _, payload, _ = self.post(
            f"/early-warnings/{wid}/instruction",
            {"instruction_reference": ["INS-1402"], "instruction_date": ["2027-02-12"]},
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/early-warnings/{wid}/withdraw-instruction", {"reason": ["superseded1402"]})
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_early_warning(wid)
        self.assertEqual(row["instruction_reference"], "")
        self.assertIn("INS-1402", row["history"])
        # cancel removes it from exposure; restore brings it back
        self.post(f"/early-warnings/{wid_b}/cancel", {"reason": ["gone1402"]})
        _, _, payload, _ = self.get(f"/contracts/{self.cid}/early-warnings")
        self.assertIn("45,000.00", payload.decode())
        self.post(f"/early-warnings/{wid_b}/restore", {"reason": ["back1402"]})
        _, _, payload, _ = self.get(f"/contracts/{self.cid}/early-warnings")
        self.assertIn("50,000.00", payload.decode())

    def test_blank_and_unselected_refused_nothing_stored(self):
        for over in (
            {"effect_kind": [""]},
            {"description": [""]},
            {"warned_date": [""]},
            {"reference": [""]},
        ):
            status, _, _, _ = self.record(**over)
            self.assertEqual(status, 400, over)
        self.assertEqual(self.store.list_early_warnings(self.cid), [])

    def test_archived_contract_refuses(self):
        self.record()
        wid = self.store.list_early_warnings(self.cid)[0]["id"]
        self.store.set_archived(self.cid, True, "done1402")
        status, _, payload, _ = self.record(reference=["EW-1402X"])
        self.assertEqual(status, 400)
        self.assertIn("archiv", payload.decode().lower())
        status, _, _, _ = self.post(f"/early-warnings/{wid}/cancel", {"reason": ["x1402"]})
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()

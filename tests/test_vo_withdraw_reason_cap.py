"""README month step 4: withdrawing a variation order needs a written
reason, and every other written reason in the program is refused past
50,000 characters naming the actual length.  The withdrawal reason
must not be the one unbounded text that lands in the money record and
the audit trail through a paste accident.

Hand calc: contract 300,000 (shared fixture).  Approved VO adds
V1045 10x1000 = 10,000, revised 310,000.  Withdrawing with a
50,001-character reason must refuse naming 50001 and change nothing
(VO still applied, revised still 310,000); exactly 50,000 characters
is the limit itself and withdraws, revised back to 300,000.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class VoWithdrawReasonCapTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def contract_with_vo(self):
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        contract_id = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, *_ = self.post(f"/contracts/{contract_id}/import-boq/confirm", {"preview_id": [preview_id]})
        self.assertEqual(status, 303)
        status, _, payload, _ = self.post(
            f"/contracts/{contract_id}/variations",
            {
                "number": ["VO-1045"],
                "title": ["عزل إضافي"],
                "approved": ["yes"],
                "approval_date": ["2027-01-15"],
                "approval_ref": ["REF-1045"],
                "lines": ["V1045, عزل, m2, 10, 1000"],
                "vo_resolution": ["rate_change"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        vo = next(v for v in self.store.list_variations(contract_id) if v["number"] == "VO-1045")
        return contract_id, vo

    def test_withdraw_reason_over_cap_refused_named_nothing_changes(self):
        contract_id, vo = self.contract_with_vo()
        status, _, payload, _ = self.post(f"/variations/{vo['id']}/withdraw", {"withdraw_reason": ["س" * 50001]})
        self.assertEqual(status, 400, payload.decode()[:400])
        self.assertIn("50001", payload.decode())
        after = next(v for v in self.store.list_variations(contract_id) if v["id"] == vo["id"])
        self.assertFalse(after["withdrawn"])
        self.assertTrue(after["applied"])

    def test_withdraw_reason_at_cap_withdraws(self):
        contract_id, vo = self.contract_with_vo()
        status, _, payload, _ = self.post(f"/variations/{vo['id']}/withdraw", {"withdraw_reason": ["ص" * 50000]})
        self.assertEqual(status, 303, payload.decode()[:400])
        after = next(v for v in self.store.list_variations(contract_id) if v["id"] == vo["id"])
        self.assertTrue(after["withdrawn"])
        self.assertEqual(len(after["withdrawn_reason"]), 50000)

    def test_store_withdraw_reason_over_cap_refused(self):
        contract_id, vo = self.contract_with_vo()
        with self.assertRaises(ValueError) as ctx:
            self.store.withdraw_variation(vo["id"], "z" * 50001)
        self.assertIn("50001", str(ctx.exception))
        after = next(v for v in self.store.list_variations(contract_id) if v["id"] == vo["id"])
        self.assertFalse(after["withdrawn"])
        self.assertTrue(after["applied"])


if __name__ == "__main__":
    unittest.main()

"""An archived contract must not operate at all: approved VO, BOQ
import preview+confirm, subcontractor, claim event, settings change,
quantities update, submit and certify must not succeed while
archived=1,
hidden from the portfolio.  Every one must be refused by name with
nothing saved; unarchiving (the screen correction path) makes the
same actions work again.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

SUB_FORM = {
    "code": ["SUB380"],
    "name_ar": ["باطن 380"],
    "name_en": ["Sub 380"],
    "scope_ar": ["أساسات"],
    "scope_en": ["foundations"],
    "currency": ["EGP"],
    "due_rule": ["after_certification"],
    "retention_release": ["full_at_final"],
    "rounding_rule": ["line_half_up_2"],
    "interest_basis": ["none380"],
    "delay_damages": ["none380"],
    "tax_withholding": ["none380"],
    "completion_date": ["2027-05-31"],
    "defects_end_date": ["2028-05-31"],
    "negative_net_rule": ["refuse_certification"],
    "due_days": ["14"],
    "retention_pct": ["5"],
    "advance_amount": ["0"],
    "advance_recovery_pct": ["0"],
    "stated_price": ["1000"],
    "tax_pct": ["0"],
    "delay_damages_amount": ["0"],
    "overpayment_rule": [""],
}

EVENT_FORM = {
    "number": ["EV380"],
    "title_ar": ["حدث 380"],
    "title_en": ["Event 380"],
    "cause": ["تأخير"],
    "event_start": ["2027-01-05"],
    "event_end": ["2027-01-20"],
    "notice_date": ["2027-01-10"],
    "notice_reference": ["N380"],
    "notice_window_days": ["14"],
    "eot_days_claimed": ["15"],
    "notice_before_event_rule": [""],
}

VO_FORM = {
    "number": ["VO380"],
    "title": ["أمر على مؤرشف"],
    "approved": ["yes"],
    "approval_date": ["2027-03-01"],
    "approval_ref": ["REF380"],
    "lines": ["A,extra,m3,5,1000"],
}


class Archive380Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        preview = self.preview(BOQ_CSV)
        self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})
        self.ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}
        # BOQ preview pending (confirm attack) is created before any
        # claim is submitted: after submission a further BOQ file is
        # refused as new scope outside an approved variation order.
        # Claim 1 submitted before archiving (certify attack), claim 2
        # draft (quantities/submit attacks).
        self.pending_preview = self.preview(b"code,description,unit,qty,rate\nZ380,new item,m,1,100\n")
        self.claim1 = self.make_claim("2027-01-01", "2027-01-31", "5")
        status, _, payload, _ = self.post(f"/claims/{self.claim1}/submit", {"submitted_date": ["2027-01-31"]})
        self.assertEqual(status, 303, payload.decode())
        self.claim2 = self.make_claim("2027-02-01", "2027-02-28", "8")
        self.archive()

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def preview(self, data):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq", {"encoding": ["utf-8"]}, files={"boq_file": ("boq.csv", data)}
        )
        self.assertEqual(status, 200, payload.decode())
        return payload.decode().split("name='preview_id' value='")[1].split("'")[0]

    def make_claim(self, period_from, period_to, qty):
        form = {
            "period_from": [period_from],
            "period_to": [period_to],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{self.ids['A']}": [qty],
            f"current_{self.ids['B']}": ["0"],
            f"current_{self.ids['C']}": ["0"],
        }
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        return int(headers["Location"].rsplit("/", 1)[1].split("?")[0])

    def archive(self, flag="1", reason="أرشفة 380"):
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/archive", {"archived": [flag], "reason": [reason]})
        self.assertEqual(status, 303, payload.decode())

    def assert_refused_archived(self, response):
        status, _, payload, _ = response
        text = payload.decode()
        self.assertEqual(status, 400, text)
        self.assertIn("archived", text)
        self.assertIn("Nothing was saved", text)

    def test_archived_contract_refuses_every_operation(self):
        cid = self.cid
        # Approved VO create.
        self.assert_refused_archived(self.post(f"/contracts/{cid}/variations", VO_FORM))
        self.assertEqual(self.store.list_variations(cid), [])
        # BOQ import preview and confirm of a pre-archive preview.
        self.assert_refused_archived(
            self.post(
                f"/contracts/{cid}/import-boq",
                {"encoding": ["utf-8"]},
                files={"boq_file": ("z.csv", b"code,description,unit,qty,rate\nY380,other,m,1,100\n")},
            )
        )
        self.assert_refused_archived(
            self.post(f"/contracts/{cid}/import-boq/confirm", {"preview_id": [self.pending_preview]})
        )
        self.assertEqual([i["code"] for i in self.store.list_items(cid)], ["A", "B", "C"])
        # Subcontractor and claim event create.
        self.assert_refused_archived(self.post(f"/contracts/{cid}/subcontractors", SUB_FORM))
        self.assertEqual(self.store.list_subcontracts(cid), [])
        self.assert_refused_archived(self.post(f"/contracts/{cid}/claim-events", EVENT_FORM))
        self.assertEqual(self.store.list_claim_events(cid), [])
        # Settings change retention 5 -> 9.
        settings = dict(CONTRACT_FORM, retention_pct=["9"], confirm_settings_history_change=["1"])
        self.assert_refused_archived(self.post(f"/contracts/{cid}/settings", settings))
        self.assertEqual(str(self.store.get_contract(cid)["retention_pct"]), "5")
        # Quantities update on the existing draft.
        qty_form = {
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            "completion_certificate_date": [""],
            f"current_{self.ids['A']}": ["9"],
            f"current_{self.ids['B']}": ["0"],
            f"current_{self.ids['C']}": ["0"],
        }
        self.assert_refused_archived(self.post(f"/claims/{self.claim2}/quantities", qty_form))
        self.assertEqual(self.store.claim_quantities(self.claim2)[self.ids["A"]], Decimal("8"))
        # Certify the submitted claim.
        self.assert_refused_archived(self.post(f"/claims/{self.claim1}/certify", {"certificate_date": ["2027-02-05"]}))
        self.assertEqual(self.store.get_claim(self.claim1)["status"], "submitted")
        # Unarchive, certify claim 1 for real (claims move in order),
        # archive again, then submit of the draft is refused archived.
        self.archive("0", "رجوع 380")
        status, _, payload, _ = self.post(f"/claims/{self.claim1}/certify", {"certificate_date": ["2027-02-05"]})
        self.assertEqual(status, 303, payload.decode())
        self.archive()
        self.assert_refused_archived(self.post(f"/claims/{self.claim2}/submit", {"submitted_date": ["2027-02-28"]}))
        self.assertEqual(self.store.get_claim(self.claim2)["status"], "draft")
        # Store guards too: no side path operates on an archived
        # contract.
        for call in (
            lambda: self.store.create_variation(
                cid,
                "VO380S",
                "t",
                True,
                "2027-03-01",
                "R",
                [{"code": "A", "description": "", "unit": "", "qty_delta": Decimal("1"), "rate": None}],
            ),
            lambda: self.store.update_contract_settings(cid, {"retention_pct": "9"}),
            lambda: self.store.set_claim_status(self.claim2, "submitted"),
            lambda: self.store.create_subcontract(cid, {}),
            lambda: self.store.create_claim_event(cid, {}),
        ):
            with self.assertRaises(ValueError) as ctx:
                call()
            self.assertIn("archived", str(ctx.exception))

    def test_unarchive_makes_same_actions_work_again(self):
        self.assert_refused_archived(self.post(f"/contracts/{self.cid}/variations", VO_FORM))
        self.archive("0", "رجوع 380")
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/variations", VO_FORM)
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_variations(self.cid)), 1)
        settings = dict(CONTRACT_FORM, retention_pct=["9"], confirm_settings_history_change=["1"])
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/settings", settings)
        self.assertEqual(status, 200, payload.decode())
        self.assertEqual(str(self.store.get_contract(self.cid)["retention_pct"]), "9")
        status, _, payload, _ = self.post(f"/claims/{self.claim1}/certify", {"certificate_date": ["2027-02-05"]})
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.post(f"/claims/{self.claim2}/submit", {"submitted_date": ["2027-02-28"]})
        self.assertEqual(status, 303, payload.decode())


if __name__ == "__main__":
    unittest.main()

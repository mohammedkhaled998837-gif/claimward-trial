"""Final account checklist (design: docs/price-claims-payment.md §4).

Nothing pre-ticked; done needs evidence+date, not-applicable needs reason,
reopen needs reason and history is kept. SPD 56-day clock named.
"""

import html.parser
import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM


class _PreTickedParser(html.parser.HTMLParser):
    """Elements only: script text is never read as markup."""

    def __init__(self) -> None:
        super().__init__()
        self.pre_ticked: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        names = {name for name, _ in attrs}
        if tag == "input" and "checked" in names:
            self.pre_ticked.append(f"input {dict(attrs).get('name', '')} checked")
        if tag == "option" and "selected" in names:
            self.pre_ticked.append(f"option {dict(attrs).get('value', '')} selected")


def assert_nothing_pre_ticked(test: unittest.TestCase, text: str) -> None:
    parser = _PreTickedParser()
    parser.feed(text)
    test.assertEqual(parser.pre_ticked, [])


class FinalChecklistTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, _, headers = self.post("/contracts", CONTRACT_FORM)
        self.assertEqual(status, 303)
        self.cid = int(headers["Location"].rsplit("/", 1)[1])

    def post(self, path, form):
        form = dict(form)
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, None)

    def page(self, query=""):
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}/final-checklist{query}", {}, None)
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def test_nothing_pre_ticked_and_closing_numbers_need_as_of(self):
        text = self.page()
        self.assertIn("Final account checklist", text)
        self.assertIn("0/13", text)
        assert_nothing_pre_ticked(self, text)
        self.assertIn("Choose an as-of date", text)
        text = self.page("?as_of=2027-05-15")
        # contract 300,000, nothing certified/paid yet: identity shown
        self.assertIn("300,000.00", text)
        self.assertIn("paid + outstanding", text)

    def test_pre_ticked_check_fails_on_checked_or_selected(self):
        text = self.page()
        with self.assertRaises(AssertionError):
            assert_nothing_pre_ticked(self, text.replace("<input", "<input checked", 1))
        with self.assertRaises(AssertionError):
            assert_nothing_pre_ticked(self, text.replace("<option", "<option selected", 1))
        # The close-guard script mentioning checked is not an element.
        assert_nothing_pre_ticked(self, text + "<script>el.checked</script>")

    def test_done_needs_evidence_and_date_na_needs_reason(self):
        url = f"/contracts/{self.cid}/final-checklist/quantities"
        status, _, payload, _ = self.post(
            url, {"status": ["done"], "evidence_ref": [""], "recorded_date": [""], "reason": [""]}
        )
        self.assertIn("evidence", payload.decode())
        self.assertIn("date", payload.decode())
        status, _, payload, _ = self.post(
            url, {"status": ["not_applicable"], "evidence_ref": [""], "recorded_date": ["2027-05-01"], "reason": [""]}
        )
        self.assertIn("reason", payload.decode())
        self.assertIn("0/13", self.page())

    def test_mark_reopen_history_and_spd_56_day_clock(self):
        url = f"/contracts/{self.cid}/final-checklist/final_account"
        status, _, payload, _ = self.post(
            url,
            {
                "status": ["done"],
                "evidence_ref": ["FA-2027-01"],
                "recorded_date": ["2027-04-01"],
                "reason": [""],
                "pm_response_kind": [""],
                "pm_response_date": [""],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        text = self.page("?as_of=2027-05-15")
        self.assertIn("1/13", text)
        self.assertIn("FA-2027-01", text)
        # 2027-04-01 + 56 days = 2027-05-27; 12 days left at 2027-05-15
        self.assertIn("2027-05-27", text)
        self.assertIn("12", text)
        # PM schedule of corrections recorded, before submission refused
        status, _, payload, _ = self.post(
            url,
            {
                "status": ["done"],
                "evidence_ref": ["FA-2027-01"],
                "recorded_date": ["2027-04-01"],
                "reason": [""],
                "pm_response_kind": ["corrections"],
                "pm_response_date": ["2027-03-01"],
            },
        )
        self.assertIn("before", payload.decode())
        status, _, payload, _ = self.post(
            url,
            {
                "status": ["done"],
                "evidence_ref": ["FA-2027-01"],
                "recorded_date": ["2027-04-01"],
                "reason": [""],
                "pm_response_kind": ["corrections"],
                "pm_response_date": ["2027-05-20"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        # reopen with reason; history keeps the evidence
        status, _, payload, _ = self.post(
            url,
            {
                "status": ["open"],
                "evidence_ref": [""],
                "recorded_date": ["2027-05-21"],
                "reason": ["corrections not yet resubmitted"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        text = self.page()
        self.assertIn("0/13", text)
        self.assertIn("FA-2027-01", text)
        self.assertIn("corrections not yet resubmitted", text)

    def test_unknown_item_and_bad_date_refused(self):
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/final-checklist/nope",
            {"status": ["done"], "evidence_ref": ["X"], "recorded_date": ["2027-05-01"], "reason": [""]},
        )
        self.assertIn("unknown", payload.decode())
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/final-checklist/quantities",
            {"status": ["done"], "evidence_ref": ["X"], "recorded_date": ["01/05/2027"], "reason": [""]},
        )
        self.assertIn("YYYY-MM-DD", payload.decode())


class FinalChecklistLiveBlockersTest(FinalChecklistTest):
    """Live blockers refuse done and hide complete.

    Hand figures: BOQ A100x1000 B200x500 C50x2000 = 300,000; claim
    A40/B100/C10 gross 110,000, retention 5% = 5,500 held, advance
    30,000 recovery 11,000 owed 19,000, net 93,500 certified unpaid;
    claim event CL-71 still submitted/open.
    """

    def mark(self, key, status="done"):
        return self.post(
            f"/contracts/{self.cid}/final-checklist/{key}",
            {
                "status": [status],
                "evidence_ref": ["EV-79"],
                "recorded_date": ["2027-05-01"],
                "reason": ["not applicable here"],
            },
        )

    def certify_claim1(self):
        form = {"encoding": ["utf-8"], "csrf_token": [self.app.csrf_token]}
        status, _, payload, _ = self.app.handle(
            "POST", f"/contracts/{self.cid}/import-boq", form, {"boq_file": ("boq.csv", BOQ_CSV)}
        )
        self.assertEqual(status, 200, payload.decode())
        preview = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        status, _, payload, _ = self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview]})
        self.assertEqual(status, 303, payload.decode())
        ids = {i["code"]: i["id"] for i in self.store.list_items(self.cid)}
        form = {
            "period_from": ["2027-01-01"],
            "period_to": ["31/01/2027"],
            "delay_days": ["0"],
            "retention_release": ["0"],
            "advance_recovery": ["0"],
            "is_final": ["no"],
            f"current_{ids['A']}": ["40"],
            f"current_{ids['B']}": ["100"],
            f"current_{ids['C']}": ["10"],
        }
        status, _, payload, headers = self.post(f"/contracts/{self.cid}/claims", form)
        self.assertEqual(status, 303, payload.decode())
        claim_id = int(headers["Location"].rsplit("/", 1)[1])
        self.post(f"/claims/{claim_id}/submit", {"submitted_date": ["2027-02-01"]})
        status, _, payload, _ = self.post(f"/claims/{claim_id}/certify", {"certificate_date": ["2027-02-05"]})
        self.assertEqual(status, 303, payload.decode())

    def test_live_blockers_refuse_done_and_name_amounts(self):
        self.certify_claim1()
        event_id = self.store.create_claim_event(
            self.cid,
            {
                "number": "CL-71",
                "title_ar": "",
                "title_en": "delay",
                "cause": "",
                "event_start": "2027-01-10",
                "event_end": "",
                "notice_date": "",
                "notice_reference": "",
                "notice_window_days": None,
                "eot_days_claimed": None,
            },
        )
        for key, needle in (
            ("payments", "93,500"),
            ("retention", "5,500"),
            ("advance", "19,000"),
            ("claim_events", "CL-71"),
        ):
            status, _, payload, _ = self.mark(key)
            self.assertNotEqual(status, 303, key)
            self.assertIn(needle, payload.decode(), key)
        # not-applicable must not dodge a live blocker either
        status, _, payload, _ = self.mark("payments", "not_applicable")
        self.assertNotEqual(status, 303)
        self.assertIn("93,500", payload.decode())
        # the other eight can still be settled; page is not complete
        for key in (
            "quantities",
            "variations",
            "price_adjustment",
            "delay",
            "deductions",
            "final_account",
            "release",
            "closing_numbers",
        ):
            status, _, payload, _ = self.mark(key)
            self.assertEqual(status, 303, (key, payload.decode()))
        text = self.page()
        self.assertIn("8/13", text)
        self.assertNotIn("checklist complete", text)
        self.assertIn("93,500", text)
        # deciding the event clears only its own blocker
        self.store.decide_claim_event(
            event_id,
            {
                "decision": "rejected",
                "eot_days_granted": 0,
                "decision_date": "2027-05-02",
                "decision_reference": "D-1",
                "certified_amount": "0",
                "certified_in_claim": "",
            },
        )
        status, _, payload, _ = self.mark("claim_events")
        self.assertEqual(status, 303, payload.decode())
        self.assertIn("9/13", self.page())

    def test_blocker_appearing_after_tick_hides_complete(self):
        for key in (
            "quantities",
            "variations",
            "price_adjustment",
            "claim_events",
            "delay",
            "taking_over",
            "advance",
            "retention",
            "deductions",
            "payments",
            "final_account",
            "release",
            "closing_numbers",
        ):
            status, _, payload, _ = self.mark(key)
            self.assertEqual(status, 303, (key, payload.decode()))
        self.assertIn("checklist complete", self.page())
        self.certify_claim1()  # now 93,500 unpaid, 5,500 held, 19,000 owed
        text = self.page()
        self.assertNotIn("checklist complete", text)
        self.assertNotIn("13/13", text)
        self.assertIn("93,500", text)


if __name__ == "__main__":
    unittest.main()

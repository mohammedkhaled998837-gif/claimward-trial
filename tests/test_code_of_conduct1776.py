"""Code of conduct register (SPD GCC 28.1).

Hand figures: COC-1776 awareness crew A instructed
2027-02-01, signed 2027-02-01. COC-1776B awareness crew B
instructed 2027-02-03, unsigned: awaiting signature 12 days
at as-of 2027-02-15. COC-1776C display at site gate and
community board 2027-02-02. COC-1776D compliance
verification 2027-02-28. Totals standing 4, awareness 2,
displays 1, verifications 1, signed 1, awaiting_signature 1.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class CodeOfConduct1776Test(unittest.TestCase):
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
            "reference": ["COC-1776"],
            "kind": ["personnel_awareness"],
            "subject": ["Crew A (12 workers)"],
            "language": ["Arabic"],
            "event_date": ["2027-02-01"],
            "description": ["Instructions and documentation given, prohibited behaviours explained"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/code-of-conduct", form)

    def act(self, entry_id, action, **form):
        return self.post(f"/code-of-conduct/{entry_id}/{action}", {k: [v] for k, v in form.items()})

    def build(self):
        for over in (
            {},
            {
                "reference": ["COC-1776B"],
                "subject": ["Crew B (9 workers)"],
                "event_date": ["2027-02-03"],
            },
            {
                "reference": ["COC-1776C"],
                "kind": ["display"],
                "subject": ["Site gate and community notice board"],
                "language": ["Arabic and English"],
                "event_date": ["2027-02-02"],
                "description": ["Visibly displayed in multiple locations"],
            },
            {
                "reference": ["COC-1776D"],
                "kind": ["compliance_verification"],
                "subject": ["MSIP monthly verification"],
                "language": ["Arabic"],
                "event_date": ["2027-02-28"],
                "description": ["Checked awareness records and displays against MSIP process"],
            },
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())
        by_ref = {r["reference"]: r for r in self.store.list_code_of_conduct_records(self.cid)}
        first = by_ref["COC-1776"]
        status, _, payload, _ = self.act(first["id"], "sign", signed_date="2027-02-01")
        self.assertEqual(status, 303, payload.decode())
        return by_ref

    def test_totals_and_as_of_standing(self):
        self.build()
        totals = self.store.code_of_conduct_totals(self.cid, "2027-02-15")
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(totals["awareness"], 2)
        self.assertEqual(totals["displays"], 1)
        self.assertEqual(totals["verifications"], 1)
        self.assertEqual(totals["signed"], 1)
        self.assertEqual(totals["awaiting_signature"], 1)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/code-of-conduct?as_of=2027-02-15")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("awaiting signature 12 days", text)
        self.assertIn("GCC 28.1", text)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/code-of-conduct")
        self.assertEqual(status, 200)
        self.assertIn("as_of", payload.decode())
        self.assertNotIn("awaiting signature 12 days", payload.decode())

    def test_duplicate_variant_blank_and_signature_rules(self):
        by_ref = self.build()
        status, _, payload, _ = self.create(reference=[" coc\u2060-1776 "])
        self.assertEqual(status, 400)
        self.assertIn("COC-1776", payload.decode())
        for over, needle in (
            ({"reference": ["COC-9"], "kind": [""]}, "kind"),
            ({"reference": ["COC-9"], "language": [""]}, "language"),
            ({"reference": ["COC-9"], "subject": [""]}, "subject"),
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(needle, payload.decode())
        self.assertEqual(len(self.store.list_code_of_conduct_records(self.cid)), 4)
        # Signature on a display entry refused; before instruction refused;
        # second signature refused. Nothing changes.
        display = by_ref["COC-1776C"]
        status, _, payload, _ = self.act(display["id"], "sign", signed_date="2027-02-05")
        self.assertEqual(status, 400)
        self.assertIn("awareness", payload.decode())
        second = by_ref["COC-1776B"]
        status, _, payload, _ = self.act(second["id"], "sign", signed_date="2027-02-01")
        self.assertEqual(status, 400)
        self.assertIn("before", payload.decode())
        first = by_ref["COC-1776"]
        status, _, payload, _ = self.act(first["id"], "sign", signed_date="2027-02-02")
        self.assertEqual(status, 400)
        self.assertIn("already", payload.decode())
        self.assertEqual(self.store.code_of_conduct_totals(self.cid)["signed"], 1)

    def test_withdraw_correct_cancel_restore_archive(self):
        by_ref = self.build()
        first = by_ref["COC-1776"]
        status, _, payload, _ = self.act(first["id"], "withdraw-signature", reason="signed by wrong crew lead")
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_code_of_conduct_record(first["id"])
        self.assertIsNone(row["signed_date"])
        self.assertIn("wrong crew lead", row["history"])
        self.assertIn("2027-02-01", row["history"])
        status, _, payload, _ = self.act(first["id"], "sign", signed_date="2027-02-04")
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.act(
            first["id"],
            "correct",
            subject="Crew A (13 workers)",
            description="Instructions given again with the added worker",
            reason="headcount corrected",
        )
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_code_of_conduct_record(first["id"])
        self.assertEqual(row["subject"], "Crew A (13 workers)")
        self.assertIn("headcount corrected", row["history"])
        status, _, payload, _ = self.act(first["id"], "cancel", reason="duplicate entry")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.code_of_conduct_totals(self.cid)["standing"], 3)
        status, _, payload, _ = self.act(first["id"], "restore", reason="was correct")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.code_of_conduct_totals(self.cid)["standing"], 4)
        self.store.set_archived(self.cid, True, "closed 1776")
        with self.assertRaises(ValueError):
            self.store.create_code_of_conduct_record(
                self.cid,
                {
                    "reference": "COC-9",
                    "kind": "display",
                    "subject": "x",
                    "language": "Arabic",
                    "event_date": "2027-05-01",
                    "description": "note",
                },
            )
        with self.assertRaises(ValueError):
            self.store.set_code_of_conduct_status(first["id"], "cancelled", "no")

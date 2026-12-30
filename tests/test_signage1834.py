"""Signage register (SPD GCC 15.3).

Hand figures: SIG-1834 contractor billboard site gate
required_contract posted 2027-03-01. SIG-1834B subcontractor
flag site no_basis posted 2027-03-03: prohibited 12 days at
as-of 2027-03-15. SIG-1834C supplier advertising batching
yard employer_approved posted 2027-03-05. SIG-1834D
personnel other (safety banner) site required_law posted
2027-03-06. Totals standing 4, with_basis 3, without_basis
1, removed 0. Removing B 2027-03-16: without_basis 0,
removed 1, standing 4.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Signage1834Test(unittest.TestCase):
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
            "reference": ["SIG-1834"],
            "poster_kind": ["contractor"],
            "poster_name": ["Main contractor"],
            "signage_kind": ["billboard"],
            "other_kind_name": [""],
            "location_kind": ["site"],
            "location": ["Site gate"],
            "basis": ["required_contract"],
            "basis_reference": ["Specification signage schedule"],
            "posted_date": ["2027-03-01"],
            "description": ["Project information billboard"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/signage", form)

    def act(self, entry_id, action, **form):
        return self.post(f"/signage/{entry_id}/{action}", {k: [v] for k, v in form.items()})

    def build(self):
        for over in (
            {},
            {
                "reference": ["SIG-1834B"],
                "poster_kind": ["subcontractor"],
                "poster_name": ["Steel subcontractor"],
                "signage_kind": ["flag"],
                "location": ["Site fence"],
                "basis": ["no_basis"],
                "basis_reference": [""],
                "posted_date": ["2027-03-03"],
                "description": ["Company flag on the fence"],
            },
            {
                "reference": ["SIG-1834C"],
                "poster_kind": ["supplier"],
                "poster_name": ["Cement supplier"],
                "signage_kind": ["advertising"],
                "location_kind": ["other_works_place"],
                "location": ["Batching yard"],
                "basis": ["employer_approved"],
                "basis_reference": ["Employer letter EA-7"],
                "posted_date": ["2027-03-05"],
                "description": ["Supplier advertising board"],
            },
            {
                "reference": ["SIG-1834D"],
                "poster_kind": ["personnel"],
                "poster_name": ["Safety team"],
                "signage_kind": ["other"],
                "other_kind_name": ["safety banner"],
                "location": ["Toolbox area"],
                "basis": ["required_law"],
                "basis_reference": ["Site safety signage law"],
                "posted_date": ["2027-03-06"],
                "description": ["Mandatory safety banner"],
            },
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())
        return {r["reference"]: r for r in self.store.list_signage(self.cid)}

    def test_totals_and_as_of_standing(self):
        self.build()
        totals = self.store.signage_totals(self.cid)
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(totals["with_basis"], 3)
        self.assertEqual(totals["without_basis"], 1)
        self.assertEqual(totals["removed"], 0)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/signage?as_of=2027-03-15")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("12 days", text)
        self.assertIn("GCC 15.3", text)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/signage")
        self.assertEqual(status, 200)
        self.assertIn("as_of", payload.decode())
        self.assertNotIn("12 days", payload.decode())

    def test_duplicate_variant_blank_and_basis_rules(self):
        self.build()
        status, _, payload, _ = self.create(reference=[" sig\u2060-1834 "])
        self.assertEqual(status, 400)
        self.assertIn("SIG-1834", payload.decode())
        for over, needle in (
            ({"reference": ["SIG-9"], "poster_kind": [""]}, "poster_kind"),
            ({"reference": ["SIG-9"], "signage_kind": [""]}, "signage_kind"),
            ({"reference": ["SIG-9"], "location_kind": [""]}, "location_kind"),
            ({"reference": ["SIG-9"], "basis": [""]}, "basis"),
            ({"reference": ["SIG-9"], "basis_reference": [""]}, "basis_reference"),
            (
                {"reference": ["SIG-9"], "basis": ["no_basis"], "basis_reference": ["letter"]},
                "basis_reference",
            ),
            ({"reference": ["SIG-9"], "signage_kind": ["other"], "other_kind_name": [""]}, "other_kind_name"),
            ({"reference": ["SIG-9"], "other_kind_name": ["banner"]}, "other_kind_name"),
            ({"reference": ["SIG-9"], "location": [""]}, "location"),
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(needle, payload.decode())
        self.assertEqual(len(self.store.list_signage(self.cid)), 4)

    def test_approval_removal_withdraw_correct_cancel_restore_archive(self):
        by_ref = self.build()
        flag = by_ref["SIG-1834B"]
        # Removal before posting refused; then removal recorded.
        status, _, payload, _ = self.act(flag["id"], "remove", removed_date="2027-03-01")
        self.assertEqual(status, 400)
        self.assertIn("before", payload.decode())
        status, _, payload, _ = self.act(flag["id"], "remove", removed_date="2027-03-16")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.signage_totals(self.cid)
        self.assertEqual(totals["without_basis"], 0)
        self.assertEqual(totals["removed"], 1)
        self.assertEqual(totals["standing"], 4)
        # Second removal refused; approval on removed refused.
        status, _, payload, _ = self.act(flag["id"], "remove", removed_date="2027-03-17")
        self.assertEqual(status, 400)
        status, _, payload, _ = self.act(flag["id"], "approve", approval_date="2027-03-17", approval_reference="EA-9")
        self.assertEqual(status, 400)
        # Withdraw removal, then employer approval regularizes it.
        status, _, payload, _ = self.act(flag["id"], "withdraw-removal", reason="flag was another sign")
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_signage(flag["id"])
        self.assertIsNone(row["removed_date"])
        self.assertIn("2027-03-16", row["history"])
        status, _, payload, _ = self.act(
            flag["id"], "approve", approval_date="2027-03-18", approval_reference="Employer letter EA-9"
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.signage_totals(self.cid)
        self.assertEqual(totals["with_basis"], 4)
        self.assertEqual(totals["without_basis"], 0)
        # Approval twice refused; withdraw approval returns no_basis.
        status, _, payload, _ = self.act(flag["id"], "approve", approval_date="2027-03-19", approval_reference="EA-10")
        self.assertEqual(status, 400)
        status, _, payload, _ = self.act(flag["id"], "withdraw-approval", reason="approval was for another flag")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.signage_totals(self.cid)["without_basis"], 1)
        # Correct, cancel, restore.
        status, _, payload, _ = self.act(
            flag["id"],
            "correct",
            location="North fence",
            description="Company flag on the north fence",
            reason="location corrected",
        )
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_signage(flag["id"])
        self.assertEqual(row["location"], "North fence")
        self.assertIn("location corrected", row["history"])
        status, _, payload, _ = self.act(flag["id"], "cancel", reason="duplicate entry")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.signage_totals(self.cid)["standing"], 3)
        status, _, payload, _ = self.act(flag["id"], "restore", reason="was correct")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.signage_totals(self.cid)["standing"], 4)
        self.store.set_archived(self.cid, True, "closed 1834")
        with self.assertRaises(ValueError):
            self.store.create_signage(
                self.cid,
                {
                    "reference": "SIG-9",
                    "poster_kind": "contractor",
                    "poster_name": "x",
                    "signage_kind": "flag",
                    "other_kind_name": "",
                    "location_kind": "site",
                    "location": "gate",
                    "basis": "no_basis",
                    "basis_reference": "",
                    "posted_date": "2027-05-01",
                    "description": "note",
                },
            )
        with self.assertRaises(ValueError):
            self.store.set_signage_status(flag["id"], "cancelled", "no")

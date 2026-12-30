"""Beneficial ownership disclosure register (SPD Section X).

Hand figures: BO-1..BO-5, owners_provided BO-1,2,3 (3),
no_beneficial_owner BO-4 (1), unable_to_identify BO-5 (1).
Standing 5/3/1/1. Cancel BO-5: 4/3/1/0; restore back.
Correct BO-3 to no_beneficial_owner: 5/2/2/1, history
keeps owners_provided.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class BeneficialOwnership2814Test(unittest.TestCase):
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
            "reference": ["BO-1"],
            "bidder": ["Nile Builders Ltd"],
            "submitted_on": ["2027-02-10"],
            "option": ["owners_provided"],
            "owner_identity": ["Hassan, Omar Adel, Egyptian, Egypt"],
            "shares_25": ["yes"],
            "voting_25": ["no"],
            "board_appoint": ["no"],
            "declaration_basis": [""],
            "unable_explanation": [""],
            "signer_name": ["Omar Adel Hassan"],
            "signer_title": ["Managing Director"],
            "date_signed": ["2027-02-09"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/beneficial-ownership", form)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="BO-2",
                bidder="Delta Works JV member A",
                owner_identity="Smith, Jane Mary, British, United Kingdom",
                shares_25="no",
                voting_25="yes",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="BO-3",
                bidder="Sahara Roads JV member B",
                owner_identity="Ali, Sara Nour, Egyptian, Egypt",
                shares_25="no",
                voting_25="no",
                board_appoint="yes",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="BO-4",
                bidder="Canal Plant Hire",
                option="no_beneficial_owner",
                owner_identity="",
                shares_25="",
                voting_25="",
                board_appoint="",
                declaration_basis="no natural person meets any Section X condition",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="BO-5",
                bidder="Oasis Water Ltd",
                option="unable_to_identify",
                owner_identity="",
                shares_25="",
                voting_25="",
                board_appoint="",
                unable_explanation="ownership held through bearer instruments; enquiries ongoing",
            )[0],
            303,
        )

    def page(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/beneficial-ownership")
        self.assertEqual(status, 200, payload.decode())
        return payload.decode()

    def totals(self):
        t = self.store.beneficial_ownership_totals(self.cid)
        return (t["standing"], t["owners_provided"], t["no_beneficial_owner"], t["unable_to_identify"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 3, 1, 1))
        body = self.page()
        self.assertIn("Section X", body)
        self.assertIn("no beneficial owner", body.lower())
        rows = {r["reference"]: r for r in self.store.list_beneficial_ownership(self.cid)}
        status, *_ = self.post(
            f"/beneficial-ownership/{rows['BO-5']['id']}/cancel",
            {"reason": ["duplicate entry"]},
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 3, 1, 0))
        status, *_ = self.post(
            f"/beneficial-ownership/{rows['BO-5']['id']}/restore",
            {"reason": ["entry stands"]},
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (5, 3, 1, 1))
        status, _, payload, _ = self.post(
            f"/beneficial-ownership/{rows['BO-3']['id']}/correct",
            {
                "bidder": ["Sahara Roads JV member B"],
                "submitted_on": ["2027-02-10"],
                "option": ["no_beneficial_owner"],
                "owner_identity": [""],
                "shares_25": [""],
                "voting_25": [""],
                "board_appoint": [""],
                "declaration_basis": ["board right lapsed before submission"],
                "unable_explanation": [""],
                "signer_name": ["Sara Nour Ali"],
                "signer_title": ["Director"],
                "date_signed": ["2027-02-09"],
                "reason": ["form corrected on further enquiry"],
            },
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 2, 2, 1))
        row = self.store.get_beneficial_ownership(rows["BO-3"]["id"])
        self.assertIn("owners_provided", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "BO-9", "bidder": ""},
            {"reference": "BO-9", "submitted_on": ""},
            {"reference": "BO-9", "option": ""},
            {"reference": "BO-9", "option": "assumed"},
            {"reference": "BO-9", "owner_identity": ""},
            {"reference": "BO-9", "shares_25": ""},
            {"reference": "BO-9", "shares_25": "maybe"},
            {"reference": "BO-9", "shares_25": "no"},
            {"reference": "BO-9", "declaration_basis": "crossed text"},
            {"reference": "BO-9", "unable_explanation": "crossed text"},
            {
                "reference": "BO-9",
                "option": "no_beneficial_owner",
                "owner_identity": "",
                "shares_25": "",
                "voting_25": "",
                "board_appoint": "",
                "declaration_basis": "",
            },
            {
                "reference": "BO-9",
                "option": "unable_to_identify",
                "owner_identity": "",
                "shares_25": "",
                "voting_25": "",
                "board_appoint": "",
                "unable_explanation": "",
            },
            {"reference": "BO-9", "signer_name": ""},
            {"reference": "BO-9", "date_signed": ""},
            {"reference": " bo-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.beneficial_ownership_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/beneficial-ownership",
            {"reference": ["BO-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

"""SEA/SH Performance Declaration form register (SPD Appendix C).

Hand figures: SD-1..SD-5 kinds (a) not disqualified,
(b) disqualified, (c) award in favour, (d) capacity
demonstrated, (e) evidence attached. Standing 5,
not-disqualified 1, disqualified-family 4.
Cancel SD-5: standing 4, not-disqualified 1, family 3;
restore. Correct SD-2 to not disqualified:
not-disqualified 2, family 3, history keeps disqualified.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

EVIDENCE = {
    "disqualification_from": "2024-01-15",
    "disqualification_to": "2026-01-14",
    "employer_name": "Employer Example",
    "project_name": "Project Example",
    "contract_description": "works contract example",
    "evidence_summary": "capacity and commitment demonstrated",
    "contact_information": "contact@example.invalid",
}


class SeashDeclaration2729Test(unittest.TestCase):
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
            "reference": "SD-1",
            "subcontractor_name": "Sub Example One",
            "declaration_date": "2027-02-01",
            "contract_reference": "CW-2027-01",
            "page_number": "1",
            "declaration_kind": "not_disqualified",
            "award_evidence": "",
            "signer_name": "Signer One",
            "signer_title": "Director",
            "date_signed": "2027-02-01",
            "countersignature": "signed",
            "countersigner_name": "Contractor Rep",
        }
        for key in EVIDENCE:
            form[key] = ""
        form.update(over)
        return self.post(
            f"/contracts/{self.cid}/seash-declarations",
            {k: [v] for k, v in form.items()},
        )

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference="SD-2",
                subcontractor_name="Sub Example Two",
                declaration_kind="disqualified",
                countersignature="not_signed",
                countersigner_name="",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="SD-3",
                subcontractor_name="Sub Example Three",
                declaration_kind="disqualified_award_favour",
                award_evidence="arbitral award attached, case A-1",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="SD-4",
                subcontractor_name="Sub Example Four",
                declaration_kind="disqualified_capacity_demonstrated",
                **EVIDENCE,
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="SD-5",
                subcontractor_name="Sub Example Five",
                declaration_kind="disqualified_evidence_attached",
                **EVIDENCE,
            )[0],
            303,
        )

    def totals(self):
        t = self.store.seash_declaration_totals(self.cid)
        return (t["standing"], t["not_disqualified"], t["disqualified_family"])

    def test_register_totals_cancel_restore_correct(self):
        self.seed()
        self.assertEqual(self.totals(), (5, 1, 4))
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/seash-declarations")
        self.assertEqual(status, 200, payload.decode())
        body = payload.decode()
        self.assertIn("Appendix C", body)
        self.assertIn("disqualified against Appendix C", body)
        rows = {r["reference"]: r for r in self.store.list_seash_declarations(self.cid)}
        status, *_ = self.post(
            f"/seash-declarations/{rows['SD-5']['id']}/cancel",
            {"reason": ["duplicate entry"]},
        )
        self.assertEqual(status, 303)
        self.assertEqual(self.totals(), (4, 1, 3))
        status, *_ = self.post(
            f"/seash-declarations/{rows['SD-5']['id']}/restore",
            {"reason": ["entry stands"]},
        )
        self.assertEqual(status, 303)
        form = {
            "subcontractor_name": "Sub Example Two",
            "declaration_date": "2027-02-02",
            "contract_reference": "CW-2027-01",
            "page_number": "2",
            "declaration_kind": "not_disqualified",
            "award_evidence": "",
            "signer_name": "Signer Two",
            "signer_title": "Manager",
            "date_signed": "2027-02-02",
            "countersignature": "signed",
            "countersigner_name": "Contractor Rep",
            "reason": ["corrected declaration received"],
        }
        for key in EVIDENCE:
            form[key] = ""
        status, _, payload, _ = self.post(
            f"/seash-declarations/{rows['SD-2']['id']}/correct",
            {k: [v] for k, v in form.items()},
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.totals(), (5, 2, 3))
        row = self.store.get_seash_declaration(rows["SD-2"]["id"])
        self.assertIn("disqualified", row["history"])

    def test_refusals_store_nothing(self):
        self.assertEqual(self.create()[0], 303)
        bad = [
            {"reference": "SD-9", "subcontractor_name": ""},
            {"reference": "SD-9", "declaration_date": ""},
            {"reference": "SD-9", "contract_reference": ""},
            {"reference": "SD-9", "page_number": ""},
            {"reference": "SD-9", "declaration_kind": ""},
            {"reference": "SD-9", "declaration_kind": "assumed"},
            {"reference": "SD-9", "award_evidence": "crossed text"},
            {"reference": "SD-9", "employer_name": "crossed text"},
            {
                "reference": "SD-9",
                "declaration_kind": "disqualified_award_favour",
                "award_evidence": "",
            },
            {
                "reference": "SD-9",
                "declaration_kind": "disqualified_capacity_demonstrated",
            },
            {
                "reference": "SD-9",
                "declaration_kind": "disqualified_evidence_attached",
                **{**EVIDENCE, "contact_information": ""},
            },
            {"reference": "SD-9", "signer_name": ""},
            {"reference": "SD-9", "signer_title": ""},
            {"reference": "SD-9", "date_signed": ""},
            {"reference": "SD-9", "countersignature": ""},
            {"reference": "SD-9", "countersigner_name": ""},
            {
                "reference": "SD-9",
                "countersignature": "not_signed",
            },
            {"reference": " sd-1 "},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.seash_declaration_totals(self.cid)["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/seash-declarations",
            {"reference": ["SD-1"]},
            None,
        )
        self.assertEqual(status, 403)


if __name__ == "__main__":
    unittest.main()

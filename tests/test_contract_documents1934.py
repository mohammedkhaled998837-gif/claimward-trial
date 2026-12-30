"""Contract documents register (SPD GCC 2.3).

Hand figures: AGR-1934 agreement, PCC-1934 pcc, GCC-1934
gcc, SPEC-1934 specification, DRW-1934 and DRW-1934B
drawings, OTH-1934 other_pcc_listed. Standing 7, kinds
present 6 of 9, missing letter_of_acceptance,
contractor_bid and boq. Conflict SPEC (f) prevails over
DRW (g); DRW vs DRW-B same rank (g), no order invented;
AGR (a) prevails over OTH (i). Cancelling both drawings:
standing 5, missing adds drawings.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class ContractDocuments1934Test(unittest.TestCase):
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
            "reference": ["AGR-1934"],
            "kind": ["agreement"],
            "title": ["Contract Agreement"],
            "document_date": ["2027-01-15"],
            "pcc_listing_reference": [""],
            "description": ["Signed agreement"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/contract-documents", form)

    def act(self, entry_id, action, **form):
        return self.post(f"/contract-documents/{entry_id}/{action}", {k: [v] for k, v in form.items()})

    def build(self):
        for over in (
            {},
            {"reference": ["PCC-1934"], "kind": ["pcc"], "title": ["Particular Conditions"]},
            {"reference": ["GCC-1934"], "kind": ["gcc"], "title": ["General Conditions with Appendices"]},
            {"reference": ["SPEC-1934"], "kind": ["specification"], "title": ["Specification"]},
            {"reference": ["DRW-1934"], "kind": ["drawings"], "title": ["Structural drawings"]},
            {"reference": ["DRW-1934B"], "kind": ["drawings"], "title": ["Architectural drawings"]},
            {
                "reference": ["OTH-1934"],
                "kind": ["other_pcc_listed"],
                "title": ["Geotechnical report"],
                "pcc_listing_reference": ["PCC list of contract documents item 3"],
            },
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())
        return {r["reference"]: r for r in self.store.list_contract_documents(self.cid)}

    def test_totals_missing_and_priority_named(self):
        self.build()
        totals = self.store.contract_document_totals(self.cid)
        self.assertEqual(totals["standing"], 7)
        self.assertEqual(totals["kinds_present"], 6)
        self.assertEqual(totals["kinds_total"], 9)
        self.assertEqual(totals["missing_kinds"], ["letter_of_acceptance", "contractor_bid", "boq"])
        self.assertEqual(totals["per_kind"]["drawings"], 2)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/contract-documents")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("GCC 2.3", text)
        self.assertIn("(a)", text)
        self.assertIn("(i)", text)
        self.assertIn("letter_of_acceptance", text)

    def test_conflict_prevails_same_rank_and_refusals(self):
        by_ref = self.build()
        result = self.store.resolve_document_conflict(by_ref["SPEC-1934"]["id"], by_ref["DRW-1934"]["id"])
        self.assertIn("SPEC-1934", result)
        self.assertIn("(f)", result)
        self.assertIn("prevails", result)
        result = self.store.resolve_document_conflict(by_ref["OTH-1934"]["id"], by_ref["AGR-1934"]["id"])
        self.assertIn("AGR-1934", result)
        self.assertIn("(a)", result)
        result = self.store.resolve_document_conflict(by_ref["DRW-1934"]["id"], by_ref["DRW-1934B"]["id"])
        self.assertIn("same rank", result)
        self.assertIn("(g)", result)
        with self.assertRaises(ValueError):
            self.store.resolve_document_conflict(by_ref["DRW-1934"]["id"], by_ref["DRW-1934"]["id"])
        # Conflict through the screen.
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/contract-documents/conflict",
            {
                "first_id": [str(by_ref["DRW-1934"]["id"])],
                "second_id": [str(by_ref["SPEC-1934"]["id"])],
            },
        )
        self.assertEqual(status, 200, payload.decode())
        self.assertIn("SPEC-1934", payload.decode())
        self.assertIn("prevails", payload.decode())

    def test_duplicate_blank_listing_cancel_restore_archive(self):
        by_ref = self.build()
        status, _, payload, _ = self.create(reference=[" agr\u2060-1934 "])
        self.assertEqual(status, 400)
        self.assertIn("AGR-1934", payload.decode())
        for over, needle in (
            ({"reference": ["DOC-9"], "kind": [""]}, "kind"),
            ({"reference": ["DOC-9"], "title": [""]}, "title"),
            ({"reference": ["DOC-9"], "document_date": [""]}, "document_date"),
            ({"reference": ["DOC-9"], "description": [""]}, "description"),
            (
                {"reference": ["DOC-9"], "kind": ["other_pcc_listed"], "pcc_listing_reference": [""]},
                "pcc_listing_reference",
            ),
            ({"reference": ["DOC-9"], "pcc_listing_reference": ["PCC item 1"]}, "pcc_listing_reference"),
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, payload.decode())
            self.assertIn(needle, payload.decode())
        self.assertEqual(len(self.store.list_contract_documents(self.cid)), 7)
        # Correct, then cancel both drawings: drawings becomes missing.
        drw = by_ref["DRW-1934"]
        status, _, payload, _ = self.act(
            drw["id"], "correct", title="Structural drawings rev 2", description="Revised", reason="title corrected"
        )
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_contract_document(drw["id"])
        self.assertEqual(row["title"], "Structural drawings rev 2")
        self.assertIn("title corrected", row["history"])
        for ref in ("DRW-1934", "DRW-1934B"):
            status, _, payload, _ = self.act(by_ref[ref]["id"], "cancel", reason="superseded set")
            self.assertEqual(status, 303, payload.decode())
        totals = self.store.contract_document_totals(self.cid)
        self.assertEqual(totals["standing"], 5)
        self.assertIn("drawings", totals["missing_kinds"])
        # Conflict with a cancelled document refused named.
        with self.assertRaises(ValueError):
            self.store.resolve_document_conflict(drw["id"], by_ref["SPEC-1934"]["id"])
        status, _, payload, _ = self.act(drw["id"], "restore", reason="was correct")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.contract_document_totals(self.cid)["standing"], 6)
        self.store.set_archived(self.cid, True, "closed 1934")
        with self.assertRaises(ValueError):
            self.store.create_contract_document(
                self.cid,
                {
                    "reference": "DOC-9",
                    "kind": "agreement",
                    "title": "x",
                    "document_date": "2027-05-01",
                    "pcc_listing_reference": "",
                    "description": "note",
                },
            )
        with self.assertRaises(ValueError):
            self.store.set_contract_document_status(drw["id"], "cancelled", "no")

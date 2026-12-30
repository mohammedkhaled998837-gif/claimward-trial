"""RFI/submittals/drawing revisions in the temporary-works register.

Hand figures: BOQ A,B,C. RFI-1 due 2027-01-06 blocks A,B; SUB-1 due
2027-01-08 blocks B; DRW-1 revision C due 2027-01-05 blocks C and is
approved 2027-01-05. As of 2027-01-07: standing 3, awaiting PM 2,
approved 1, overdue 1 (RFI-1 only). Blocked standing BOQ items A,B.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import BOQ_CSV, CONTRACT_FORM

IMPORT_CSV = (
    b"reference,kind,submitted_date,due_date,revision,description,third_party,blocked_items\n"
    b"RFI-2,rfi,2027-01-06,2027-01-09,,Column grid at axis 4,not_required,A\n"
    b"SUB-2,submittal,2027-01-06,2027-01-10,,Waterproofing sample,not_required,C\n"
)
IMPORT_BAD = IMPORT_CSV.replace(b"RFI-2", b"RFI-3").replace(b",A\n", b",Z\n")


class RfiSubmittals2900Test(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        status, _, payload, headers = self.post("/contracts", dict(CONTRACT_FORM))
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/import-boq",
            {"encoding": ["utf-8"]},
            files={"boq_file": ("boq.csv", BOQ_CSV)},
        )
        self.assertEqual(status, 200, payload.decode())
        preview_id = payload.decode().split("name='preview_id' value='")[1].split("'")[0]
        self.assertEqual(
            self.post(f"/contracts/{self.cid}/import-boq/confirm", {"preview_id": [preview_id]})[0],
            303,
        )

    def tearDown(self):
        self.store.close()

    def post(self, path, form=None, files=None):
        form = dict(form or {})
        form.setdefault("csrf_token", [self.app.csrf_token])
        return self.app.handle("POST", path, form, files)

    def get(self, path):
        return self.app.handle("GET", path, {}, None)

    def create(self, **over):
        form = {
            "reference": ["RFI-1"],
            "kind": ["rfi"],
            "submitted_date": ["2027-01-04"],
            "due_date": ["2027-01-06"],
            "revision": [""],
            "description": ["Beam depth at grid B"],
            "third_party": ["not_required"],
            "blocked_items": ["A,B"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/temporary-works", form)

    def build(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(
            self.create(
                reference=["SUB-1"],
                kind=["submittal"],
                submitted_date=["2027-01-05"],
                due_date=["2027-01-08"],
                description=["Concrete mix design"],
                blocked_items=["B"],
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference=["DRW-1"],
                kind=["drawing_revision"],
                submitted_date=["2027-01-04"],
                due_date=["2027-01-05"],
                revision=["C"],
                description=["Foundation drawing revision C"],
                blocked_items=["C"],
            )[0],
            303,
        )
        rows = {r["reference"]: r for r in self.store.list_temporary_works(self.cid)}
        status, _, payload, _ = self.post(
            f"/temporary-works/{rows['DRW-1']['id']}/decision",
            {"decision": ["approved"], "decision_date": ["2027-01-05"]},
        )
        self.assertEqual(status, 303, payload.decode())
        return rows

    def test_hand_figures_overdue_and_blocked(self):
        self.build()
        totals = self.store.temporary_works_totals(self.cid, as_of="2027-01-07")
        self.assertEqual(totals["standing"], 3)
        self.assertEqual(totals["awaiting_pm"], 2)
        self.assertEqual(totals["approved"], 1)
        self.assertEqual(totals["overdue"], 1)
        self.assertEqual(self.store.blocked_boq_items(self.cid), ["A", "B"])
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/temporary-works?as_of=2027-01-07")
        self.assertEqual(status, 200)
        text = payload.decode()
        for needle in ("RFI-1", "SUB-1", "DRW-1", "overdue", "A,B", "revision C"):
            self.assertIn(needle, text)

    def test_unknown_blocked_item_refused_named(self):
        status, _, payload, _ = self.create(blocked_items=["A,Z"])
        self.assertEqual(status, 400)
        self.assertIn("Z", payload.decode())
        self.assertEqual(self.store.list_temporary_works(self.cid), [])

    def test_import_export_csv(self):
        self.build()
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/temporary-works/import",
            {"encoding": ["utf-8"]},
            files={"register_file": ("reg.csv", IMPORT_BAD)},
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("0 imported", payload.decode())
        self.assertEqual(len(self.store.list_temporary_works(self.cid)), 3)
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/temporary-works/import",
            {"encoding": ["utf-8"]},
            files={"register_file": ("reg.csv", IMPORT_CSV)},
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_temporary_works(self.cid)), 5)
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/temporary-works/import",
            {"encoding": ["utf-8"]},
            files={"register_file": ("reg.csv", IMPORT_CSV)},
        )
        self.assertEqual(status, 400)
        self.assertEqual(len(self.store.list_temporary_works(self.cid)), 5)
        status, ctype, payload, _ = self.get(f"/contracts/{self.cid}/temporary-works.csv")
        self.assertEqual(status, 200)
        self.assertIn("text/csv", ctype)
        text = payload.decode()
        self.assertIn("reference,kind,submitted_date,due_date,revision", text)
        self.assertIn("RFI-1,rfi,2027-01-04,2027-01-06", text)
        self.assertIn('"A,B"', text)


if __name__ == "__main__":
    unittest.main()


class RfiImportAtomic2907Test(RfiSubmittals2900Test):
    def test_due_before_submitted_imports_zero_not_partial(self):
        bad = (
            b"reference,kind,submitted_date,due_date,revision,description,third_party,blocked_items\n"
            b"RFI-P1,rfi,2027-01-06,2027-01-09,,Clean row,not_required,A\n"
            b"RFI-P2,rfi,2027-01-06,2027-01-01,,Due before submitted,not_required,B\n"
        )
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/temporary-works/import",
            {"encoding": ["utf-8"]},
            files={"register_file": ("reg.csv", bad)},
        )
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("0 imported", payload.decode())
        self.assertIn("line 3", payload.decode())
        self.assertEqual(self.store.list_temporary_works(self.cid), [])

    def test_semicolon_delimiter_read(self):
        # Semicolon files are read, like the other agreed-five imports
        # This test previously pinned a named refusal.
        semi = IMPORT_CSV.replace(b",", b";")
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/temporary-works/import",
            {"encoding": ["utf-8"]},
            files={"register_file": ("reg.csv", semi)},
        )
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_temporary_works(self.cid)), 2)

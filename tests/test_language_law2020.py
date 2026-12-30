"""Language, governing law & import prohibitions (SPD GCC 3.1-3.2).

Hand figures: LL-1 contract_language_law (Arabic, law stated in
PCC-3.1); IC-1 goods/Country X/basis (a)/prohibited; IC-2
services/Country Y/basis (b)/not_prohibited; IC-3 payment/Country
X/basis (b)/prohibited. Standing 4, language/law 1, import
checks 3, prohibited 2, not prohibited 1, basis (a) 1, (b) 2.
Cancel IC-3: standing 3, prohibited 1. Restore: 4 and 2 again.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class LanguageLaw2020Test(unittest.TestCase):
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
            "reference": ["LL-2020"],
            "kind": ["contract_language_law"],
            "language": ["Arabic"],
            "governing_law": ["Law stated in the PCC for this contract"],
            "pcc_reference": ["PCC-3.1"],
            "origin_country": [""],
            "subject": [""],
            "basis": [""],
            "prohibition_source": [""],
            "outcome": [""],
            "check_date": [""],
            "description": ["Language and governing law as stated in the PCC"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/language-law", form)

    def check(self, **over):
        form = {
            "reference": ["IC-2020A"],
            "kind": ["import_check"],
            "language": [""],
            "governing_law": [""],
            "pcc_reference": [""],
            "origin_country": ["Country X"],
            "subject": ["goods"],
            "basis": ["law_or_regulations"],
            "prohibition_source": ["Official regulation named by the engineer"],
            "outcome": ["prohibited"],
            "check_date": ["2027-02-01"],
            "description": ["Checked before ordering imported goods"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/language-law", form)

    def act(self, entry_id, action, **form):
        return self.post(f"/language-law/{entry_id}/{action}", {k: [v] for k, v in form.items()})

    def build(self):
        for status, _, payload, _ in (
            self.create(),
            self.check(),
            self.check(
                reference=["IC-2020B"],
                origin_country=["Country Y"],
                subject=["services"],
                basis=["unsc_chapter_vii"],
                outcome=["not_prohibited"],
                check_date=["2027-02-02"],
            ),
            self.check(
                reference=["IC-2020C"],
                subject=["payment"],
                basis=["unsc_chapter_vii"],
                check_date=["2027-02-03"],
            ),
        ):
            self.assertEqual(status, 303, payload.decode())
        return {r["reference"]: r for r in self.store.list_language_law(self.cid)}

    def test_totals_and_named_outcomes(self):
        by_ref = self.build()
        totals = self.store.language_law_totals(self.cid)
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(totals["language_law"], 1)
        self.assertEqual(totals["import_checks"], 3)
        self.assertEqual(totals["prohibited"], 2)
        self.assertEqual(totals["not_prohibited"], 1)
        self.assertEqual(totals["basis_law_or_regulations"], 1)
        self.assertEqual(totals["basis_unsc_chapter_vii"], 2)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/language-law")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("GCC 3.1", text)
        self.assertIn("GCC 3.2", text)
        self.assertIn("Arabic", text)
        self.assertIn("must not", text)
        # Cancel IC-2020C, then restore it.
        entry_id = by_ref["IC-2020C"]["id"]
        status, _, payload, _ = self.act(entry_id, "cancel", reason="check superseded")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.language_law_totals(self.cid)
        self.assertEqual((totals["standing"], totals["prohibited"]), (3, 1))
        status, _, payload, _ = self.act(entry_id, "restore", reason="check stands again")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.language_law_totals(self.cid)
        self.assertEqual((totals["standing"], totals["prohibited"]), (4, 2))

    def test_refusals_store_nothing(self):
        self.build()
        refusals = (
            # duplicate reference, invisible variant
            lambda: self.check(reference=["IC-2020A\u2060"]),
            # kind not chosen
            lambda: self.create(reference=["LL-2020B"], kind=[""]),
            # second standing language/law entry
            lambda: self.create(reference=["LL-2020B"]),
            # language/law missing governing law
            lambda: self.create(reference=["LL-2020B"], governing_law=[""]),
            # import fields on a language/law entry
            lambda: self.create(reference=["LL-2020B"], origin_country=["Country X"]),
            # check missing basis / outcome / source / date
            lambda: self.check(reference=["IC-2020D"], basis=[""]),
            lambda: self.check(reference=["IC-2020D"], outcome=[""]),
            lambda: self.check(reference=["IC-2020D"], prohibition_source=[""]),
            lambda: self.check(reference=["IC-2020D"], check_date=[""]),
            # language fields on an import check
            lambda: self.check(reference=["IC-2020D"], language=["Arabic"]),
            # unknown subject
            lambda: self.check(reference=["IC-2020D"], subject=["people"]),
        )
        for attempt in refusals:
            status, _, payload, _ = attempt()
            self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.language_law_totals(self.cid)["standing"], 4)

    def test_missing_language_law_named_and_correct_keeps_history(self):
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/language-law")
        self.assertEqual(status, 200)
        self.assertIn("no standing", payload.decode())
        by_ref = self.build()
        entry_id = by_ref["LL-2020"]["id"]
        status, _, payload, _ = self.act(
            entry_id, "correct", description="PCC wording re-read", reason="typo in description"
        )
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_language_law(entry_id)
        self.assertEqual(row["description"], "PCC wording re-read")
        self.assertIn("Language and governing law as stated", row["history"])
        # Cancel the language/law entry: missing is named again, and
        # a replacement may then stand; restoring the old one over
        # the replacement is refused.
        status, _, payload, _ = self.act(entry_id, "cancel", reason="PCC amended")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.language_law_totals(self.cid)["language_law"], 0)
        status, _, payload, _ = self.create(reference=["LL-2020B"])
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.act(entry_id, "restore", reason="old PCC back")
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.language_law_totals(self.cid)["language_law"], 1)


if __name__ == "__main__":
    unittest.main()

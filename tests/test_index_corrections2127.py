"""Price-index correction register (SPD GCC 49.2).

Hand figures (correction = base x Bc x (corrected-original)/Io):
A EGP base 200000 Bc 0.85 Io 100 orig 110 corr 112 -> +3400 pending.
B EGP base 100000 Bc 0.5 Io 100 orig 120 corr 118 -> -1000 included.
C USD base 50000 Bc 0.8 Io 200 orig 210 corr 205 -> -1000 pending.
Totals standing 3, pending 2, included 1; EGP pending 3400 /
included -1000; USD pending -1000 / included 0. Cancel C ->
standing 2, USD pending 0; restore -> back. Correct A corr 113 ->
EGP pending 5100, history keeps 112.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class IndexCorrections2127Test(unittest.TestCase):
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
            "reference": ["IC-1"],
            "currency": ["EGP"],
            "index_name": ["cement"],
            "invoiced_month": ["2027-03"],
            "base_amount": ["200000"],
            "coefficient_b": ["0.85"],
            "base_index": ["100"],
            "original_index": ["110"],
            "corrected_index": ["112"],
            "settlement": ["pending"],
            "certificate_reference": [""],
            "certificate_date": [""],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/index-corrections", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/index-corrections/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def build(self):
        status, _, payload, _ = self.create()
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.create(
            reference=["IC-2"],
            index_name=["steel"],
            base_amount=["100000"],
            coefficient_b=["0.5"],
            original_index=["120"],
            corrected_index=["118"],
            settlement=["included"],
            certificate_reference=["IPC-7"],
            certificate_date=["2027-04-15"],
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.create(
            reference=["IC-3"],
            currency=["USD"],
            index_name=["fuel"],
            base_amount=["50000"],
            coefficient_b=["0.8"],
            base_index=["200"],
            original_index=["210"],
            corrected_index=["205"],
        )
        self.assertEqual(status, 303, payload.decode())

    def test_hand_figures(self):
        self.build()
        rows = self.store.list_index_corrections(self.cid)
        amounts = {r["reference"]: self.store.index_correction_amount(r) for r in rows}
        self.assertEqual(amounts["IC-1"], Decimal("3400"))
        self.assertEqual(amounts["IC-2"], Decimal("-1000"))
        self.assertEqual(amounts["IC-3"], Decimal("-1000"))
        totals = self.store.index_correction_totals(self.cid)
        self.assertEqual(totals["standing"], 3)
        self.assertEqual(totals["pending"], 2)
        self.assertEqual(totals["included"], 1)
        self.assertEqual(totals["by_currency"]["EGP"]["pending"], Decimal("3400"))
        self.assertEqual(totals["by_currency"]["EGP"]["included"], Decimal("-1000"))
        self.assertEqual(totals["by_currency"]["USD"]["pending"], Decimal("-1000"))
        self.assertEqual(totals["by_currency"]["USD"]["included"], Decimal("0"))
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/index-corrections")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("GCC 49.2", text)
        self.assertIn("3400", text)
        self.assertIn("IPC-7", text)
        c_row = next(r for r in rows if r["reference"] == "IC-3")
        status, _, payload, _ = self.act(c_row["id"], "cancel", reason="index republished again")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.index_correction_totals(self.cid)
        self.assertEqual(totals["standing"], 2)
        self.assertEqual(totals["by_currency"].get("USD", {"pending": Decimal("0")})["pending"], Decimal("0"))
        status, _, payload, _ = self.act(c_row["id"], "restore", reason="correction stands")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.index_correction_totals(self.cid)["standing"], 3)
        a_row = next(r for r in rows if r["reference"] == "IC-1")
        status, _, payload, _ = self.act(
            a_row["id"],
            "correct",
            corrected_index="113",
            settlement="pending",
            certificate_reference="",
            certificate_date="",
            reason="publisher revised again",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.index_correction_totals(self.cid)
        self.assertEqual(totals["by_currency"]["EGP"]["pending"], Decimal("5100"))
        history = self.store.get_index_correction(a_row["id"])["history"]
        self.assertIn("112", history)
        self.assertIn("publisher revised again", history)

    def test_refusals_store_nothing(self):
        self.build()
        cases = [
            ({"reference": ["IC-9"], "corrected_index": ["110"]}, "GCC 49.2"),
            ({"reference": ["IC-9"], "coefficient_b": [""]}, "coefficient_b"),
            ({"reference": ["IC-9"], "coefficient_b": ["0"]}, "coefficient_b"),
            ({"reference": ["IC-9"], "coefficient_b": ["1.5"]}, "coefficient_b"),
            ({"reference": ["IC-9"], "base_amount": ["0"]}, "base_amount"),
            ({"reference": ["IC-9"], "base_index": ["0"]}, "base_index"),
            ({"reference": ["IC-9"], "invoiced_month": ["2027-13"]}, "invoiced_month"),
            ({"reference": ["IC-9"], "settlement": [""]}, "settlement"),
            ({"reference": ["IC-9"], "settlement": ["included"]}, "certificate"),
            (
                {"reference": ["IC-9"], "certificate_reference": ["IPC-8"]},
                "certificate",
            ),
            ({"reference": [" ic-1 "]}, "IC-1"),
            ({"reference": ["IC-9"], "currency": [""]}, "currency"),
        ]
        for over, needle in cases:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
            self.assertIn(needle, payload.decode(), over)
        self.assertEqual(self.store.index_correction_totals(self.cid)["standing"], 3)
        self.assertEqual(len(self.store.list_index_corrections(self.cid)), 3)

    def test_archived_contract_refuses(self):
        self.build()
        status, _, payload, _ = self.post(
            f"/contracts/{self.cid}/archive",
            {"archived": ["1"], "reason": ["closed"]},
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.create(reference=["IC-9"])
        self.assertEqual(status, 400, payload.decode())
        rows = self.store.list_index_corrections(self.cid)
        status, _, payload, _ = self.act(rows[0]["id"], "cancel", reason="late")
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.store.index_correction_totals(self.cid)["standing"], 3)


if __name__ == "__main__":
    unittest.main()

"""Retention guarantee substitution register (SPD GCC 50.2).

Hand figures: RS-1 EGP 100000 substituted guarantee 100000;
RS-2 EGP 50000 not_yet; RS-3 USD 3000 substituted guarantee 2500
(uncovered 500); RS-4 EGP 20000 substituted guarantee 22000
(exceeds); RS-5 USD 1000 not_yet. Standing 5, substituted 3,
not_yet 2; EGP retention 170000 guarantee 122000 not_yet 50000;
USD retention 4000 guarantee 2500 not_yet 1000. Cancel RS-4:
standing 4, substituted 2, EGP retention 150000 guarantee
100000; restore. Correct RS-2 to substituted guarantee 50000:
substituted 4, not_yet 1, EGP guarantee 172000 not_yet 0,
history keeps not_yet.
"""

import unittest
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class RetentionSubstitutions2403Test(unittest.TestCase):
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
            "reference": ["RS-1"],
            "retention_amount": ["100000"],
            "currency": ["EGP"],
            "record_date": ["2027-03-01"],
            "substitution_state": ["substituted"],
            "guarantee_reference": ["BG-1"],
            "bank": ["Bank One"],
            "guarantee_amount": ["100000"],
            "guarantee_date": ["2027-03-02"],
        }
        form.update({k: [v] for k, v in over.items()})
        return self.post(f"/contracts/{self.cid}/retention-substitutions", form)

    def not_yet(self, **over):
        base = {
            "substitution_state": "not_yet",
            "guarantee_reference": "",
            "bank": "",
            "guarantee_amount": "",
            "guarantee_date": "",
        }
        base.update(over)
        return self.create(**base)

    def seed(self):
        self.assertEqual(self.create()[0], 303)
        self.assertEqual(self.not_yet(reference="RS-2", retention_amount="50000")[0], 303)
        self.assertEqual(
            self.create(
                reference="RS-3",
                retention_amount="3000",
                currency="USD",
                guarantee_reference="BG-3",
                guarantee_amount="2500",
            )[0],
            303,
        )
        self.assertEqual(
            self.create(
                reference="RS-4", retention_amount="20000", guarantee_reference="BG-4", guarantee_amount="22000"
            )[0],
            303,
        )
        self.assertEqual(self.not_yet(reference="RS-5", retention_amount="1000", currency="USD")[0], 303)

    def totals(self):
        return self.store.retention_substitutions_totals(self.cid)

    def test_register_totals_cancel_correct(self):
        self.seed()
        t = self.totals()
        self.assertEqual((t["standing"], t["substituted"], t["not_yet"]), (5, 3, 2))
        self.assertEqual(t["retention_by_currency"], {"EGP": Decimal("170000"), "USD": Decimal("4000")})
        self.assertEqual(t["guarantee_by_currency"], {"EGP": Decimal("122000"), "USD": Decimal("2500")})
        self.assertEqual(t["not_yet_by_currency"], {"EGP": Decimal("50000"), "USD": Decimal("1000")})
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/retention-substitutions")
        self.assertEqual(status, 200)
        body = payload.decode()
        self.assertIn("on demand", body)
        self.assertIn("GCC 50.2", body)
        self.assertIn("uncovered", body)
        rows = {r["reference"]: r for r in self.store.list_retention_substitutions(self.cid)}
        status, *_ = self.post(f"/retention-substitutions/{rows['RS-4']['id']}/cancel", {"reason": ["duplicate entry"]})
        self.assertEqual(status, 303)
        t = self.totals()
        self.assertEqual((t["standing"], t["substituted"]), (4, 2))
        self.assertEqual(t["retention_by_currency"]["EGP"], Decimal("150000"))
        self.assertEqual(t["guarantee_by_currency"]["EGP"], Decimal("100000"))
        status, *_ = self.post(f"/retention-substitutions/{rows['RS-4']['id']}/restore", {"reason": ["kept"]})
        self.assertEqual(status, 303)
        status, *_ = self.post(
            f"/retention-substitutions/{rows['RS-2']['id']}/correct",
            {
                "substitution_state": ["substituted"],
                "guarantee_reference": ["BG-2"],
                "bank": ["Bank Two"],
                "guarantee_amount": ["50000"],
                "guarantee_date": ["2027-03-05"],
                "reason": ["guarantee issued"],
            },
        )
        self.assertEqual(status, 303)
        t = self.totals()
        self.assertEqual((t["substituted"], t["not_yet"]), (4, 1))
        self.assertEqual(t["guarantee_by_currency"]["EGP"], Decimal("172000"))
        self.assertNotIn("EGP", t["not_yet_by_currency"])
        row = self.store.get_retention_substitutions(rows["RS-2"]["id"])
        self.assertIn("not_yet", row["history"])

    def test_refusals_store_nothing(self):
        bad = [
            {"substitution_state": ""},
            {"guarantee_reference": ""},
            {"bank": ""},
            {"guarantee_amount": ""},
            {"guarantee_amount": "0"},
            {"retention_amount": "-5"},
            {"guarantee_date": "2027-02-01"},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        status, *_ = self.not_yet(guarantee_reference="BG-X")
        self.assertEqual(status, 400)
        self.assertEqual(self.totals()["standing"], 0)
        self.assertEqual(self.create()[0], 303)
        status, _, payload, _ = self.create(reference=" rs-1 ")
        self.assertEqual(status, 400, payload.decode())
        self.assertEqual(self.totals()["standing"], 1)

    def test_no_token_refused(self):
        status, *_ = self.app.handle(
            "POST",
            f"/contracts/{self.cid}/retention-substitutions",
            {"reference": ["RS-9"]},
            None,
        )
        self.assertEqual(status, 403)

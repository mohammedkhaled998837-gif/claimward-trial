"""Suppliers register (SPD GCC 27.1-27.4).

Hand figures: SUP-1751 forced labor identified 2027-02-01,
remedy required 2027-02-03, remedied 2027-02-20 (17 days
after remedy required). SUP-1751B child labor identified
2027-02-05, remedy required 2027-02-07, substituted
2027-03-01 (22 days after remedy required). SUP-1751C
serious safety identified 2027-03-10, remedy required
2027-03-12, open 15/13 days at as-of 2027-03-25.
SUP-1751D natural resource identified 2027-03-15, no remedy
required yet, open 10 days at as-of.
Totals standing 4, each kind 1, remedy_required 3,
remedied 1, substituted 1, open 2, awaiting_substitution 1,
awaiting_remedy_requirement 1.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class Suppliers1751Test(unittest.TestCase):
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
            "reference": ["SUP-1751"],
            "kind": ["forced_labor"],
            "supplier": ["Aggregate supplier"],
            "identified_date": ["2027-02-01"],
            "description": ["forced labor case identified in supplier workforce"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/suppliers", form)

    def act(self, entry_id, action, **form):
        return self.post(f"/suppliers/{entry_id}/{action}", {k: [v] for k, v in form.items()})

    def build(self):
        for over in (
            {},
            {
                "reference": ["SUP-1751B"],
                "kind": ["child_labor"],
                "supplier": ["Block supplier"],
                "identified_date": ["2027-02-05"],
                "description": ["child labor case identified"],
            },
            {
                "reference": ["SUP-1751C"],
                "kind": ["serious_safety"],
                "supplier": ["Steel supplier"],
                "identified_date": ["2027-03-10"],
                "description": ["serious safety issue for supplier personnel"],
            },
            {
                "reference": ["SUP-1751D"],
                "kind": ["natural_resource"],
                "supplier": ["Timber supplier"],
                "identified_date": ["2027-03-15"],
                "description": ["cannot demonstrate certified timber source"],
            },
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())
        by_ref = {r["reference"]: r for r in self.store.list_suppliers(self.cid)}
        first, second, third, fourth = (
            by_ref["SUP-1751"],
            by_ref["SUP-1751B"],
            by_ref["SUP-1751C"],
            by_ref["SUP-1751D"],
        )
        for entry_id, action, form in (
            (first["id"], "require-remedy", {"remedy_required_date": "2027-02-03", "description": "remedy the case"}),
            (first["id"], "remedied", {"remedied_date": "2027-02-20", "description": "case remedied and verified"}),
            (second["id"], "require-remedy", {"remedy_required_date": "2027-02-07", "description": "remedy the case"}),
            (
                second["id"],
                "substitute",
                {
                    "substituted_date": "2027-03-01",
                    "substitute_supplier": "Certified block supplier",
                    "description": "supplier did not remedy",
                },
            ),
            (third["id"], "require-remedy", {"remedy_required_date": "2027-03-12", "description": "adopt procedures"}),
        ):
            status, _, payload, _ = self.act(entry_id, action, **form)
            self.assertEqual(status, 303, payload.decode())
        return first, second, third, fourth

    def test_totals_and_as_of_standing(self):
        self.build()
        totals = self.store.supplier_totals(self.cid, "2027-03-25")
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(totals["forced_labor"], 1)
        self.assertEqual(totals["child_labor"], 1)
        self.assertEqual(totals["serious_safety"], 1)
        self.assertEqual(totals["natural_resource"], 1)
        self.assertEqual(totals["remedy_required"], 3)
        self.assertEqual(totals["remedied"], 1)
        self.assertEqual(totals["substituted"], 1)
        self.assertEqual(totals["open"], 2)
        self.assertEqual(totals["awaiting_substitution"], 1)
        self.assertEqual(totals["awaiting_remedy_requirement"], 1)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/suppliers?as_of=2027-03-25")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("17 days", text)
        self.assertIn("22 days", text)
        self.assertIn("15 days", text)
        self.assertIn("13 days", text)
        self.assertIn("10 days", text)
        self.assertIn("Certified block supplier", text)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/suppliers")
        self.assertEqual(status, 200)
        self.assertIn("as_of", payload.decode())
        self.assertNotIn("15 days", payload.decode())

    def test_duplicate_variant_and_blank_kind_refused(self):
        self.build()
        status, _, payload, _ = self.create(reference=[" sup\u2060-1751 "])
        self.assertEqual(status, 400)
        self.assertIn("SUP-1751", payload.decode())
        status, _, payload, _ = self.create(reference=["SUP-9"], kind=[""])
        self.assertEqual(status, 400, payload.decode())
        self.assertIn("kind", payload.decode())
        self.assertEqual(len(self.store.list_suppliers(self.cid)), 4)

    def test_order_second_fact_and_withdraw(self):
        first, second, third, fourth = self.build()
        # Remedied/substituted without remedy required.
        status, _, payload, _ = self.act(fourth["id"], "remedied", remedied_date="2027-03-20", description="done")
        self.assertEqual(status, 400)
        self.assertIn("remedy", payload.decode())
        # Remedy required before identified.
        status, _, payload, _ = self.act(
            fourth["id"], "require-remedy", remedy_required_date="2027-03-01", description="too early"
        )
        self.assertEqual(status, 400)
        self.assertIn("identified", payload.decode())
        # Second fact over recorded one.
        status, _, payload, _ = self.act(first["id"], "remedied", remedied_date="2027-02-21", description="again")
        self.assertEqual(status, 400)
        self.assertIn("already", payload.decode())
        # Substitution after remedied refused.
        status, _, payload, _ = self.act(
            first["id"],
            "substitute",
            substituted_date="2027-02-22",
            substitute_supplier="Other",
            description="not needed",
        )
        self.assertEqual(status, 400)
        self.assertIn("remedied", payload.decode())
        # Constraint carries: remedy requirement cannot be withdrawn
        # while a substitution stands on it.
        status, _, payload, _ = self.act(second["id"], "withdraw-remedy", reason="wrong entry")
        self.assertEqual(status, 400)
        self.assertIn("substitut", payload.decode())
        status, _, payload, _ = self.act(second["id"], "withdraw-substitution", reason="supplier remedied after all")
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.act(second["id"], "withdraw-remedy", reason="case was another supplier")
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_supplier(second["id"])
        self.assertIsNone(row["remedy_required_date"])
        self.assertIsNone(row["substituted_date"])
        self.assertIn("another supplier", row["history"])
        self.assertEqual(self.store.supplier_totals(self.cid)["open"], 3)
        self.assertEqual(third["reference"], "SUP-1751C")

    def test_correct_cancel_restore_and_archive_guard(self):
        first, _, _, _ = self.build()
        status, _, payload, _ = self.act(
            first["id"],
            "correct",
            supplier="Aggregate and sand supplier",
            description="forced labor case, remedy verified",
            reason="name as invoiced",
        )
        self.assertEqual(status, 303, payload.decode())
        row = self.store.get_supplier(first["id"])
        self.assertEqual(row["supplier"], "Aggregate and sand supplier")
        self.assertIn("name as invoiced", row["history"])
        status, _, payload, _ = self.act(first["id"], "cancel", reason="duplicate entry")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.supplier_totals(self.cid)["standing"], 3)
        status, _, payload, _ = self.act(first["id"], "restore", reason="was correct")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.supplier_totals(self.cid)["standing"], 4)
        self.store.set_archived(self.cid, True, "closed 1751")
        with self.assertRaises(ValueError):
            self.store.create_supplier(
                self.cid,
                {
                    "reference": "SUP-9",
                    "kind": "forced_labor",
                    "supplier": "x",
                    "identified_date": "2027-05-01",
                    "description": "case",
                },
            )
        with self.assertRaises(ValueError):
            self.store.set_supplier_status(first["id"], "cancelled", "no")

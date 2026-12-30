"""Site property register (SPD GCC 63.1).

Hand figures: PR-1 materials cement 500 bag, no termination;
PR-2 plant tower crane 1 unit, contractor default TERM-9 =>
deemed Employer's; PR-3 equipment mixer 2 unit, other
termination TERM-10 => not deemed by GCC 63.1; PR-4 temporary
works scaffold 120 m2, contractor default TERM-9 => deemed;
PR-5 works foundations 1 lot, no termination. Totals standing
5, each kind 1, deemed 2, other-termination 1, awaiting 2.
Cancel PR-4: standing 4, deemed 1; restore back to 5/2.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class SiteProperty2045Test(unittest.TestCase):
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
            "reference": ["PR-1"],
            "item": ["cement bags store"],
            "kind": ["materials"],
            "quantity": ["500"],
            "unit": ["bag"],
            "place": ["store A"],
            "outcome": ["no_termination"],
            "termination_reference": [""],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/site-property", form)

    def act(self, entry_id, action, **form):
        return self.post(
            f"/site-property/{entry_id}/{action}",
            {k: [v] for k, v in form.items()},
        )

    def seed(self):
        rows = [
            {},
            {
                "reference": ["PR-2"],
                "item": ["tower crane"],
                "kind": ["plant"],
                "quantity": ["1"],
                "unit": ["unit"],
                "place": ["north yard"],
                "outcome": ["contractor_default"],
                "termination_reference": ["TERM-9"],
            },
            {
                "reference": ["PR-3"],
                "item": ["concrete mixer"],
                "kind": ["equipment"],
                "quantity": ["2"],
                "unit": ["unit"],
                "place": ["batching area"],
                "outcome": ["other_termination"],
                "termination_reference": ["TERM-10"],
            },
            {
                "reference": ["PR-4"],
                "item": ["scaffold"],
                "kind": ["temporary_works"],
                "quantity": ["120"],
                "unit": ["m2"],
                "place": ["block B"],
                "outcome": ["contractor_default"],
                "termination_reference": ["TERM-9"],
            },
            {
                "reference": ["PR-5"],
                "item": ["foundations"],
                "kind": ["works"],
                "quantity": ["1"],
                "unit": ["lot"],
                "place": ["block C"],
            },
        ]
        for row in rows:
            status, _, payload, _ = self.create(**row)
            self.assertEqual(status, 303, payload.decode())

    def test_hand_figures(self):
        self.seed()
        totals = self.store.site_property_totals(self.cid)
        self.assertEqual(totals["standing"], 5)
        for kind in ("materials", "plant", "equipment", "temporary_works", "works"):
            self.assertEqual(totals[kind], 1, kind)
        self.assertEqual(totals["deemed_employer"], 2)
        self.assertEqual(totals["other_termination"], 1)
        self.assertEqual(totals["awaiting"], 2)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/site-property")
        self.assertEqual(status, 200)
        body = payload.decode()
        self.assertIn("deemed to be the property of the Employer", body)
        self.assertIn("GCC 63.1", body)
        self.assertIn("does not deem", body)

    def test_cancel_restore_and_correct(self):
        self.seed()
        rows = self.store.list_site_property(self.cid)
        pr4 = next(r for r in rows if r["reference"] == "PR-4")
        status, _, payload, _ = self.act(pr4["id"], "cancel", reason="counted twice")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.site_property_totals(self.cid)
        self.assertEqual((totals["standing"], totals["deemed_employer"]), (4, 1))
        status, _, payload, _ = self.act(pr4["id"], "restore", reason="count was right")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.site_property_totals(self.cid)
        self.assertEqual((totals["standing"], totals["deemed_employer"]), (5, 2))
        pr1 = next(r for r in rows if r["reference"] == "PR-1")
        status, _, payload, _ = self.act(
            pr1["id"],
            "correct",
            outcome="contractor_default",
            termination_reference="TERM-9",
            reason="termination recorded",
        )
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.site_property_totals(self.cid)
        self.assertEqual((totals["deemed_employer"], totals["awaiting"]), (3, 1))
        history = self.store.get_site_property(pr1["id"])["history"]
        self.assertIn("no_termination", history)

    def test_refusals_store_nothing(self):
        self.seed()
        bad = [
            {"reference": ["PR-1\u2060"]},
            {"reference": ["PR-6"], "kind": [""]},
            {"reference": ["PR-6"], "kind": ["vehicles"]},
            {"reference": ["PR-6"], "outcome": [""]},
            {"reference": ["PR-6"], "quantity": ["0"]},
            {"reference": ["PR-6"], "quantity": ["-3"]},
            {"reference": ["PR-6"], "quantity": ["many"]},
            {"reference": ["PR-6"], "unit": [""]},
            {"reference": ["PR-6"], "place": [""]},
            {"reference": ["PR-6"], "outcome": ["contractor_default"]},
            {"reference": ["PR-6"], "termination_reference": ["TERM-9"]},
        ]
        for over in bad:
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 400, (over, payload.decode()))
        self.assertEqual(self.store.site_property_totals(self.cid)["standing"], 5)


if __name__ == "__main__":
    unittest.main()

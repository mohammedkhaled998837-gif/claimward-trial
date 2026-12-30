"""Site findings register (SPD GCC 19.1).

Hand figures: SF-1542 fossil discovered 2027-02-01, fenced,
notified 2027-02-02, PM instruction 2027-02-05, Employer custody
2027-02-07: in custody. SF-1542B notified, no instruction:
awaiting PM instructions. SF-1542C discovered 2027-02-10, not
fenced, not notified: awaiting notification, 10 days at as-of
2027-02-20. SF-1542D instructed, no custody: awaiting custody.
Totals standing 4, awaiting notification 1, awaiting instruction
1, awaiting custody 1, in custody 1, not fenced 1.
"""

import unittest

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class SiteFindings1542Test(unittest.TestCase):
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
            "reference": ["SF-1542"],
            "discovery_date": ["2027-02-01"],
            "kind": ["fossil"],
            "description": ["Ammonite bed, trench 4"],
            "fenced": ["yes"],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/site-findings", form)

    def act(self, finding_id, action, **form):
        return self.post(f"/site-findings/{finding_id}/{action}", {k: [v] for k, v in form.items()})

    def build(self):
        for over in (
            {},
            {
                "reference": ["SF-1542B"],
                "discovery_date": ["2027-02-03"],
                "kind": ["coin_or_antiquity"],
                "description": ["Coin hoard"],
            },
            {
                "reference": ["SF-1542C"],
                "discovery_date": ["2027-02-10"],
                "kind": ["structure"],
                "description": ["Old foundation wall"],
                "fenced": ["no"],
            },
            {
                "reference": ["SF-1542D"],
                "discovery_date": ["2027-02-12"],
                "kind": ["other_interest"],
                "description": ["Carved stone"],
            },
        ):
            status, _, payload, _ = self.create(**over)
            self.assertEqual(status, 303, payload.decode())
        first, second, third, fourth = self.store.list_site_findings(self.cid)
        for fid, action, form in (
            (first["id"], "notify", {"notification_date": "2027-02-02"}),
            (first["id"], "instruct", {"instruction_date": "2027-02-05", "instruction_reference": "INS-1"}),
            (first["id"], "custody", {"custody_date": "2027-02-07", "custody_reference": "CUS-1"}),
            (second["id"], "notify", {"notification_date": "2027-02-03"}),
            (fourth["id"], "notify", {"notification_date": "2027-02-13"}),
            (fourth["id"], "instruct", {"instruction_date": "2027-02-15", "instruction_reference": "INS-4"}),
        ):
            status, _, payload, _ = self.act(fid, action, **form)
            self.assertEqual(status, 303, payload.decode())
        return first, second, third, fourth

    def test_totals_and_awaiting_notification_as_of(self):
        self.build()
        totals = self.store.site_finding_totals(self.cid)
        self.assertEqual(totals["standing"], 4)
        self.assertEqual(totals["awaiting_notification"], 1)
        self.assertEqual(totals["awaiting_instruction"], 1)
        self.assertEqual(totals["awaiting_custody"], 1)
        self.assertEqual(totals["in_custody"], 1)
        self.assertEqual(totals["not_fenced"], 1)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/site-findings?as_of=2027-02-20")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("awaiting PM notification", text)
        self.assertIn("10 days", text)
        self.assertIn("in Employer custody", text)
        status, _, payload, _ = self.get(f"/contracts/{self.cid}/site-findings")
        self.assertEqual(status, 200)
        self.assertIn("as_of", payload.decode())
        self.assertNotIn("10 days", payload.decode())

    def test_duplicate_variant_and_blank_choices_refused(self):
        self.build()
        status, _, payload, _ = self.create(reference=[" sf\u2060-1542 "])
        self.assertEqual(status, 400)
        self.assertIn("SF-1542", payload.decode())
        self.assertEqual(len(self.store.list_site_findings(self.cid)), 4)
        status, _, payload, _ = self.create(reference=["SF-9"], kind=[""])
        self.assertEqual(status, 400)
        self.assertIn("kind", payload.decode())
        status, _, payload, _ = self.create(reference=["SF-9"], fenced=[""])
        self.assertEqual(status, 400)
        self.assertIn("fenced", payload.decode())
        self.assertEqual(len(self.store.list_site_findings(self.cid)), 4)

    def test_date_order_second_fact_and_withdraw(self):
        first, second, third, _ = self.build()
        status, _, payload, _ = self.act(third["id"], "notify", notification_date="2027-02-09")
        self.assertEqual(status, 400)
        self.assertIn("2027-02-10", payload.decode())
        self.assertIsNone(self.store.get_site_finding(third["id"])["notification_date"])
        status, _, payload, _ = self.act(
            third["id"], "instruct", instruction_date="2027-02-15", instruction_reference="INS-3"
        )
        self.assertEqual(status, 400)
        self.assertIn("notification", payload.decode())
        status, _, payload, _ = self.act(first["id"], "notify", notification_date="2027-02-03")
        self.assertEqual(status, 400)
        self.assertIn("already", payload.decode())
        status, _, payload, _ = self.act(first["id"], "withdraw-custody", reason="wrong receipt")
        self.assertEqual(status, 303, payload.decode())
        totals = self.store.site_finding_totals(self.cid)
        self.assertEqual(totals["in_custody"], 0)
        self.assertEqual(totals["awaiting_custody"], 2)
        self.assertIn("wrong receipt", self.store.get_site_finding(first["id"])["history"])
        status, _, payload, _ = self.act(second["id"], "custody", custody_date="2027-02-02", custody_reference="C-2")
        self.assertEqual(status, 400)
        self.assertIn("2027-02-03", payload.decode())

    def test_cancel_restore_and_archive_guard(self):
        first, _, _, _ = self.build()
        status, _, payload, _ = self.act(first["id"], "cancel", reason="duplicate entry")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.site_finding_totals(self.cid)["standing"], 3)
        status, _, payload, _ = self.act(first["id"], "restore", reason="was correct")
        self.assertEqual(status, 303, payload.decode())
        self.assertEqual(self.store.site_finding_totals(self.cid)["standing"], 4)
        self.store.set_archived(self.cid, True, "closed 1542")
        with self.assertRaises(ValueError):
            self.store.create_site_finding(
                self.cid,
                {
                    "reference": "SF-9",
                    "discovery_date": "2027-03-09",
                    "kind": "fossil",
                    "description": "x",
                    "fenced": "yes",
                },
            )
        with self.assertRaises(ValueError):
            self.store.set_site_finding_status(first["id"], "cancelled", "no")

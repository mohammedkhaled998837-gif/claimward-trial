"""Security of the site register (SPD GCC 29.1).

Hand figures: SEC-1710 security plan submitted 2027-01-05, PM
no-objection 2027-01-12. SEC-1710B revised plan submitted
2027-06-01, no decision: awaiting No-objection, 14 days
waiting at as-of 2027-06-15. AUTH-1710 authorized-personnel
notice 2027-01-20. GUARD-1710 retained 2027-01-15, background
check 2027-01-16, training 2027-01-18: complete.
GUARD-1710B retained 2027-02-01, check 2027-02-02, no
training: missing training. INC-1710 unauthorized person
2027-03-03 removed. FORCE-1710 use of force 2027-03-10
defensive; FORCE-1710B 2027-03-11 other purpose, named not
preventive/defensive. Totals standing 8, plans 2,
awaiting_no_objection 1, no_objection 1, objected 0,
authorized_notices 1, security_personnel 2, missing_check 0,
missing_training 1, unauthorized_incidents 1, use_of_force 2,
force_not_preventive_defensive 1.
"""

import unittest
from datetime import date

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM


class SiteSecurity1710Test(unittest.TestCase):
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

    def record(self, **over):
        form = {
            "reference": ["SEC-1710"],
            "kind": ["security_plan"],
            "subject": ["Security management plan, first issue"],
            "event_date": ["2027-01-05"],
            "description": ["Fencing, gate control, night patrols"],
            "purpose": [""],
        }
        form.update(over)
        return self.post(f"/contracts/{self.cid}/site-security", form)

    def rows(self):
        return {r["reference"]: r for r in self.store.list_site_security_records(self.cid)}

    def action(self, reference, action, **form):
        rid = self.rows()[reference]["id"]
        return self.post(f"/site-security/{rid}/{action}", {k: [v] for k, v in form.items()})

    def test_register_plan_personnel_and_incidents(self):
        self.assertEqual(self.record()[0], 303)
        # duplicate identity variant refused, nothing stored
        status, _, payload, _ = self.record(reference=[" sec\u2060-1710 "])
        self.assertEqual(status, 400)
        self.assertIn("SEC-1710", payload.decode())
        self.assertEqual(len(self.rows()), 1)
        # blank kind refused: explicit choice, no default
        status, _, _, _ = self.record(reference=["SEC-X"], kind=[""])
        self.assertEqual(status, 400)
        self.assertEqual(len(self.rows()), 1)
        # use of force without explicit purpose refused
        status, _, _, _ = self.record(reference=["FORCE-X"], kind=["use_of_force"], event_date=["2027-03-10"])
        self.assertEqual(status, 400)
        self.assertEqual(len(self.rows()), 1)

        self.assertEqual(
            self.record(
                reference=["SEC-1710B"],
                subject=["Security management plan, revised"],
                event_date=["2027-06-01"],
                description=["Added second gate and lighting"],
            )[0],
            303,
        )
        self.assertEqual(
            self.record(
                reference=["AUTH-1710"],
                kind=["authorized_notice"],
                subject=["Employer's other contractor crew"],
                event_date=["2027-01-20"],
                description=["PM notice identifying authorized personnel"],
            )[0],
            303,
        )
        self.assertEqual(
            self.record(
                reference=["GUARD-1710"],
                kind=["security_personnel"],
                subject=["Guard A"],
                event_date=["2027-01-15"],
                description=["Retained for night security"],
            )[0],
            303,
        )
        self.assertEqual(
            self.record(
                reference=["GUARD-1710B"],
                kind=["security_personnel"],
                subject=["Guard B"],
                event_date=["2027-02-01"],
                description=["Retained for gate security"],
            )[0],
            303,
        )
        self.assertEqual(
            self.record(
                reference=["INC-1710"],
                kind=["unauthorized_incident"],
                subject=["Unauthorized person at north fence"],
                event_date=["2027-03-03"],
                description=["Found inside fence, removed from site"],
            )[0],
            303,
        )
        self.assertEqual(
            self.record(
                reference=["FORCE-1710"],
                kind=["use_of_force"],
                subject=["Gate incident"],
                event_date=["2027-03-10"],
                description=["Proportionate defensive force at gate"],
                purpose=["defensive"],
            )[0],
            303,
        )
        self.assertEqual(
            self.record(
                reference=["FORCE-1710B"],
                kind=["use_of_force"],
                subject=["Yard incident"],
                event_date=["2027-03-11"],
                description=["Force used to move a protester"],
                purpose=["other"],
            )[0],
            303,
        )

        # PM No-objection on the first plan; decision before
        # submission refused named, nothing changed
        status, _, payload, _ = self.action("SEC-1710", "decision", decision="no_objection", decision_date="2027-01-04")
        self.assertEqual(status, 400)
        self.assertIn("2027-01-05", payload.decode())
        self.assertIsNone(self.rows()["SEC-1710"]["decision"])
        self.assertEqual(
            self.action("SEC-1710", "decision", decision="no_objection", decision_date="2027-01-12")[0],
            303,
        )
        # second decision over a recorded one refused
        status, _, _, _ = self.action("SEC-1710", "decision", decision="objection", decision_date="2027-01-13")
        self.assertEqual(status, 400)
        self.assertEqual(self.rows()["SEC-1710"]["decision"], "no_objection")
        # decision on a non-plan refused named
        status, _, _, _ = self.action("GUARD-1710", "decision", decision="no_objection", decision_date="2027-01-16")
        self.assertEqual(status, 400)

        # background check + training for Guard A; check on a
        # plan refused; check before retained date refused
        status, _, _, _ = self.action("SEC-1710", "check", fact_date="2027-01-16")
        self.assertEqual(status, 400)
        status, _, _, _ = self.action("GUARD-1710", "check", fact_date="2027-01-14")
        self.assertEqual(status, 400)
        self.assertIsNone(self.rows()["GUARD-1710"]["check_date"])
        self.assertEqual(self.action("GUARD-1710", "check", fact_date="2027-01-16")[0], 303)
        self.assertEqual(self.action("GUARD-1710", "training", fact_date="2027-01-18")[0], 303)
        self.assertEqual(self.action("GUARD-1710B", "check", fact_date="2027-02-02")[0], 303)

        counts = self.store.site_security_counts(self.cid, date(2027, 6, 15))
        self.assertEqual(
            counts,
            {
                "standing": 8,
                "plans": 2,
                "awaiting_no_objection": 1,
                "no_objection": 1,
                "objected": 0,
                "authorized_notices": 1,
                "security_personnel": 2,
                "missing_check": 0,
                "missing_training": 1,
                "unauthorized_incidents": 1,
                "use_of_force": 2,
                "force_not_preventive_defensive": 1,
            },
        )

        status, _, payload, _ = self.get(f"/contracts/{self.cid}/site-security?as_of=2027-06-15")
        self.assertEqual(status, 200)
        text = payload.decode()
        self.assertIn("14 day(s) waiting", text)
        self.assertIn("missing training", text)
        self.assertIn("not preventive/defensive", text)
        self.assertIn("GCC 29.1", text)

    def test_withdraw_correct_cancel_restore(self):
        self.assertEqual(self.record()[0], 303)
        self.assertEqual(
            self.action("SEC-1710", "decision", decision="objection", decision_date="2027-01-12")[0],
            303,
        )
        counts = self.store.site_security_counts(self.cid, None)
        self.assertEqual(counts["objected"], 1)
        # withdraw decision with reason, then record No-objection
        self.assertEqual(
            self.action("SEC-1710", "withdraw-decision", reason="PM withdrew objection")[0],
            303,
        )
        self.assertIsNone(self.rows()["SEC-1710"]["decision"])
        self.assertIn("objection", self.rows()["SEC-1710"]["history"])
        self.assertEqual(
            self.action("SEC-1710", "decision", decision="no_objection", decision_date="2027-01-20")[0],
            303,
        )
        # correct description with reason, history kept
        self.assertEqual(
            self.action(
                "SEC-1710",
                "correct",
                description="Fencing, gate control, patrols, lighting",
                reason="lighting omitted",
            )[0],
            303,
        )
        self.assertIn("lighting omitted", self.rows()["SEC-1710"]["history"])
        # cancel removes from standing counts; restore returns it
        self.assertEqual(self.action("SEC-1710", "cancel", reason="superseded plan")[0], 303)
        self.assertEqual(self.store.site_security_counts(self.cid, None)["standing"], 0)
        status, _, _, _ = self.action("SEC-1710", "decision", decision="objection", decision_date="2027-02-01")
        self.assertEqual(status, 400)
        self.assertEqual(self.action("SEC-1710", "restore", reason="plan reinstated")[0], 303)
        self.assertEqual(self.store.site_security_counts(self.cid, None)["standing"], 1)

    def test_personnel_withdraw_check_and_training(self):
        self.assertEqual(
            self.record(
                reference=["GUARD-1710"],
                kind=["security_personnel"],
                subject=["Guard A"],
                event_date=["2027-01-15"],
                description=["Retained for night security"],
            )[0],
            303,
        )
        self.assertEqual(self.action("GUARD-1710", "check", fact_date="2027-01-16")[0], 303)
        self.assertEqual(self.action("GUARD-1710", "training", fact_date="2027-01-18")[0], 303)
        counts = self.store.site_security_counts(self.cid, None)
        self.assertEqual(counts["missing_check"], 0)
        self.assertEqual(counts["missing_training"], 0)
        self.assertEqual(
            self.action("GUARD-1710", "withdraw-training", reason="training record was another guard")[0],
            303,
        )
        counts = self.store.site_security_counts(self.cid, None)
        self.assertEqual(counts["missing_training"], 1)
        self.assertIn("2027-01-18", self.rows()["GUARD-1710"]["history"])


if __name__ == "__main__":
    unittest.main()

"""Week of the agreed five, then the handover report (GCC 60).

Hand calculation first (Decimal): the five-week ends materials cum
6,000.00, diary labor 96/80 and equipment 16/12, nothing blocked,
cost forecast 270,000 / margin 30,000, purchase payable 15,000,
claim 2 net 7,650.00. Handover documents then recorded:
AB-3222 as-built due 2027-01-15, PCC withholding 10,000 EGP,
supplied 2027-01-14 awaiting PM approval; OM-3222 manuals due
2027-01-10, withholding 5,000 written "egp" (same currency,
another case), not supplied; TR-3222 other due 2027-01-20,
withholding 700 USD, supplied 2027-01-16 awaiting approval.
Report at 2027-01-16: AB counts 10,000 and OM, overdue by 6 days,
counts 5,000, one EGP line of 15,000; TR counts 700 USD alone,
never converted. Approving AB leaves EGP 5,000; supplying OM late
on 2027-01-17 still counts until approval on 2027-01-18 releases
it. Cancelling TR leaves nothing, restoring brings USD 700 back,
withdrawing AB approval brings EGP 10,000 back. Exposure is
reported only: the five numbers and claim 2 net never move.
"""

from datetime import date
from decimal import Decimal

from claimward.store_handover import handover_exposure
from tests.test_week_five3049 import WeekFiveTest

D = Decimal


class WeekFiveHandoverTest(WeekFiveTest):
    def record(self, cid: int, **over: list[str]) -> tuple[int, str, bytes, dict[str, str]]:
        form = {
            "reference": ["AB-3222"],
            "kind": ["as_built"],
            "kind_other": [""],
            "due_date": ["2027-01-15"],
            "withholding_amount": ["10000"],
            "currency": ["EGP"],
        }
        form.update(over)
        return self.post(f"/contracts/{cid}/handover-documents", form)

    def exposure(self, cid: int, as_of: date) -> dict[str, Decimal]:
        return handover_exposure(self.store.list_handover_documents(cid), as_of)

    def five_unchanged(self, cid: int) -> None:
        self.assertEqual(self.store.materials_totals(cid)["claim_cum"], D("6000.00"))
        totals = self.store.site_diary_totals(cid)
        self.assertEqual((totals["labor_gross"], totals["labor_productive"]), (D("96"), D("80")))
        self.assertEqual((totals["equipment_gross"], totals["equipment_productive"]), (D("16"), D("12")))
        self.assertEqual(self.store.blocked_boq_items(cid), [])
        cost = self.store.cost_position_summary(cid)
        self.assertEqual((cost["forecast_final_cost"], cost["margin"]), (D("270000"), D("30000")))
        po = self.store.list_purchase_orders(cid)[0]
        self.assertEqual(self.store.purchase_match(po["id"])["payable_total"], D("15000"))
        claim2 = int(self.store.list_claims(cid)[-1]["id"])
        self.assertEqual(self.summary(claim2)["net_current"], D("7650.00"))

    def test_handover_report_over_the_five(self) -> None:
        super().test_five_together_one_week()
        cid = int(self.store.list_contracts()[0]["id"])
        self.five_unchanged(cid)

        status, _, payload, _ = self.record(cid)
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.record(
            cid,
            reference=["OM-3222"],
            kind=["manuals"],
            due_date=["2027-01-10"],
            withholding_amount=["5000"],
            currency=["egp"],
        )
        self.assertEqual(status, 303, payload.decode())
        status, _, payload, _ = self.record(
            cid,
            reference=["TR-3222"],
            kind=["other"],
            kind_other=["training records"],
            due_date=["2027-01-20"],
            withholding_amount=["700"],
            currency=["USD"],
        )
        self.assertEqual(status, 303, payload.decode())
        docs = {d["reference"]: d for d in self.store.list_handover_documents(cid)}
        ab, om, tr = docs["AB-3222"], docs["OM-3222"], docs["TR-3222"]

        # Refusals store nothing: same reference in another case,
        # empty PCC amount, no kind chosen.
        for over in (
            {"reference": ["ab-3222"]},
            {"reference": ["XX-3222"], "withholding_amount": [""]},
            {"reference": ["YY-3222"], "kind": [""]},
        ):
            status, _, payload, _ = self.record(cid, **over)
            self.assertNotEqual(status, 303, payload.decode())
        self.assertEqual(len(self.store.list_handover_documents(cid)), 3)

        self.ok(f"/handover-documents/{ab['id']}/supply", {"supplied_date": ["2027-01-14"]})
        self.ok(f"/handover-documents/{tr['id']}/supply", {"supplied_date": ["2027-01-16"]})

        # Approval before supply, and approval dated before supply.
        status, _, payload, _ = self.post(f"/handover-documents/{om['id']}/approve", {"approved_date": ["2027-01-16"]})
        self.assertNotEqual(status, 303, payload.decode())
        self.assertIn("not been supplied", payload.decode())
        status, _, payload, _ = self.post(f"/handover-documents/{ab['id']}/approve", {"approved_date": ["2027-01-13"]})
        self.assertNotEqual(status, 303, payload.decode())
        self.assertIsNone(self.store.get_handover_document(ab["id"])["approved_date"])

        # The report at 2027-01-16, by hand above: one EGP line.
        self.assertEqual(
            self.exposure(cid, date(2027, 1, 16)),
            {"EGP": D("15000"), "USD": D("700")},
        )
        status, _, payload, _ = self.app.handle(
            "GET", f"/contracts/{cid}/handover-documents?as_of=2027-01-16", {}, None
        )
        self.assertEqual(status, 200, payload.decode())
        body = payload.decode()
        self.assertIn("overdue by 6 days", body)
        self.assertIn("awaiting PM approval", body)
        self.assertIn("15,000.00", body)
        self.assertIn("700.00", body)
        self.five_unchanged(cid)

        # Approve AB: EGP exposure falls to the manuals alone.
        self.ok(f"/handover-documents/{ab['id']}/approve", {"approved_date": ["2027-01-16"]})
        self.assertEqual(
            self.exposure(cid, date(2027, 1, 16)),
            {"EGP": D("5000"), "USD": D("700")},
        )

        # Supply OM late: still counts until PM approval releases it.
        self.ok(f"/handover-documents/{om['id']}/supply", {"supplied_date": ["2027-01-17"]})
        self.assertEqual(self.exposure(cid, date(2027, 1, 17))["EGP"], D("5000"))
        self.ok(f"/handover-documents/{om['id']}/approve", {"approved_date": ["2027-01-18"]})
        self.assertEqual(self.exposure(cid, date(2027, 1, 18)), {"USD": D("700")})

        # Cancel TR with a reason: nothing stands. Restore: back.
        self.ok(f"/handover-documents/{tr['id']}/cancel", {"reason": ["PCC does not require it"]})
        self.assertEqual(self.exposure(cid, date(2027, 1, 18)), {})
        self.ok(f"/handover-documents/{tr['id']}/restore", {"reason": ["PCC does require it"]})
        self.assertEqual(self.exposure(cid, date(2027, 1, 18)), {"USD": D("700")})

        # Withdraw AB approval: its 10,000 stands again, then release.
        self.ok(
            f"/handover-documents/{ab['id']}/withdraw-approval",
            {"reason": ["approval letter was for another package"]},
        )
        self.assertEqual(
            self.exposure(cid, date(2027, 1, 18)),
            {"EGP": D("10000"), "USD": D("700")},
        )
        self.ok(f"/handover-documents/{ab['id']}/approve", {"approved_date": ["2027-01-19"]})
        self.assertEqual(self.exposure(cid, date(2027, 1, 19)), {"USD": D("700")})
        self.five_unchanged(cid)

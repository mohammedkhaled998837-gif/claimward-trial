"""Contract page order: numbers first, 10 monthly links, rest grouped.

Before-state captured on the base commit for a fresh contract:
176 hrefs, all unique (173 register links incl. /report, plus
the skip link, all-contracts and claims/new). The reorder must
keep exactly that href set: every existing page keeps exactly
one link, no page gained or lost.
"""

import re
import unittest
from collections import Counter
from decimal import Decimal

from claimward.store import Store
from claimward.web import App
from tests.test_web_day import CONTRACT_FORM

# Frozen before-list: contract-relative slugs, plus the three
# hrefs that are not under /contracts/<id>/.
BEFORE = (
    "#main-content / /report acceleration-proposals accommodation-inspection adjudicator advance-forecast "
    "advance-instalments advance-use aging alcohol-drugs area-activities area-permits arms-ammunition "
    "avoidable-costs award-notifications award-rejections bank-audits bank-sanctions beneficial-ownership "
    "bid-exchange-rates bid-securities bid-validity blasting bonds cash-flow-forecasts certificates "
    "cesmp-compliance child-labor claim-calendar claim-events claims/new code-of-conduct commencement "
    "commissions community-liaison compensation-events completion-requests consent-permit-compliance "
    "contract-documents contract-exchange-rates cost-codes currency-proportions cyber-security dayworks "
    "defect-checks defect-tests defects design-parts disorderly-conduct disputes dust-control "
    "early-warnings earned-value employer-insurance employment-records environment environmentalist "
    "erosion-control ethics-requirements extensions extraction-areas final-accounts final-checklist "
    "foodstuffs forced-labor foreign-personnel frustration-events funeral-arrangements gender-metric "
    "grievances grievances-metric handover-documents health-safety health-services hsmp-compliance "
    "incident-notifications index-corrections induction-training insurance insurance-alterations "
    "insurance-conditions interpretation-queries key-personnel labor-conditions landowner-agreements "
    "language-law ld-forecast ld-overpayments loan-suspensions local-labor materials measure-book "
    "meetings misprocurement mobilization next-claim-forecast nominated-parties non-discrimination "
    "non-project-incidents ordered-delays other-contractors personnel-leave personnel-training "
    "pest-nuisance plant-hire pm-communications practice-classifications preliminaries procurement "
    "program-reports progress-es-metrics project-vehicle-incidents purchase-orders qc-tests "
    "quarry-relocation rate-adjustment-cap rate-breakdowns rate-variance regulator-interactions repairs "
    "repatriation retention-forecast retention-substitutions risk-events road-safety safety-officer "
    "sanctioned-participation sea-sh-prevention-training seash-compliance seash-declarations "
    "sectional-completion securities sensitization-training settings signage site-access site-data "
    "site-diary site-findings site-possession site-property site-security snagging sociologist "
    "spill-cleanups staff-facilities stakeholders subcontract-approvals subcontractors suppliers "
    "tax-adjustments temporary-works tender-bids termination-payments terminations toolbox-talks "
    "transmittals tree-plantings unpriced-items unresolved-es-issues value-engineering "
    "variation-decisions variation-programs variation-quotations variation-rates vehicle-condition "
    "vo-aging wastage waste-management water-supply water-swamp-protection work-permits "
    "worker-accommodations worker-ppe workers-organizations "
).split()

MONTHLY = [
    "claims/new",
    "measure-book",
    "vo-aging",
    "certificates",
    "materials",
    "subcontractors",
    "purchase-orders",
    "site-diary",
    "retention-forecast",
    "claim-calendar",
]

MONTHLY_LABELS = [
    "Payment claims",
    "Measurement",
    "Variation orders",
    "Payments",
    "Materials on site",
    "Subcontractors",
    "Purchases",
    "Site diary",
    "Retention",
    "Claim calendar",
]


class ContractPageOrderTest(unittest.TestCase):
    def setUp(self):
        self.store = Store(":memory:")
        self.app = App(self.store)
        form = dict(CONTRACT_FORM)
        form["csrf_token"] = [self.app.csrf_token]
        status, _, payload, headers = self.app.handle("POST", "/contracts", form, None)
        self.assertEqual(status, 303, payload.decode())
        self.cid = int(headers["Location"].rsplit("/", 1)[1])
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}", {}, None)
        self.assertEqual(status, 200, payload.decode())
        self.html = payload.decode()
        self.hrefs = re.findall(r"href='([^']*)'", self.html)

    def tearDown(self):
        self.store.close()

    def slug(self, href):
        prefix = f"/contracts/{self.cid}/"
        return href[len(prefix) :] if href.startswith(prefix) else href

    def test_href_set_unchanged_and_no_duplicates(self):
        slugs = [self.slug(h) for h in self.hrefs]
        self.assertEqual(len(slugs), len(set(slugs)), [s for s, n in Counter(slugs).items() if n > 1])
        self.assertEqual(set(slugs), set(BEFORE))
        self.assertEqual(len(slugs), 176)

    def test_numbers_first_then_ten_monthly_in_order(self):
        monthly_hrefs = [f"/contracts/{self.cid}/{s}" for s in MONTHLY]
        positions = [self.html.index(f"href='{h}'") for h in monthly_hrefs]
        self.assertEqual(positions, sorted(positions), "monthly links out of order")
        # Header numbers come before the first monthly link.
        self.assertLess(self.html.index("Original contract amount"), positions[0])
        self.assertLess(self.html.index("Certified cumulative to date"), positions[0])
        # No register link sits between the numbers and the monthly ten:
        # the first grouped link is after the last monthly link.
        first_details = self.html.index("<details")
        self.assertGreater(first_details, positions[-1])
        for label, pos in zip(MONTHLY_LABELS, positions):
            self.assertIn(label, self.html[pos : pos + 200])
        # With a claim on record the position block itself renders,
        # and it too sits before the monthly links; the only new
        # href is that claim's own page.
        claim_id = self.store.create_claim(
            self.cid, "2027-01-01", "2027-01-31", 0, Decimal(0), Decimal(0), Decimal(0), {}
        )
        status, _, payload, _ = self.app.handle("GET", f"/contracts/{self.cid}", {}, None)
        self.assertEqual(status, 200, payload.decode())
        html = payload.decode()
        first_monthly = html.index(f"href='/contracts/{self.cid}/claims/new'")
        self.assertLess(html.index("Contract position"), first_monthly)
        self.assertLess(html.index("Owner payments"), first_monthly)
        slugs = [self.slug(h) for h in re.findall(r"href='([^']*)'", html)]
        self.assertEqual(set(slugs), set(BEFORE) | {f"/claims/{claim_id}"})
        self.assertEqual(len(slugs), len(set(slugs)))

    def test_rest_in_closed_named_groups_with_search(self):
        groups = re.findall(r"<details([^>]*)>\s*<summary>(.*?)</summary>(.*?)</details>", self.html, re.S)
        self.assertGreaterEqual(len(groups), 4)
        grouped = []
        for attrs, summary, inner in groups:
            self.assertNotIn("open", attrs, f"group starts open: {summary}")
            self.assertTrue(re.sub(r"<[^>]+>", "", summary).strip(), "group without a name")
            grouped += [self.slug(h) for h in re.findall(r"href='([^']*)'", inner)]
        # Everything except skip/all-contracts/monthly is grouped, once.
        expected = set(BEFORE) - {"#main-content", "/"} - set(MONTHLY)
        self.assertEqual(set(grouped), expected)
        self.assertEqual(len(grouped), len(expected))
        # Monthly links are not inside any group.
        for slug in MONTHLY:
            self.assertNotIn(slug, grouped)
        # Search box filtering the grouped links.
        self.assertRegex(self.html, r"<input[^>]*type='search'")
        self.assertIn("contract-link-search", self.html)


if __name__ == "__main__":
    unittest.main()

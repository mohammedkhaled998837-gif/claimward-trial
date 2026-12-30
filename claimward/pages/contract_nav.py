"""Register links shown on the contract detail page.

Order is the monthly user's order: the ten links used every
month first, then every other register link exactly once, in
closed named groups the search box filters. No register or
route lives here; this module only arranges links to pages
that already exist.
"""

from __future__ import annotations

# The ten monthly-work links, in the order they are worked.
MONTHLY_LINKS: tuple[tuple[str, str], ...] = (
    ("claims/new", "Payment claims (new claim)"),
    ("measure-book", "Measurement (measurement book)"),
    ("vo-aging", "Variation orders (variation aging)"),
    ("certificates", "Payments (payment certificates)"),
    ("materials", "Materials on site"),
    ("subcontractors", "Subcontractors"),
    ("purchase-orders", "Purchases (purchase orders)"),
    ("site-diary", "Site diary"),
    ("retention-forecast", "Retention (retention forecast)"),
    ("claim-calendar", "Claim calendar"),
)

# Every remaining register link, grouped by the work it
# belongs to. "report" is the one link not under the contract.
LINK_GROUPS: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
    (
        "Money, forecasts & reports",
        (
            ("report", "Quarterly / annual report"),
            ("cash-flow-forecasts", "Cost to complete &amp; cash flow forecasts"),
            ("final-checklist", "Final account checklist"),
            ("wastage", "Material wastage"),
            ("rate-variance", "Rate variance"),
            ("preliminaries", "Preliminaries"),
            ("earned-value", "Earned value"),
            ("tender-bids", "Tender comparison"),
            ("ld-forecast", "Delay damages forecast"),
            ("advance-forecast", "Advance recovery forecast"),
            ("cost-codes", "Cost codes"),
            ("advance-instalments", "Advance instalments"),
            ("aging", "Receivables aging"),
            ("securities", "Performance security"),
            ("commissions", "Commission disclosure"),
            ("loan-suspensions", "Loan suspension"),
            ("tax-adjustments", "Tax adjustments"),
            ("bid-exchange-rates", "Bid exchange rates"),
            ("termination-payments", "Payment upon termination"),
            ("currency-proportions", "Currency proportions"),
            ("index-corrections", "Price-index corrections"),
            ("retention-substitutions", "Retention guarantee substitution"),
            ("avoidable-costs", "Avoidable costs"),
            ("bonds", "Bonds and guarantees"),
            ("next-claim-forecast", "Next-claim forecast"),
            ("unpriced-items", "Unpriced items"),
            ("rate-breakdowns", "Rate cost breakdowns"),
            ("final-accounts", "Final account submissions"),
            ("rate-adjustment-cap", "Rate adjustment cap"),
            ("advance-use", "Advance payment use"),
            ("ld-overpayments", "Liquidated damages overpayments"),
            ("contract-exchange-rates", "Contract exchange rates"),
            ("bid-securities", "Bid security"),
            ("value-engineering", "Value engineering"),
        ),
    ),
    (
        "Variations, claims & disputes",
        (
            ("claim-events", "Claims &amp; prolongation"),
            ("early-warnings", "Early warning"),
            ("ordered-delays", "Ordered delays"),
            ("adjudicator", "Adjudicator"),
            ("disputes", "Disputes"),
            ("compensation-events", "Compensation events"),
            ("interpretation-queries", "Interpretation queries"),
            ("acceleration-proposals", "Acceleration proposals"),
            ("variation-quotations", "Variation quotations"),
            ("variation-programs", "Variations in updated Program"),
            ("variation-rates", "Variation rate basis"),
            ("variation-decisions", "Variation decisions"),
            ("completion-requests", "Completion certificate requests"),
            ("frustration-events", "Release from performance"),
        ),
    ),
    (
        "Programme, handover & completion",
        (
            ("extensions", "Completion extension"),
            ("handover-documents", "As-built &amp; manuals"),
            ("program-reports", "Program &amp; progress"),
            ("meetings", "Management meetings"),
            ("site-possession", "Site possession"),
            ("commencement", "Commencement &amp; Program"),
            ("sectional-completion", "Sectional completion"),
            ("transmittals", "Transmittals"),
            (
                "temporary-works",
                "RFI, submittals, drawing revisions &amp; temporary works",
            ),
            ("design-parts", "Contractor design parts"),
        ),
    ),
    (
        "Quality & defects",
        (
            ("defects", "Defect notices"),
            ("snagging", "Snagging"),
            ("qc-tests", "QC tests"),
            ("defect-checks", "Defect checks"),
            ("repairs", "Cost of repairs"),
            ("defect-tests", "Defect tests"),
        ),
    ),
    (
        "Site, safety & environment",
        (
            ("site-findings", "Site findings"),
            ("site-access", "Site access &amp; audit"),
            ("mobilization", "Mobilization &amp; C-ESMP"),
            ("other-contractors", "Other contractors"),
            ("site-security", "Site security"),
            ("site-data", "Site data"),
            ("environment", "Environment protection"),
            ("health-safety", "Health and safety"),
            ("risk-events", "Risk events"),
            ("incident-notifications", "Incident notifications"),
            ("worker-ppe", "Workers, PPE and violations"),
            ("blasting", "Blasting"),
            ("extraction-areas", "Extraction areas"),
            ("erosion-control", "Erosion control"),
            ("dust-control", "Dust control"),
            ("water-swamp-protection", "Water/swamp protection"),
            ("hsmp-compliance", "HSMP compliance"),
            ("spill-cleanups", "Spill clean-ups"),
            ("waste-management", "Waste management"),
            ("tree-plantings", "Tree plantings"),
            ("cesmp-compliance", "C-ESMP/ESIP compliance"),
            ("unresolved-es-issues", "Unresolved ES issues"),
            ("progress-es-metrics", "Progress report ES metrics"),
            ("environmentalist", "Environmentalist supervision"),
            ("vehicle-condition", "Vehicle/equipment condition"),
            ("project-vehicle-incidents", "Project vehicle incidents"),
            ("non-project-incidents", "Non-project vehicle incidents"),
            ("quarry-relocation", "Quarry relocation and compensation"),
            ("road-safety", "Road safety"),
            ("area-activities", "Area activities"),
            ("area-permits", "Area permits and consents"),
            ("landowner-agreements", "Landowner agreements"),
            ("safety-officer", "Safety officer supervision"),
            ("health-services", "Health services"),
            ("toolbox-talks", "Toolbox talks and training"),
            ("sensitization-training", "Sensitization training"),
            ("sociologist", "Sociologist supervision"),
            ("community-liaison", "Community liaison supervision"),
            ("signage", "Signage"),
            ("consent-permit-compliance", "Consent/permit compliance"),
            ("regulator-interactions", "Regulator interactions"),
        ),
    ),
    (
        "Labour & personnel",
        (
            ("code-of-conduct", "Code of conduct"),
            ("key-personnel", "Key personnel &amp; equipment"),
            ("employment-records", "Employment records"),
            ("foreign-personnel", "Foreign personnel"),
            ("personnel-leave", "Personnel leave"),
            ("foodstuffs", "Supply of foodstuffs"),
            ("arms-ammunition", "Arms and ammunition"),
            ("alcohol-drugs", "Alcoholic liquor or drugs"),
            ("funeral-arrangements", "Funeral arrangements"),
            ("workers-organizations", "Workers' organizations"),
            ("non-discrimination", "Non-discrimination"),
            ("work-permits", "Work permits"),
            ("accommodation-inspection", "Accommodation inspection"),
            ("worker-accommodations", "Worker accommodations"),
            ("gender-metric", "Gender metric"),
            ("induction-training", "Induction training"),
            ("sea-sh-prevention-training", "SEA/SH prevention training"),
            ("grievances-metric", "Grievances list"),
            ("seash-compliance", "SEA/SH action plan compliance"),
            ("seash-declarations", "SEA/SH declaration"),
            ("local-labor", "Local labor allocation"),
            ("grievances", "Personnel grievances"),
            ("personnel-training", "Personnel training"),
            ("labor-conditions", "Conditions of labor"),
            ("disorderly-conduct", "Disorderly conduct prevention"),
            ("repatriation", "Repatriation"),
            ("staff-facilities", "Staff facilities"),
            ("water-supply", "Supply of water"),
            ("pest-nuisance", "Insect and pest nuisance"),
            ("forced-labor", "Forced labor"),
            ("child-labor", "Child labor checks"),
        ),
    ),
    (
        "Insurance, contract & administration",
        (
            ("insurance", "Insurance"),
            ("terminations", "Termination"),
            ("contract-documents", "Contract documents"),
            ("language-law", "Language, governing law &amp; import prohibitions"),
            ("site-property", "Site property"),
            ("employer-insurance", "Employer-effected insurance"),
            ("insurance-conditions", "Insurance conditions compliance"),
            ("insurance-alterations", "Insurance alterations"),
            ("settings", "Correct contract settings"),
            ("pm-communications", "PM decisions &amp; delegation"),
            ("stakeholders", "Stakeholder engagement"),
            ("suppliers", "Suppliers"),
            ("subcontract-approvals", "Subcontracting &amp; assignment approval"),
            ("procurement", "Long-lead procurement"),
            ("plant-hire", "Plant hire"),
            ("dayworks", "Dayworks"),
            ("cyber-security", "Cyber security measures"),
        ),
    ),
    (
        "Award, bank & compliance",
        (
            ("award-rejections", "Award rejections"),
            ("beneficial-ownership", "Beneficial ownership"),
            ("bank-sanctions", "Bank sanctions and ineligibility"),
            ("misprocurement", "Misprocurement"),
            ("sanctioned-participation", "Sanctioned-party participation"),
            ("nominated-parties", "Nominated party basis"),
            ("bank-audits", "Bank inspection/audit"),
            ("practice-classifications", "Practice classification"),
            ("ethics-requirements", "Ethics requirement"),
            ("award-notifications", "Notification of Intention to Award"),
            ("bid-validity", "Bid validity"),
        ),
    ),
)


def _href(contract_id: int, slug: str) -> str:
    return "/report" if slug == "report" else f"/contracts/{contract_id}/{slug}"


def monthly_links(contract_id: int) -> str:
    links = " | ".join(f"<a href='{_href(contract_id, slug)}'>{label}</a>" for slug, label in MONTHLY_LINKS)
    return f"<p class='noprint'><strong>Monthly work:</strong> {links}</p>"


def grouped_links(contract_id: int) -> str:
    groups = "".join(
        "<details class='noprint contract-link-group'>\n"
        f"<summary>{name}</summary><p>"
        + " | ".join(f"<a href='{_href(contract_id, slug)}'>{label}</a>" for slug, label in links)
        + "</p></details>\n"
        for name, links in LINK_GROUPS
    )
    return f"""<div class='noprint'>
<label for='contract-link-search'>Search pages</label>
<input id='contract-link-search' type='search'
 placeholder='type a page name'>
<p id='contract-link-search-none' hidden>no page matches that search.</p>
{groups}</div>
<script data-contract-link-search>
(function(){{
var box=document.getElementById('contract-link-search');
var none=document.getElementById('contract-link-search-none');
var groups=Array.prototype.slice.call(document.querySelectorAll('.contract-link-group'));
box.addEventListener('input',function(){{
var q=box.value.trim().toLowerCase();var any=false;
groups.forEach(function(group){{
var shown=false;
Array.prototype.forEach.call(group.querySelectorAll('a'),function(link){{
var hit=!q||link.textContent.toLowerCase().indexOf(q)!==-1;
link.style.display=hit?'':'none';if(hit){{shown=true;}}
}});
group.style.display=shown?'':'none';
group.open=!!q&&shown;
if(shown){{any=true;}}
}});
none.hidden=any;
}});
}})();
</script>"""

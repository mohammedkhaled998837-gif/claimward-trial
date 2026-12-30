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
    ("claims/new", "المستخلصات — Payment claims (مستخلص جديد — new claim)"),
    ("measure-book", "الحصر — Measurement (دفتر الحصر — measurement book)"),
    ("vo-aging", "أوامر التغيير — Variation orders (تقادم أوامر التغيير — variation aging)"),
    ("certificates", "الدفعات — Payments (سجل شهادات الدفع — payment certificates)"),
    ("materials", "المواد في الموقع — Materials on site"),
    ("subcontractors", "مقاولين الباطن — Subcontractors"),
    ("purchase-orders", "المشتريات — Purchases (أوامر الشراء والاستلام والفواتير — purchase orders)"),
    ("site-diary", "يومية الموقع — Site diary"),
    ("retention-forecast", "المحتجز — Retention (توقع صرف المحتجز — retention forecast)"),
    ("claim-calendar", "تقويم المستخلص — Claim calendar"),
)

# Every remaining register link, grouped by the work it
# belongs to. "report" is the one link not under the contract.
LINK_GROUPS: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
    (
        "المال والتقارير — Money, forecasts & reports",
        (
            ("report", "تقرير ربع سنوي / سنوي — Quarterly / annual report"),
            ("cash-flow-forecasts", "تكلفة الإتمام وتوقعات التدفق النقدي — Cost to complete &amp; cash flow forecasts"),
            ("final-checklist", "قائمة الحساب الختامي — Final account checklist"),
            ("wastage", "هالك المواد — Material wastage"),
            ("rate-variance", "فرق سعر المقايسة — Rate variance"),
            ("preliminaries", "البنود التمهيدية — Preliminaries"),
            ("earned-value", "القيمة المكتسبة — Earned value"),
            ("tender-bids", "مقارنة عروض الباطن — Tender comparison"),
            ("ld-forecast", "تعرّض غرامات التأخير — Delay damages forecast"),
            ("advance-forecast", "توقع استرداد الدفعة — Advance recovery forecast"),
            ("cost-codes", "أكواد التكلفة — Cost codes"),
            ("advance-instalments", "أقساط الدفعة المقدمة — Advance instalments"),
            ("aging", "تقادم المستحقات — Receivables aging"),
            ("securities", "ضمان حسن التنفيذ — Performance security"),
            ("commissions", "إفصاح العمولات — Commission disclosure"),
            ("loan-suspensions", "تعليق قرض/ائتمان البنك — Loan suspension"),
            ("tax-adjustments", "تعديل الضرائب — Tax adjustments"),
            ("bid-exchange-rates", "أسعار صرف العطاء — Bid exchange rates"),
            ("termination-payments", "الدفع عند الإنهاء — Payment upon termination"),
            ("currency-proportions", "نسب العملات — Currency proportions"),
            ("index-corrections", "تصحيح مؤشرات الأسعار — Price-index corrections"),
            ("retention-substitutions", "استبدال المحتجز بضمان — Retention guarantee substitution"),
            ("avoidable-costs", "تكاليف كان ممكن تتجنب — Avoidable costs"),
            ("bonds", "الكفالات والضمانات — Bonds and guarantees"),
            ("next-claim-forecast", "توقع المستخلص الجاي — Next-claim forecast"),
            ("unpriced-items", "بنود من غير سعر — Unpriced items"),
            ("rate-breakdowns", "تفصيل تكلفة الأسعار — Rate cost breakdowns"),
            ("final-accounts", "الحساب الختامي — Final account submissions"),
            ("rate-adjustment-cap", "سقف تعديل الفئات — Rate adjustment cap"),
            ("advance-use", "استخدام الدفعة المقدمة — Advance payment use"),
            ("ld-overpayments", "تصحيح غرامات التأخير المدفوعة زيادة — Liquidated damages overpayments"),
            ("contract-exchange-rates", "أسعار صرف العقد — Contract exchange rates"),
            ("bid-securities", "ضمان العطاء — Bid security"),
            ("value-engineering", "هندسة القيمة — Value engineering"),
        ),
    ),
    (
        "التغييرات والمطالبات والمنازعات — Variations, claims & disputes",
        (
            ("claim-events", "المطالبات والإطالة — Claims &amp; prolongation"),
            ("early-warnings", "الإنذار المبكر — Early warning"),
            ("ordered-delays", "التأخير بأمر مدير المشروع — Ordered delays"),
            ("adjudicator", "تعيين المحكّم — Adjudicator"),
            ("disputes", "إجراءات المنازعات — Disputes"),
            ("compensation-events", "أحداث التعويض — Compensation events"),
            ("interpretation-queries", "استفسارات التفسير — Interpretation queries"),
            ("acceleration-proposals", "مقترحات التعجيل — Acceleration proposals"),
            ("variation-quotations", "تسعيرات التغييرات — Variation quotations"),
            ("variation-programs", "أوامر التغيير في البرنامج المحدّث — Variations in updated Program"),
            ("variation-rates", "أساس أسعار التغييرات — Variation rate basis"),
            ("variation-decisions", "قرارات التغييرات — Variation decisions"),
            ("completion-requests", "طلبات شهادة الإتمام — Completion certificate requests"),
            ("frustration-events", "الإعفاء من التنفيذ — Release from performance"),
        ),
    ),
    (
        "البرنامج والتسليم والإتمام — Programme, handover & completion",
        (
            ("extensions", "مدّ تاريخ الإتمام — Completion extension"),
            ("handover-documents", "رسومات as-built وكتيبات التشغيل والصيانة — As-built &amp; manuals"),
            ("program-reports", "البرنامج وتقارير التقدم — Program &amp; progress"),
            ("meetings", "اجتماعات الإدارة — Management meetings"),
            ("site-possession", "تسليم الموقع — Site possession"),
            ("commencement", "بدء التنفيذ والبرنامج — Commencement &amp; Program"),
            ("sectional-completion", "الإتمام القطاعي — Sectional completion"),
            ("transmittals", "سجل الترانسميتالز — Transmittals"),
            (
                "temporary-works",
                "RFI وsubmittals ومراجعات الرسومات واعتماد الأعمال المؤقتة — RFI, submittals, drawing revisions &amp; temporary works",
            ),
            ("design-parts", "أجزاء تصميم المقاول — Contractor design parts"),
        ),
    ),
    (
        "الجودة والعيوب — Quality & defects",
        (
            ("defects", "إخطارات العيوب — Defect notices"),
            ("snagging", "قائمة الملاحظات — Snagging"),
            ("qc-tests", "اختبارات الجودة — QC tests"),
            ("defect-checks", "فحص العيوب والبحث عنها — Defect checks"),
            ("repairs", "تكلفة الإصلاح — Cost of repairs"),
            ("defect-tests", "اختبارات كشف العيوب — Defect tests"),
        ),
    ),
    (
        "الموقع والسلامة والبيئة — Site, safety & environment",
        (
            ("site-findings", "الاكتشافات الأثرية والجيولوجية — Site findings"),
            ("site-access", "دخول الموقع والتعليمات والتدقيق — Site access &amp; audit"),
            ("mobilization", "اعتماد التعبئة ومراجعة C-ESMP — Mobilization &amp; C-ESMP"),
            ("other-contractors", "المقاولون الآخرون ومشاركة الموقع — Other contractors"),
            ("site-security", "أمن الموقع — Site security"),
            ("site-data", "بيانات الموقع — Site data"),
            ("environment", "حماية البيئة — Environment protection"),
            ("health-safety", "الصحة والسلامة — Health and safety"),
            ("risk-events", "أحداث المخاطر — Risk events"),
            ("incident-notifications", "إخطارات الحوادث والادعاءات — Incident notifications"),
            ("worker-ppe", "العمال وPPE والمخالفات — Workers, PPE and violations"),
            ("blasting", "التفجير — Blasting"),
            ("extraction-areas", "المحاجر والمناطق والمصانع — Extraction areas"),
            ("erosion-control", "التحكم في التعرية — Erosion control"),
            ("dust-control", "ضبط الغبار — Dust control"),
            ("water-swamp-protection", "حماية المية والمستنقعات — Water/swamp protection"),
            ("hsmp-compliance", "التزام خطة الصحة والسلامة — HSMP compliance"),
            ("spill-cleanups", "تنظيف الانسكابات — Spill clean-ups"),
            ("waste-management", "إدارة المخلفات — Waste management"),
            ("tree-plantings", "زراعة الأشجار — Tree plantings"),
            ("cesmp-compliance", "التزام C-ESMP/ESIP — C-ESMP/ESIP compliance"),
            ("unresolved-es-issues", "قضايا غير محلولة — Unresolved ES issues"),
            ("progress-es-metrics", "مقاييس ES في تقرير التقدم — Progress report ES metrics"),
            ("environmentalist", "إشراف البيئي — Environmentalist supervision"),
            ("vehicle-condition", "حالة المركبات والمعدات — Vehicle/equipment condition"),
            ("project-vehicle-incidents", "حوادث عربيات المشروع — Project vehicle incidents"),
            ("non-project-incidents", "حوادث مركبات غير المشروع — Non-project vehicle incidents"),
            ("quarry-relocation", "نقل وتعويض المحاجر — Quarry relocation and compensation"),
            ("road-safety", "سلامة الطرق — Road safety"),
            ("area-activities", "أنشطة المناطق — Area activities"),
            ("area-permits", "تصاريح وموافقات المناطق — Area permits and consents"),
            ("landowner-agreements", "اتفاقيات ملاك الأرض — Landowner agreements"),
            ("safety-officer", "إشراف مسؤول السلامة — Safety officer supervision"),
            ("health-services", "خدمات الصحة — Health services"),
            ("toolbox-talks", "اجتماعات التول بوكس والتدريب — Toolbox talks and training"),
            ("sensitization-training", "تدريب التوعية — Sensitization training"),
            ("sociologist", "إشراف الأخصائي الاجتماعي — Sociologist supervision"),
            ("community-liaison", "التواصل المجتمعي — Community liaison supervision"),
            ("signage", "اللافتات — Signage"),
            ("consent-permit-compliance", "التزام الموافقات والتصاريح — Consent/permit compliance"),
            ("regulator-interactions", "التفاعلات مع الجهات الرقابية — Regulator interactions"),
        ),
    ),
    (
        "العمالة والأفراد — Labour & personnel",
        (
            ("code-of-conduct", "كود سلوك العاملين — Code of conduct"),
            ("key-personnel", "الأفراد الرئيسيون والمعدات — Key personnel &amp; equipment"),
            ("employment-records", "سجلات تشغيل العمال — Employment records"),
            ("foreign-personnel", "العمالة الأجنبية — Foreign personnel"),
            ("personnel-leave", "إجازات الأفراد — Personnel leave"),
            ("foodstuffs", "توريد الأغذية — Supply of foodstuffs"),
            ("arms-ammunition", "الأسلحة والذخيرة — Arms and ammunition"),
            ("alcohol-drugs", "المشروبات الكحولية والمخدرات — Alcoholic liquor or drugs"),
            ("funeral-arrangements", "ترتيبات الجنازة — Funeral arrangements"),
            ("workers-organizations", "منظمات العمال — Workers' organizations"),
            ("non-discrimination", "عدم التمييز وتكافؤ الفرص — Non-discrimination"),
            ("work-permits", "تصاريح العمل — Work permits"),
            ("accommodation-inspection", "فحص سكن العمال — Accommodation inspection"),
            ("worker-accommodations", "سكن العمال — Worker accommodations"),
            ("gender-metric", "النوع — Gender metric"),
            ("induction-training", "التدريب التعريفي — Induction training"),
            ("sea-sh-prevention-training", "تدريب الوقاية SEA/SH — SEA/SH prevention training"),
            ("grievances-metric", "قائمة الشكاوى — Grievances list"),
            ("seash-compliance", "التزام خطة منع واستجابة SEA/SH — SEA/SH action plan compliance"),
            ("seash-declarations", "إقرار أداء SEA/SH — SEA/SH declaration"),
            ("local-labor", "العمالة المحلية — Local labor allocation"),
            ("grievances", "شكاوى العمال — Personnel grievances"),
            ("personnel-training", "تدريب أفراد المقاول — Personnel training"),
            ("labor-conditions", "شروط العمالة — Conditions of labor"),
            ("disorderly-conduct", "منع السلوك غير المنضبط — Disorderly conduct prevention"),
            ("repatriation", "إعادة العمالة لبلادها — Repatriation"),
            ("staff-facilities", "مرافق العمال — Staff facilities"),
            ("water-supply", "إمداد المياه — Supply of water"),
            ("pest-nuisance", "إجراءات الحشرات والآفات — Insect and pest nuisance"),
            ("forced-labor", "العمالة القسرية — Forced labor"),
            ("child-labor", "فحص تشغيل الأطفال — Child labor checks"),
        ),
    ),
    (
        "التأمين والعقد والإدارة — Insurance, contract & administration",
        (
            ("insurance", "التأمين — Insurance"),
            ("terminations", "إنهاء العقد — Termination"),
            ("contract-documents", "مستندات العقد — Contract documents"),
            ("language-law", "لغة العقد والقانون وحظر الاستيراد — Language, governing law &amp; import prohibitions"),
            ("site-property", "ملكية الموقع عند الإنهاء — Site property"),
            ("employer-insurance", "تأمين صاحب العمل واسترداد القسط — Employer-effected insurance"),
            ("insurance-conditions", "الالتزام بشروط التأمين — Insurance conditions compliance"),
            ("insurance-alterations", "تعديلات شروط التأمين — Insurance alterations"),
            ("settings", "تصحيح إعدادات العقد — Correct contract settings"),
            ("pm-communications", "قرارات وتفويض ومراسلات مدير المشروع — PM decisions &amp; delegation"),
            ("stakeholders", "مشاركة أصحاب المصلحة — Stakeholder engagement"),
            ("suppliers", "الموردون — Suppliers"),
            ("subcontract-approvals", "اعتماد مقاولي الباطن والتنازل — Subcontracting &amp; assignment approval"),
            ("procurement", "المشتريات طويلة الأجل — Long-lead procurement"),
            ("plant-hire", "تأجير المعدات — Plant hire"),
            ("dayworks", "اليوميات — Dayworks"),
            ("cyber-security", "تدابير الأمن السيبراني — Cyber security measures"),
        ),
    ),
    (
        "الترسية والبنك والامتثال — Award, bank & compliance",
        (
            ("award-rejections", "رفض الترسية — Award rejections"),
            ("beneficial-ownership", "إفصاح الملكية المستفيدة — Beneficial ownership"),
            ("bank-sanctions", "عقوبات البنك وعدم الأهلية — Bank sanctions and ineligibility"),
            ("misprocurement", "إعلان سوء الشراء — Misprocurement"),
            ("sanctioned-participation", "مشاركة الطرف المعاقَب — Sanctioned-party participation"),
            ("nominated-parties", "أساس الطرف المرشّح — Nominated party basis"),
            ("bank-audits", "فحص وتدقيق البنك — Bank inspection/audit"),
            ("practice-classifications", "تصنيف الممارسات — Practice classification"),
            ("ethics-requirements", "متطلب الأخلاقيات — Ethics requirement"),
            ("award-notifications", "إخطار نية الترسية — Notification of Intention to Award"),
            ("bid-validity", "صلاحية العطاء — Bid validity"),
        ),
    ),
)


def _href(contract_id: int, slug: str) -> str:
    return "/report" if slug == "report" else f"/contracts/{contract_id}/{slug}"


def monthly_links(contract_id: int) -> str:
    links = " | ".join(f"<a href='{_href(contract_id, slug)}'>{label}</a>" for slug, label in MONTHLY_LINKS)
    return f"<p class='noprint'><strong>شغل الشهر — Monthly work:</strong> {links}</p>"


def grouped_links(contract_id: int) -> str:
    groups = "".join(
        "<details class='noprint contract-link-group'>\n"
        f"<summary>{name}</summary><p>"
        + " | ".join(f"<a href='{_href(contract_id, slug)}'>{label}</a>" for slug, label in links)
        + "</p></details>\n"
        for name, links in LINK_GROUPS
    )
    return f"""<div class='noprint'>
<label for='contract-link-search'>دور على صفحة — Search pages</label>
<input id='contract-link-search' type='search'
 placeholder='اكتب اسم الصفحة — type a page name'>
<p id='contract-link-search-none' hidden>مفيش صفحة بالاسم ده — no page matches that search.</p>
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

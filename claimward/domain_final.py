"""Final account checklist items, in closing order."""

from __future__ import annotations

import calendar
from collections.abc import Mapping
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

# Final account checklist (design docs/price-claims-payment.md section 4).
# Sources: SPD GCC 59/58/50/51/53; FAR 52.232-5 final payment/release.
FINAL_CHECKLIST_ITEMS = (
    (
        "quantities",
        "الكميات النهائية لكل البنود وتجاوزات المقايسة وأعلام GCC 41 محسومة",
        "Final measured quantities; BOQ overruns and GCC 41 flags resolved",
    ),
    (
        "variations",
        "أوامر التغيير: المعتمد بفلوسه وغير المعتمد بصفر وحالته",
        "Variations: approved in money, unapproved listed at zero with status",
    ),
    (
        "price_adjustment",
        "المؤشرات النهائية وتصحيحات المؤشر مسوّاة أو لا فروق أسعار في العقد",
        "Final price indices and index corrections settled, or no price adjustment",
    ),
    (
        "claim_events",
        "المطالبات كلها مقررة والإطالة المعتمدة مرة واحدة والمرفوض ظاهر",
        "Claim events decided; certified prolongation once; rejected listed",
    ),
    (
        "delay",
        "شهادة الإتمام والمدد الإضافية وغرامة التأخير التراكمية بالحد والتصحيحات",
        "Completion certificate, EOTs, cumulative capped delay damages, corrections",
    ),
    (
        "taking_over",
        "استلام المالك للموقع والأعمال بدليل وتاريخه (GCC 58.1: خلال 7 أيام من شهادة الإتمام)",
        "Employer taking over Site and Works, evidence and date (GCC 58.1: within seven days of the completion certificate)",
    ),
    (
        "advance",
        "الدفعة المقدمة مستردة بالكامل (رصيد 0.00) أو الرد مسجل",
        "Advance fully recovered (balance 0.00 shown) or repayment recorded",
    ),
    (
        "retention",
        "المحتجز: النصف عند الإتمام وشرط وتاريخ النصف الثاني وأي ضمان بديل",
        "Retention halves, second-half condition/date, guarantee substitution",
    ),
    ("deductions", "الخصومات كلها بسببها وتسويتها", "Deductions each with reason and resolution"),
    (
        "payments",
        "دفتر الدفعات: المعتمد = المدفوع + الباقي وفائدة التأخير مسوّاة أو متنازل عنها بسجل",
        "Payments ledger identity; overdue interest settled or waived with record",
    ),
    (
        "final_account",
        "تاريخ تقديم الحساب الختامي ورد مدير المشروع (شهادة أو جدول تصحيحات)",
        "Final account submitted date; PM certificate or schedule of corrections",
    ),
    ("release", "مستندات الإبراء/التنازل مسجلة", "Release/waiver documents recorded"),
    (
        "closing_numbers",
        "أرقام الإغلاق مطبوعة: قيمة العقد النهائية والمعتمد والمدفوع والباقي والمحتجز وشرط صرفه",
        "Closing numbers printed with retention still held and release condition",
    ),
)
FINAL_CHECKLIST_KEYS = tuple(k for k, _, _ in FINAL_CHECKLIST_ITEMS)


def taking_over_deadline(certificate_date: str) -> date | None:
    """SPD GCC 58.1: employer takes over within seven days.

    Counted from the recorded completion certificate date; without
    that recorded date no deadline is invented and ``None`` returns.
    """
    if not certificate_date:
        return None
    return date.fromisoformat(certificate_date) + timedelta(days=7)


def defects_period_end(contract: Mapping[str, Any], certificate_date: str) -> date | None:
    """End of the defects liability period from the completion certificate.

    The PCC for SPD GCC 38.1 states the period as an exact number of
    days, so a recorded ``defects_liability_days`` is added day for day.
    Contracts recorded before exact days existed carry whole months;
    that recorded value is used as calendar months and is never
    converted to days by the program.  Neither recorded: no date is
    invented and ``None`` is returned.
    """
    if not certificate_date:
        return None
    start = date.fromisoformat(certificate_date)
    days = contract.get("defects_liability_days")
    if days not in (None, ""):
        return start + timedelta(days=int(Decimal(str(days))))
    months = contract.get("defects_liability_months")
    if months in (None, ""):
        return None
    month = start.month + int(Decimal(str(months)))
    year = start.year + (month - 1) // 12
    month = (month - 1) % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def defects_period_label(contract: Mapping[str, Any]) -> str:
    """The recorded period exactly as entered: PCC days, else months."""
    days = contract.get("defects_liability_days")
    if days not in (None, ""):
        return f"{int(Decimal(str(days)))} days"
    months = contract.get("defects_liability_months")
    if months not in (None, ""):
        return f"{int(Decimal(str(months)))} months"
    return ""

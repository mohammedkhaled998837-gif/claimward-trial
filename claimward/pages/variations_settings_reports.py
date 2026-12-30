"""Variation, settings, claim rework, and report handlers composed from job modules."""

from __future__ import annotations

from .claim_rework import ClaimReworkMixin
from .contract_settings import ContractSettingsMixin
from .reports import ReportsMixin
from .variation_actions import VariationActionsMixin

__all__ = [
    "VariationsSettingsReportsMixin",
    "VariationActionsMixin",
    "ContractSettingsMixin",
    "ClaimReworkMixin",
    "ReportsMixin",
]


class VariationsSettingsReportsMixin(VariationActionsMixin, ContractSettingsMixin, ClaimReworkMixin, ReportsMixin):
    pass

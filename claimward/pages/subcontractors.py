"""Subcontractor handlers composed from job modules."""

from __future__ import annotations

from .sub_claim_actions import SubClaimActionsMixin
from .sub_claim_page import SubClaimPageMixin
from .sub_settlement import SubSettlementMixin
from .sub_statement import SubStatementMixin
from .subcontractor_records import SubcontractorRecordsMixin

__all__ = [
    "SubcontractorsMixin",
    "SubcontractorRecordsMixin",
    "SubClaimPageMixin",
    "SubClaimActionsMixin",
    "SubSettlementMixin",
    "SubStatementMixin",
]


class SubcontractorsMixin(
    SubcontractorRecordsMixin, SubClaimPageMixin, SubClaimActionsMixin, SubSettlementMixin, SubStatementMixin
):
    pass

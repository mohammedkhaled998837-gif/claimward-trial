"""Claim events and final-account checklist pages."""

from .claim_events import ClaimEventsMixin
from .final_checklist import FinalChecklistMixin


class EventsFinalMixin(ClaimEventsMixin, FinalChecklistMixin):
    """Both page groups, as the web layer has always imported them."""

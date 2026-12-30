"""Store method bindings: store_acceleration_proposals to store_completion_requests domains."""

from .store_acceleration_proposals import (
    _acceleration_proposals_totals,
    _correct_acceleration_proposals,
    _create_acceleration_proposals,
    _get_acceleration_proposals,
    _list_acceleration_proposals,
    _set_acceleration_proposals_status,
)
from .store_accommodation_inspection import (
    _accommodation_inspection_totals,
    _correct_accommodation_inspection,
    _create_accommodation_inspection,
    _get_accommodation_inspection,
    _list_accommodation_inspection,
    _set_accommodation_inspection_status,
)
from .store_adjudicator import (
    _adjudicator_counts,
    _correct_adjudicator_appointment,
    _create_adjudicator_appointment,
    _get_adjudicator_appointment,
    _list_adjudicator_appointments,
    _record_adjudicator_appointment,
    _record_adjudicator_request,
    _set_adjudicator_appointment_status,
    _withdraw_adjudicator_appointment,
    _withdraw_adjudicator_request,
)
from .store_advance import (
    _correct_advance_guarantee,
    _correct_advance_instalment,
    _create_advance_guarantee,
    _create_advance_instalment,
    _get_advance_guarantee,
    _get_advance_instalment,
    _list_advance_guarantees,
    _list_advance_instalments,
    _set_advance_guarantee_status,
    _set_advance_instalment_status,
)
from .store_advance_forecast import (
    _advance_forecast_totals,
    _correct_advance_forecast,
    _create_advance_forecast,
    _get_advance_forecast,
    _list_advance_forecast,
    _set_advance_forecast_status,
)
from .store_advance_use import (
    _advance_use_totals,
    _correct_advance_use,
    _create_advance_use,
    _get_advance_use,
    _list_advance_use,
    _set_advance_use_status,
)
from .store_alcohol_drugs import (
    _alcohol_drugs_totals,
    _correct_alcohol_drugs,
    _create_alcohol_drugs,
    _get_alcohol_drugs,
    _list_alcohol_drugs,
    _set_alcohol_drugs_status,
)
from .store_area_activities import (
    _area_activity_totals,
    _correct_area_activity,
    _create_area_activity,
    _get_area_activity,
    _list_area_activities,
    _set_area_activity_status,
)
from .store_area_permits import (
    _area_permit_totals,
    _correct_area_permit,
    _create_area_permit,
    _get_area_permit,
    _list_area_permits,
    _set_area_permit_status,
)
from .store_arms_ammunition import (
    _arms_ammunition_totals,
    _correct_arms_ammunition,
    _create_arms_ammunition,
    _get_arms_ammunition,
    _list_arms_ammunition,
    _set_arms_ammunition_status,
)
from .store_avoidable_costs import (
    _avoidable_costs_totals,
    _correct_avoidable_costs,
    _create_avoidable_costs,
    _get_avoidable_costs,
    _list_avoidable_costs,
    _set_avoidable_costs_status,
)
from .store_award_notifications import (
    _award_notifications_totals,
    _correct_award_notifications,
    _create_award_notifications,
    _get_award_notifications,
    _list_award_notifications,
    _set_award_notifications_status,
)
from .store_award_rejections import (
    _award_rejections_totals,
    _correct_award_rejections,
    _create_award_rejections,
    _get_award_rejections,
    _list_award_rejections,
    _set_award_rejections_status,
)
from .store_bank_audit import (
    _bank_audit_totals,
    _correct_bank_audit,
    _create_bank_audit,
    _get_bank_audit,
    _list_bank_audits,
    _set_bank_audit_status,
)
from .store_bank_sanctions import (
    _bank_sanctions_totals,
    _correct_bank_sanction,
    _create_bank_sanction,
    _get_bank_sanction,
    _list_bank_sanctions,
    _set_bank_sanction_status,
)
from .store_beneficial_ownership import (
    _beneficial_ownership_totals,
    _correct_beneficial_ownership,
    _create_beneficial_ownership,
    _get_beneficial_ownership,
    _list_beneficial_ownership,
    _set_beneficial_ownership_status,
)
from .store_bid_exchange_rates import (
    _bid_exchange_rate_totals,
    _convert_bid_exchange,
    _correct_bid_exchange_rate,
    _create_bid_exchange_rate,
    _get_bid_exchange_rate,
    _list_bid_exchange_rates,
    _set_bid_exchange_rate_status,
)
from .store_bid_securities import (
    _bid_securities_totals,
    _correct_bid_securities,
    _create_bid_securities,
    _get_bid_securities,
    _list_bid_securities,
    _set_bid_securities_status,
)
from .store_bid_validity import (
    _bid_validity_totals,
    _correct_bid_validity,
    _create_bid_validity,
    _get_bid_validity,
    _list_bid_validity,
    _set_bid_validity_status,
)
from .store_blasting import (
    _blasting_totals,
    _correct_blasting,
    _create_blasting,
    _get_blasting,
    _list_blasting,
    _set_blasting_status,
)
from .store_bonds import _list_bonds, _set_bond_deadline
from .store_certificates import _certificate_register
from .store_cesmp_compliance import (
    _cesmp_compliance_totals,
    _correct_cesmp_compliance,
    _create_cesmp_compliance,
    _get_cesmp_compliance,
    _list_cesmp_compliance,
    _set_cesmp_compliance_status,
)
from .store_child_labor import (
    _child_labor_totals,
    _correct_child_labor,
    _create_child_labor,
    _get_child_labor,
    _list_child_labor,
    _set_child_labor_status,
)
from .store_claim_calendar import (
    _claim_calendar_totals,
    _correct_claim_calendar,
    _create_claim_calendar,
    _get_claim_calendar,
    _list_claim_calendar,
    _set_claim_calendar_status,
)
from .store_code_of_conduct import (
    _code_of_conduct_totals,
    _correct_code_of_conduct_record,
    _create_code_of_conduct_record,
    _get_code_of_conduct_record,
    _list_code_of_conduct_records,
    _record_code_of_conduct_signature,
    _set_code_of_conduct_status,
    _withdraw_code_of_conduct_signature,
)
from .store_commencement import (
    _commencement_totals,
    _correct_commencement,
    _create_commencement,
    _get_commencement,
    _list_commencement,
    _set_commencement_status,
)
from .store_commissions import (
    _commission_totals,
    _correct_commission,
    _create_commission,
    _get_commission,
    _list_commissions,
    _record_commission_paid,
    _set_commission_status,
    _withdraw_commission_paid,
)
from .store_community_liaison import (
    _community_liaison_totals,
    _correct_community_liaison,
    _create_community_liaison,
    _get_community_liaison,
    _list_community_liaison,
    _set_community_liaison_status,
)
from .store_compensation_events import (
    _compensation_event_totals,
    _correct_compensation_event,
    _create_compensation_event,
    _get_compensation_event,
    _list_compensation_events,
    _set_compensation_event_status,
)
from .store_completion_requests import (
    _completion_requests_totals,
    _correct_completion_requests,
    _create_completion_requests,
    _get_completion_requests,
    _list_completion_requests,
    _set_completion_requests_status,
)


class BindingsAMixin:
    create_acceleration_proposals = _create_acceleration_proposals
    list_acceleration_proposals = _list_acceleration_proposals
    get_acceleration_proposals = _get_acceleration_proposals
    correct_acceleration_proposals = _correct_acceleration_proposals
    set_acceleration_proposals_status = _set_acceleration_proposals_status
    acceleration_proposals_totals = _acceleration_proposals_totals
    create_accommodation_inspection = _create_accommodation_inspection
    list_accommodation_inspection = _list_accommodation_inspection
    get_accommodation_inspection = _get_accommodation_inspection
    correct_accommodation_inspection = _correct_accommodation_inspection
    set_accommodation_inspection_status = _set_accommodation_inspection_status
    accommodation_inspection_totals = _accommodation_inspection_totals
    create_adjudicator_appointment = _create_adjudicator_appointment
    list_adjudicator_appointments = _list_adjudicator_appointments
    get_adjudicator_appointment = _get_adjudicator_appointment
    record_adjudicator_request = _record_adjudicator_request
    withdraw_adjudicator_request = _withdraw_adjudicator_request
    record_adjudicator_appointment = _record_adjudicator_appointment
    withdraw_adjudicator_appointment = _withdraw_adjudicator_appointment
    correct_adjudicator_appointment = _correct_adjudicator_appointment
    set_adjudicator_appointment_status = _set_adjudicator_appointment_status
    adjudicator_counts = _adjudicator_counts
    create_advance_instalment = _create_advance_instalment
    list_advance_instalments = _list_advance_instalments
    get_advance_instalment = _get_advance_instalment
    correct_advance_instalment = _correct_advance_instalment
    set_advance_instalment_status = _set_advance_instalment_status
    create_advance_guarantee = _create_advance_guarantee
    list_advance_guarantees = _list_advance_guarantees
    get_advance_guarantee = _get_advance_guarantee
    correct_advance_guarantee = _correct_advance_guarantee
    set_advance_guarantee_status = _set_advance_guarantee_status
    create_advance_forecast = _create_advance_forecast
    list_advance_forecast = _list_advance_forecast
    get_advance_forecast = _get_advance_forecast
    correct_advance_forecast = _correct_advance_forecast
    set_advance_forecast_status = _set_advance_forecast_status
    advance_forecast_totals = _advance_forecast_totals
    create_advance_use = _create_advance_use
    list_advance_use = _list_advance_use
    get_advance_use = _get_advance_use
    correct_advance_use = _correct_advance_use
    set_advance_use_status = _set_advance_use_status
    advance_use_totals = _advance_use_totals
    create_alcohol_drugs = _create_alcohol_drugs
    list_alcohol_drugs = _list_alcohol_drugs
    get_alcohol_drugs = _get_alcohol_drugs
    correct_alcohol_drugs = _correct_alcohol_drugs
    set_alcohol_drugs_status = _set_alcohol_drugs_status
    alcohol_drugs_totals = _alcohol_drugs_totals
    create_area_activity = _create_area_activity
    list_area_activities = _list_area_activities
    get_area_activity = _get_area_activity
    correct_area_activity = _correct_area_activity
    set_area_activity_status = _set_area_activity_status
    area_activity_totals = _area_activity_totals
    create_area_permit = _create_area_permit
    list_area_permits = _list_area_permits
    get_area_permit = _get_area_permit
    correct_area_permit = _correct_area_permit
    set_area_permit_status = _set_area_permit_status
    area_permit_totals = _area_permit_totals
    create_arms_ammunition = _create_arms_ammunition
    list_arms_ammunition = _list_arms_ammunition
    get_arms_ammunition = _get_arms_ammunition
    correct_arms_ammunition = _correct_arms_ammunition
    set_arms_ammunition_status = _set_arms_ammunition_status
    arms_ammunition_totals = _arms_ammunition_totals
    create_avoidable_costs = _create_avoidable_costs
    list_avoidable_costs = _list_avoidable_costs
    get_avoidable_costs = _get_avoidable_costs
    correct_avoidable_costs = _correct_avoidable_costs
    set_avoidable_costs_status = _set_avoidable_costs_status
    avoidable_costs_totals = _avoidable_costs_totals
    create_award_notifications = _create_award_notifications
    list_award_notifications = _list_award_notifications
    get_award_notifications = _get_award_notifications
    correct_award_notifications = _correct_award_notifications
    set_award_notifications_status = _set_award_notifications_status
    award_notifications_totals = _award_notifications_totals
    create_award_rejections = _create_award_rejections
    list_award_rejections = _list_award_rejections
    get_award_rejections = _get_award_rejections
    correct_award_rejections = _correct_award_rejections
    set_award_rejections_status = _set_award_rejections_status
    award_rejections_totals = _award_rejections_totals
    create_bank_audit = _create_bank_audit
    list_bank_audits = _list_bank_audits
    get_bank_audit = _get_bank_audit
    correct_bank_audit = _correct_bank_audit
    set_bank_audit_status = _set_bank_audit_status
    bank_audit_totals = _bank_audit_totals
    create_bank_sanction = _create_bank_sanction
    list_bank_sanctions = _list_bank_sanctions
    get_bank_sanction = _get_bank_sanction
    correct_bank_sanction = _correct_bank_sanction
    set_bank_sanction_status = _set_bank_sanction_status
    bank_sanctions_totals = _bank_sanctions_totals
    create_beneficial_ownership = _create_beneficial_ownership
    list_beneficial_ownership = _list_beneficial_ownership
    get_beneficial_ownership = _get_beneficial_ownership
    correct_beneficial_ownership = _correct_beneficial_ownership
    set_beneficial_ownership_status = _set_beneficial_ownership_status
    beneficial_ownership_totals = _beneficial_ownership_totals
    create_bid_exchange_rate = _create_bid_exchange_rate
    list_bid_exchange_rates = _list_bid_exchange_rates
    get_bid_exchange_rate = _get_bid_exchange_rate
    correct_bid_exchange_rate = _correct_bid_exchange_rate
    set_bid_exchange_rate_status = _set_bid_exchange_rate_status
    convert_bid_exchange = _convert_bid_exchange
    bid_exchange_rate_totals = _bid_exchange_rate_totals
    create_bid_securities = _create_bid_securities
    list_bid_securities = _list_bid_securities
    get_bid_securities = _get_bid_securities
    correct_bid_securities = _correct_bid_securities
    set_bid_securities_status = _set_bid_securities_status
    bid_securities_totals = _bid_securities_totals
    create_bid_validity = _create_bid_validity
    list_bid_validity = _list_bid_validity
    get_bid_validity = _get_bid_validity
    correct_bid_validity = _correct_bid_validity
    set_bid_validity_status = _set_bid_validity_status
    bid_validity_totals = _bid_validity_totals
    create_blasting = _create_blasting
    list_blasting = _list_blasting
    get_blasting = _get_blasting
    correct_blasting = _correct_blasting
    set_blasting_status = _set_blasting_status
    blasting_totals = _blasting_totals
    list_bonds = _list_bonds
    set_bond_deadline = _set_bond_deadline
    certificate_register = _certificate_register
    create_cesmp_compliance = _create_cesmp_compliance
    list_cesmp_compliance = _list_cesmp_compliance
    get_cesmp_compliance = _get_cesmp_compliance
    correct_cesmp_compliance = _correct_cesmp_compliance
    set_cesmp_compliance_status = _set_cesmp_compliance_status
    cesmp_compliance_totals = _cesmp_compliance_totals
    create_child_labor = _create_child_labor
    list_child_labor = _list_child_labor
    get_child_labor = _get_child_labor
    correct_child_labor = _correct_child_labor
    set_child_labor_status = _set_child_labor_status
    child_labor_totals = _child_labor_totals
    create_claim_calendar = _create_claim_calendar
    list_claim_calendar = _list_claim_calendar
    get_claim_calendar = _get_claim_calendar
    correct_claim_calendar = _correct_claim_calendar
    set_claim_calendar_status = _set_claim_calendar_status
    claim_calendar_totals = _claim_calendar_totals
    create_code_of_conduct_record = _create_code_of_conduct_record
    list_code_of_conduct_records = _list_code_of_conduct_records
    get_code_of_conduct_record = _get_code_of_conduct_record
    record_code_of_conduct_signature = _record_code_of_conduct_signature
    withdraw_code_of_conduct_signature = _withdraw_code_of_conduct_signature
    correct_code_of_conduct_record = _correct_code_of_conduct_record
    set_code_of_conduct_status = _set_code_of_conduct_status
    code_of_conduct_totals = _code_of_conduct_totals
    create_commencement = _create_commencement
    list_commencement = _list_commencement
    get_commencement = _get_commencement
    correct_commencement = _correct_commencement
    set_commencement_status = _set_commencement_status
    commencement_totals = _commencement_totals
    create_commission = _create_commission
    list_commissions = _list_commissions
    get_commission = _get_commission
    record_commission_paid = _record_commission_paid
    withdraw_commission_paid = _withdraw_commission_paid
    correct_commission = _correct_commission
    set_commission_status = _set_commission_status
    commission_totals = _commission_totals
    create_community_liaison = _create_community_liaison
    list_community_liaison = _list_community_liaison
    get_community_liaison = _get_community_liaison
    correct_community_liaison = _correct_community_liaison
    set_community_liaison_status = _set_community_liaison_status
    community_liaison_totals = _community_liaison_totals
    create_compensation_event = _create_compensation_event
    list_compensation_events = _list_compensation_events
    get_compensation_event = _get_compensation_event
    correct_compensation_event = _correct_compensation_event
    set_compensation_event_status = _set_compensation_event_status
    compensation_event_totals = _compensation_event_totals
    create_completion_requests = _create_completion_requests
    list_completion_requests = _list_completion_requests
    get_completion_requests = _get_completion_requests
    correct_completion_requests = _correct_completion_requests
    set_completion_requests_status = _set_completion_requests_status
    completion_requests_totals = _completion_requests_totals

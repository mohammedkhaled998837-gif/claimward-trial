"""Store method bindings: store_final_accounts to store_ld_overpayments domains."""

from .store_final_accounts import (
    _correct_final_account,
    _create_final_account,
    _final_account_totals,
    _get_final_account,
    _list_final_accounts,
    _set_final_account_status,
)
from .store_foodstuffs import (
    _correct_foodstuffs,
    _create_foodstuffs,
    _foodstuffs_totals,
    _get_foodstuffs,
    _list_foodstuffs,
    _set_foodstuffs_status,
)
from .store_forced_labor import (
    _correct_forced_labor,
    _create_forced_labor,
    _forced_labor_totals,
    _get_forced_labor,
    _list_forced_labor,
    _set_forced_labor_status,
)
from .store_forecasts import (
    _cash_receipts_comparison,
    _certified_contributions,
    _certified_net_by_month,
    _converted_current_forecast,
    _create_cash_flow_forecast,
    _current_cash_flow_forecast,
    _get_cash_flow_forecast,
    _list_cash_flow_forecasts,
    _receipts_by_month,
    _set_cash_flow_forecast_status,
)
from .store_foreign_personnel import (
    _correct_foreign_personnel,
    _create_foreign_personnel,
    _foreign_personnel_totals,
    _get_foreign_personnel,
    _list_foreign_personnel,
    _set_foreign_personnel_status,
)
from .store_frustration_events import (
    _correct_frustration_event,
    _create_frustration_event,
    _frustration_event_totals,
    _get_frustration_event,
    _list_frustration_events,
    _set_frustration_event_status,
)
from .store_funeral_arrangements import (
    _correct_funeral_arrangements,
    _create_funeral_arrangements,
    _funeral_arrangements_totals,
    _get_funeral_arrangements,
    _list_funeral_arrangements,
    _set_funeral_arrangements_status,
)
from .store_gender_metric import (
    _correct_gender_metric,
    _create_gender_metric,
    _gender_metric_totals,
    _get_gender_metric,
    _list_gender_metric,
    _set_gender_metric_status,
)
from .store_grievances import (
    _correct_grievance,
    _create_grievance,
    _get_grievance,
    _grievance_totals,
    _list_grievances,
    _set_grievance_status,
)
from .store_grievances_metric import (
    _correct_grievances_metric,
    _create_grievances_metric,
    _get_grievances_metric,
    _grievances_metric_totals,
    _list_grievances_metric,
    _set_grievances_metric_status,
)
from .store_handover import (
    _approve_handover_document,
    _create_handover_document,
    _get_handover_document,
    _list_handover_documents,
    _set_handover_document_status,
    _supply_handover_document,
    _withdraw_handover_approval,
    _withdraw_handover_supply,
)
from .store_health_safety import (
    _approve_health_safety_manual,
    _complete_health_safety,
    _correct_health_safety,
    _create_health_safety,
    _get_health_safety,
    _health_safety_totals,
    _list_health_safety,
    _record_health_safety_return,
    _set_health_safety_status,
    _withdraw_health_safety_approval,
    _withdraw_health_safety_completion,
    _withdraw_health_safety_return,
)
from .store_health_services import (
    _correct_health_service,
    _create_health_service,
    _get_health_service,
    _health_service_totals,
    _list_health_services,
    _set_health_service_status,
)
from .store_hsmp_compliance import (
    _correct_hsmp_compliance,
    _create_hsmp_compliance,
    _get_hsmp_compliance,
    _hsmp_compliance_totals,
    _list_hsmp_compliance,
    _set_hsmp_compliance_status,
)
from .store_incident_notifications import (
    _correct_incident_notification,
    _create_incident_notification,
    _get_incident_notification,
    _incident_notification_totals,
    _list_incident_notifications,
    _set_incident_notification_status,
)
from .store_index_corrections import (
    _correct_index_correction,
    _create_index_correction,
    _get_index_correction,
    _index_correction_totals,
    _list_index_corrections,
    _set_index_correction_status,
)
from .store_induction_training import (
    _correct_induction_training,
    _create_induction_training,
    _get_induction_training,
    _induction_training_totals,
    _list_induction_training,
    _set_induction_training_status,
)
from .store_insurance import (
    _correct_insurance_claim,
    _correct_insurance_policy,
    _create_insurance_claim,
    _create_insurance_policy,
    _get_insurance_claim,
    _get_insurance_policy,
    _insurance_claim_totals,
    _insurance_defects_end,
    _list_insurance_claims,
    _list_insurance_policies,
    _record_insurance_recovery,
    _set_insurance_claim_status,
    _set_insurance_policy_status,
)
from .store_insurance_alterations import (
    _correct_insurance_alteration,
    _create_insurance_alteration,
    _get_insurance_alteration,
    _insurance_alteration_totals,
    _list_insurance_alterations,
    _set_insurance_alteration_status,
)
from .store_insurance_conditions import (
    _correct_insurance_conditions,
    _create_insurance_conditions,
    _get_insurance_conditions,
    _insurance_conditions_totals,
    _list_insurance_conditions,
    _set_insurance_conditions_status,
)
from .store_interpretation_queries import (
    _correct_interpretation_queries,
    _create_interpretation_queries,
    _get_interpretation_queries,
    _interpretation_queries_totals,
    _list_interpretation_queries,
    _set_interpretation_queries_status,
)
from .store_key_personnel import (
    _correct_key_personnel,
    _create_key_personnel,
    _get_key_personnel,
    _key_personnel_totals,
    _list_key_personnel,
    _record_key_personnel_decision,
    _record_key_personnel_removal,
    _set_key_personnel_status,
    _withdraw_key_personnel_fact,
)
from .store_labor_conditions import (
    _correct_labor_condition,
    _create_labor_condition,
    _get_labor_condition,
    _labor_conditions_totals,
    _list_labor_conditions,
    _set_labor_condition_status,
)
from .store_landowner_agreements import (
    _correct_landowner_agreement,
    _create_landowner_agreement,
    _get_landowner_agreement,
    _landowner_agreement_totals,
    _list_landowner_agreements,
    _set_landowner_agreement_status,
)
from .store_language_law import (
    _correct_language_law,
    _create_language_law,
    _get_language_law,
    _language_law_totals,
    _list_language_law,
    _set_language_law_status,
)
from .store_ld_forecast import (
    _correct_ld_forecast,
    _create_ld_forecast,
    _get_ld_forecast,
    _ld_forecast_totals,
    _list_ld_forecast,
    _set_ld_forecast_status,
)
from .store_ld_overpayments import (
    _correct_ld_overpayment,
    _create_ld_overpayment,
    _get_ld_overpayment,
    _ld_overpayment_totals,
    _list_ld_overpayments,
    _set_ld_overpayment_status,
)


class BindingsCMixin:
    create_final_account = _create_final_account
    list_final_accounts = _list_final_accounts
    get_final_account = _get_final_account
    correct_final_account = _correct_final_account
    set_final_account_status = _set_final_account_status
    final_account_totals = _final_account_totals
    create_foodstuffs = _create_foodstuffs
    list_foodstuffs = _list_foodstuffs
    get_foodstuffs = _get_foodstuffs
    correct_foodstuffs = _correct_foodstuffs
    set_foodstuffs_status = _set_foodstuffs_status
    foodstuffs_totals = _foodstuffs_totals
    create_forced_labor = _create_forced_labor
    list_forced_labor = _list_forced_labor
    get_forced_labor = _get_forced_labor
    correct_forced_labor = _correct_forced_labor
    set_forced_labor_status = _set_forced_labor_status
    forced_labor_totals = _forced_labor_totals
    create_cash_flow_forecast = _create_cash_flow_forecast
    list_cash_flow_forecasts = _list_cash_flow_forecasts
    get_cash_flow_forecast = _get_cash_flow_forecast
    current_cash_flow_forecast = _current_cash_flow_forecast
    set_cash_flow_forecast_status = _set_cash_flow_forecast_status
    certified_contributions = _certified_contributions
    certified_net_by_month = _certified_net_by_month
    receipts_by_month = _receipts_by_month
    converted_current_forecast = _converted_current_forecast
    cash_receipts_comparison = _cash_receipts_comparison
    create_foreign_personnel = _create_foreign_personnel
    list_foreign_personnel = _list_foreign_personnel
    get_foreign_personnel = _get_foreign_personnel
    correct_foreign_personnel = _correct_foreign_personnel
    set_foreign_personnel_status = _set_foreign_personnel_status
    foreign_personnel_totals = _foreign_personnel_totals
    create_frustration_event = _create_frustration_event
    list_frustration_events = _list_frustration_events
    get_frustration_event = _get_frustration_event
    correct_frustration_event = _correct_frustration_event
    set_frustration_event_status = _set_frustration_event_status
    frustration_event_totals = _frustration_event_totals
    create_funeral_arrangements = _create_funeral_arrangements
    list_funeral_arrangements = _list_funeral_arrangements
    get_funeral_arrangements = _get_funeral_arrangements
    correct_funeral_arrangements = _correct_funeral_arrangements
    set_funeral_arrangements_status = _set_funeral_arrangements_status
    funeral_arrangements_totals = _funeral_arrangements_totals
    create_gender_metric = _create_gender_metric
    list_gender_metric = _list_gender_metric
    get_gender_metric = _get_gender_metric
    correct_gender_metric = _correct_gender_metric
    set_gender_metric_status = _set_gender_metric_status
    gender_metric_totals = _gender_metric_totals
    create_grievance = _create_grievance
    list_grievances = _list_grievances
    get_grievance = _get_grievance
    correct_grievance = _correct_grievance
    set_grievance_status = _set_grievance_status
    grievance_totals = _grievance_totals
    create_grievances_metric = _create_grievances_metric
    list_grievances_metric = _list_grievances_metric
    get_grievances_metric = _get_grievances_metric
    correct_grievances_metric = _correct_grievances_metric
    set_grievances_metric_status = _set_grievances_metric_status
    grievances_metric_totals = _grievances_metric_totals
    create_handover_document = _create_handover_document
    list_handover_documents = _list_handover_documents
    get_handover_document = _get_handover_document
    supply_handover_document = _supply_handover_document
    approve_handover_document = _approve_handover_document
    withdraw_handover_approval = _withdraw_handover_approval
    withdraw_handover_supply = _withdraw_handover_supply
    set_handover_document_status = _set_handover_document_status
    create_health_safety = _create_health_safety
    list_health_safety = _list_health_safety
    get_health_safety = _get_health_safety
    approve_health_safety_manual = _approve_health_safety_manual
    withdraw_health_safety_approval = _withdraw_health_safety_approval
    complete_health_safety = _complete_health_safety
    withdraw_health_safety_completion = _withdraw_health_safety_completion
    record_health_safety_return = _record_health_safety_return
    withdraw_health_safety_return = _withdraw_health_safety_return
    correct_health_safety = _correct_health_safety
    set_health_safety_status = _set_health_safety_status
    health_safety_totals = _health_safety_totals
    create_health_service = _create_health_service
    list_health_services = _list_health_services
    get_health_service = _get_health_service
    correct_health_service = _correct_health_service
    set_health_service_status = _set_health_service_status
    health_service_totals = _health_service_totals
    create_hsmp_compliance = _create_hsmp_compliance
    list_hsmp_compliance = _list_hsmp_compliance
    get_hsmp_compliance = _get_hsmp_compliance
    correct_hsmp_compliance = _correct_hsmp_compliance
    set_hsmp_compliance_status = _set_hsmp_compliance_status
    hsmp_compliance_totals = _hsmp_compliance_totals
    create_incident_notification = _create_incident_notification
    list_incident_notifications = _list_incident_notifications
    get_incident_notification = _get_incident_notification
    correct_incident_notification = _correct_incident_notification
    set_incident_notification_status = _set_incident_notification_status
    incident_notification_totals = _incident_notification_totals
    create_index_correction = _create_index_correction
    list_index_corrections = _list_index_corrections
    get_index_correction = _get_index_correction
    correct_index_correction = _correct_index_correction
    set_index_correction_status = _set_index_correction_status
    index_correction_totals = _index_correction_totals
    create_induction_training = _create_induction_training
    list_induction_training = _list_induction_training
    get_induction_training = _get_induction_training
    correct_induction_training = _correct_induction_training
    set_induction_training_status = _set_induction_training_status
    induction_training_totals = _induction_training_totals
    create_insurance_policy = _create_insurance_policy
    list_insurance_policies = _list_insurance_policies
    get_insurance_policy = _get_insurance_policy
    correct_insurance_policy = _correct_insurance_policy
    set_insurance_policy_status = _set_insurance_policy_status
    insurance_defects_end = _insurance_defects_end
    create_insurance_claim = _create_insurance_claim
    list_insurance_claims = _list_insurance_claims
    get_insurance_claim = _get_insurance_claim
    record_insurance_recovery = _record_insurance_recovery
    correct_insurance_claim = _correct_insurance_claim
    set_insurance_claim_status = _set_insurance_claim_status
    insurance_claim_totals = _insurance_claim_totals
    create_insurance_alteration = _create_insurance_alteration
    list_insurance_alterations = _list_insurance_alterations
    get_insurance_alteration = _get_insurance_alteration
    correct_insurance_alteration = _correct_insurance_alteration
    set_insurance_alteration_status = _set_insurance_alteration_status
    insurance_alteration_totals = _insurance_alteration_totals
    create_insurance_conditions = _create_insurance_conditions
    list_insurance_conditions = _list_insurance_conditions
    get_insurance_conditions = _get_insurance_conditions
    correct_insurance_conditions = _correct_insurance_conditions
    set_insurance_conditions_status = _set_insurance_conditions_status
    insurance_conditions_totals = _insurance_conditions_totals
    create_interpretation_queries = _create_interpretation_queries
    list_interpretation_queries = _list_interpretation_queries
    get_interpretation_queries = _get_interpretation_queries
    correct_interpretation_queries = _correct_interpretation_queries
    set_interpretation_queries_status = _set_interpretation_queries_status
    interpretation_queries_totals = _interpretation_queries_totals
    create_key_personnel = _create_key_personnel
    list_key_personnel = _list_key_personnel
    get_key_personnel = _get_key_personnel
    record_key_personnel_decision = _record_key_personnel_decision
    record_key_personnel_removal = _record_key_personnel_removal
    withdraw_key_personnel_fact = _withdraw_key_personnel_fact
    correct_key_personnel = _correct_key_personnel
    set_key_personnel_status = _set_key_personnel_status
    key_personnel_totals = _key_personnel_totals
    create_labor_condition = _create_labor_condition
    list_labor_conditions = _list_labor_conditions
    get_labor_condition = _get_labor_condition
    correct_labor_condition = _correct_labor_condition
    set_labor_condition_status = _set_labor_condition_status
    labor_conditions_totals = _labor_conditions_totals
    create_landowner_agreement = _create_landowner_agreement
    list_landowner_agreements = _list_landowner_agreements
    get_landowner_agreement = _get_landowner_agreement
    correct_landowner_agreement = _correct_landowner_agreement
    set_landowner_agreement_status = _set_landowner_agreement_status
    landowner_agreement_totals = _landowner_agreement_totals
    create_language_law = _create_language_law
    list_language_law = _list_language_law
    get_language_law = _get_language_law
    correct_language_law = _correct_language_law
    set_language_law_status = _set_language_law_status
    language_law_totals = _language_law_totals
    create_ld_forecast = _create_ld_forecast
    list_ld_forecast = _list_ld_forecast
    get_ld_forecast = _get_ld_forecast
    correct_ld_forecast = _correct_ld_forecast
    set_ld_forecast_status = _set_ld_forecast_status
    ld_forecast_totals = _ld_forecast_totals
    create_ld_overpayment = _create_ld_overpayment
    list_ld_overpayments = _list_ld_overpayments
    get_ld_overpayment = _get_ld_overpayment
    correct_ld_overpayment = _correct_ld_overpayment
    set_ld_overpayment_status = _set_ld_overpayment_status
    ld_overpayment_totals = _ld_overpayment_totals

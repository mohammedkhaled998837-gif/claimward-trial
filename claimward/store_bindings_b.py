"""Store method bindings: store_consent_permit_compliance to store_extraction_areas domains."""

from .store_consent_permit_compliance import (
    _consent_permit_compliance_totals,
    _correct_consent_permit_compliance,
    _create_consent_permit_compliance,
    _get_consent_permit_compliance,
    _list_consent_permit_compliance,
    _set_consent_permit_compliance_status,
)
from .store_contract_documents import (
    _contract_document_totals,
    _correct_contract_document,
    _create_contract_document,
    _get_contract_document,
    _list_contract_documents,
    _resolve_document_conflict,
    _set_contract_document_status,
)
from .store_contract_exchange_rates import (
    _contract_exchange_rate_totals,
    _convert_contract_exchange,
    _correct_contract_exchange_rate,
    _create_contract_exchange_rate,
    _get_contract_exchange_rate,
    _list_contract_exchange_rates,
    _set_contract_exchange_rate_status,
)
from .store_cost import (
    _cost_position_summary,
    _create_cost_position,
    _current_cost_position,
    _get_cost_position,
    _list_cost_positions,
    _set_cost_position_status,
)
from .store_cost_codes import (
    _correct_cost_code,
    _cost_code_totals,
    _create_cost_code,
    _get_cost_code,
    _list_cost_codes,
    _set_cost_code_status,
)
from .store_currency_proportions import (
    _correct_currency_proportion,
    _create_currency_proportion,
    _currency_proportion_totals,
    _get_currency_proportion,
    _list_currency_proportions,
    _set_currency_proportion_status,
    _split_currency_proportions,
)
from .store_cyber_security import (
    _correct_cyber_security,
    _create_cyber_security,
    _cyber_security_totals,
    _get_cyber_security,
    _list_cyber_security,
    _set_cyber_security_status,
)
from .store_dayworks import (
    _create_daywork_form,
    _create_daywork_instruction,
    _daywork_totals,
    _get_daywork_form,
    _get_daywork_instruction,
    _list_daywork_forms,
    _list_daywork_instructions,
    _set_daywork_form_status,
    _set_daywork_instruction_status,
    _sign_daywork_form,
    _unsign_daywork_form,
)
from .store_defect_checks import (
    _create_defect_check,
    _defect_check_totals,
    _get_defect_check,
    _list_defect_checks,
    _record_defect_check_outcome,
    _set_defect_check_status,
    _withdraw_defect_check_outcome,
)
from .store_defect_tests import (
    _create_defect_test,
    _defect_test_totals,
    _get_defect_test,
    _list_defect_tests,
    _record_defect_test_result,
    _set_defect_test_status,
    _withdraw_defect_test_result,
)
from .store_defects import (
    _assess_defect_cost,
    _certify_defect_corrected,
    _clear_defect_cost,
    _correct_snag,
    _create_defect_notice,
    _create_snag,
    _get_defect_notice,
    _list_defect_notices,
    _list_snags,
    _mark_snag_ready,
    _open_defect_notices,
    _reinspect_snag,
    _set_defect_notice_status,
    _set_snag_status,
    _snag_totals,
)
from .store_design_parts import (
    _correct_design_part,
    _create_design_part,
    _design_part_totals,
    _get_design_part,
    _list_design_parts,
    _set_design_part_status,
)
from .store_disorderly_conduct import (
    _correct_disorderly_conduct,
    _create_disorderly_conduct,
    _disorderly_conduct_totals,
    _get_disorderly_conduct,
    _list_disorderly_conduct,
    _set_disorderly_conduct_status,
)
from .store_disputes import (
    _create_dispute,
    _dispute_cost_totals,
    _dispute_totals,
    _get_dispute,
    _list_disputes,
    _record_dispute_arbitration,
    _record_dispute_cost,
    _record_dispute_decision,
    _record_dispute_referral,
    _set_dispute_status,
    _withdraw_dispute_fact,
)
from .store_dust_control import (
    _correct_dust_control,
    _create_dust_control,
    _dust_control_totals,
    _get_dust_control,
    _list_dust_control,
    _set_dust_control_status,
)
from .store_early_warnings import (
    _correct_early_warning,
    _create_early_warning,
    _early_warning_exposure,
    _get_early_warning,
    _list_early_warnings,
    _record_early_warning_estimate,
    _record_early_warning_instruction,
    _set_early_warning_status,
    _withdraw_early_warning_estimate,
    _withdraw_early_warning_instruction,
)
from .store_earned_value import (
    _correct_earned_value,
    _create_earned_value,
    _earned_value_totals,
    _get_earned_value,
    _list_earned_value,
    _set_earned_value_status,
)
from .store_employer_insurance import (
    _correct_employer_insurance,
    _create_employer_insurance,
    _employer_insurance_totals,
    _get_employer_insurance,
    _list_employer_insurance,
    _set_employer_insurance_status,
)
from .store_employment_records import (
    _correct_employment_record,
    _create_employment_record,
    _employment_record_totals,
    _get_employment_record,
    _list_employment_records,
    _set_employment_record_status,
)
from .store_environment import (
    _agree_environment_remedy,
    _complete_environment_remedy,
    _correct_environment,
    _create_environment,
    _environment_totals,
    _get_environment,
    _list_environment,
    _set_environment_status,
    _withdraw_environment_agreement,
    _withdraw_environment_completion,
)
from .store_environmentalist import (
    _correct_environmentalist,
    _create_environmentalist,
    _environmentalist_totals,
    _get_environmentalist,
    _list_environmentalist,
    _set_environmentalist_status,
)
from .store_erosion_control import (
    _correct_erosion_control,
    _create_erosion_control,
    _erosion_control_totals,
    _get_erosion_control,
    _list_erosion_control,
    _set_erosion_control_status,
)
from .store_ethics_requirements import (
    _correct_ethics_requirements,
    _create_ethics_requirements,
    _ethics_requirements_totals,
    _get_ethics_requirements,
    _list_ethics_requirements,
    _set_ethics_requirements_status,
)
from .store_events_final import (
    _add_prolongation_line,
    _create_claim_event,
    _decide_claim_event,
    _final_checklist_blockers,
    _get_claim_event,
    _list_claim_events,
    _list_final_checklist,
    _set_claim_event_status,
    _set_final_checklist_item,
)
from .store_extensions import (
    _create_completion_extension,
    _eot_totals,
    _get_completion_extension,
    _list_completion_extensions,
    _revised_completion_date,
    _set_completion_extension_status,
)
from .store_extraction_areas import (
    _correct_extraction_area,
    _create_extraction_area,
    _extraction_areas_totals,
    _get_extraction_area,
    _list_extraction_areas,
    _set_extraction_area_status,
)


class BindingsBMixin:
    create_consent_permit_compliance = _create_consent_permit_compliance
    list_consent_permit_compliance = _list_consent_permit_compliance
    get_consent_permit_compliance = _get_consent_permit_compliance
    correct_consent_permit_compliance = _correct_consent_permit_compliance
    set_consent_permit_compliance_status = _set_consent_permit_compliance_status
    consent_permit_compliance_totals = _consent_permit_compliance_totals
    create_contract_document = _create_contract_document
    list_contract_documents = _list_contract_documents
    get_contract_document = _get_contract_document
    correct_contract_document = _correct_contract_document
    set_contract_document_status = _set_contract_document_status
    resolve_document_conflict = _resolve_document_conflict
    contract_document_totals = _contract_document_totals
    create_contract_exchange_rate = _create_contract_exchange_rate
    list_contract_exchange_rates = _list_contract_exchange_rates
    get_contract_exchange_rate = _get_contract_exchange_rate
    correct_contract_exchange_rate = _correct_contract_exchange_rate
    set_contract_exchange_rate_status = _set_contract_exchange_rate_status
    convert_contract_exchange = _convert_contract_exchange
    contract_exchange_rate_totals = _contract_exchange_rate_totals
    create_cost_position = _create_cost_position
    list_cost_positions = _list_cost_positions
    get_cost_position = _get_cost_position
    current_cost_position = _current_cost_position
    set_cost_position_status = _set_cost_position_status
    cost_position_summary = _cost_position_summary
    create_cost_code = _create_cost_code
    list_cost_codes = _list_cost_codes
    get_cost_code = _get_cost_code
    correct_cost_code = _correct_cost_code
    set_cost_code_status = _set_cost_code_status
    cost_code_totals = _cost_code_totals
    create_currency_proportion = _create_currency_proportion
    list_currency_proportions = _list_currency_proportions
    get_currency_proportion = _get_currency_proportion
    correct_currency_proportion = _correct_currency_proportion
    set_currency_proportion_status = _set_currency_proportion_status
    currency_proportion_totals = _currency_proportion_totals
    split_currency_proportions = _split_currency_proportions
    create_cyber_security = _create_cyber_security
    list_cyber_security = _list_cyber_security
    get_cyber_security = _get_cyber_security
    correct_cyber_security = _correct_cyber_security
    set_cyber_security_status = _set_cyber_security_status
    cyber_security_totals = _cyber_security_totals
    create_daywork_instruction = _create_daywork_instruction
    list_daywork_instructions = _list_daywork_instructions
    get_daywork_instruction = _get_daywork_instruction
    set_daywork_instruction_status = _set_daywork_instruction_status
    create_daywork_form = _create_daywork_form
    list_daywork_forms = _list_daywork_forms
    get_daywork_form = _get_daywork_form
    sign_daywork_form = _sign_daywork_form
    unsign_daywork_form = _unsign_daywork_form
    set_daywork_form_status = _set_daywork_form_status
    daywork_totals = _daywork_totals
    create_defect_check = _create_defect_check
    list_defect_checks = _list_defect_checks
    get_defect_check = _get_defect_check
    record_defect_check_outcome = _record_defect_check_outcome
    withdraw_defect_check_outcome = _withdraw_defect_check_outcome
    set_defect_check_status = _set_defect_check_status
    defect_check_totals = _defect_check_totals
    create_defect_test = _create_defect_test
    list_defect_tests = _list_defect_tests
    get_defect_test = _get_defect_test
    record_defect_test_result = _record_defect_test_result
    withdraw_defect_test_result = _withdraw_defect_test_result
    set_defect_test_status = _set_defect_test_status
    defect_test_totals = _defect_test_totals
    create_defect_notice = _create_defect_notice
    list_defect_notices = _list_defect_notices
    get_defect_notice = _get_defect_notice
    open_defect_notices = _open_defect_notices
    certify_defect_corrected = _certify_defect_corrected
    set_defect_notice_status = _set_defect_notice_status
    assess_defect_cost = _assess_defect_cost
    clear_defect_cost = _clear_defect_cost
    create_snag = _create_snag
    list_snags = _list_snags
    snag_totals = _snag_totals
    mark_snag_ready = _mark_snag_ready
    reinspect_snag = _reinspect_snag
    set_snag_status = _set_snag_status
    correct_snag = _correct_snag
    create_design_part = _create_design_part
    list_design_parts = _list_design_parts
    get_design_part = _get_design_part
    correct_design_part = _correct_design_part
    set_design_part_status = _set_design_part_status
    design_part_totals = _design_part_totals
    create_disorderly_conduct = _create_disorderly_conduct
    list_disorderly_conduct = _list_disorderly_conduct
    get_disorderly_conduct = _get_disorderly_conduct
    correct_disorderly_conduct = _correct_disorderly_conduct
    set_disorderly_conduct_status = _set_disorderly_conduct_status
    disorderly_conduct_totals = _disorderly_conduct_totals
    create_dispute = _create_dispute
    list_disputes = _list_disputes
    get_dispute = _get_dispute
    record_dispute_referral = _record_dispute_referral
    record_dispute_decision = _record_dispute_decision
    record_dispute_arbitration = _record_dispute_arbitration
    record_dispute_cost = _record_dispute_cost
    withdraw_dispute_fact = _withdraw_dispute_fact
    set_dispute_status = _set_dispute_status
    dispute_totals = _dispute_totals
    dispute_cost_totals = _dispute_cost_totals
    create_dust_control = _create_dust_control
    list_dust_control = _list_dust_control
    get_dust_control = _get_dust_control
    correct_dust_control = _correct_dust_control
    set_dust_control_status = _set_dust_control_status
    dust_control_totals = _dust_control_totals
    create_early_warning = _create_early_warning
    list_early_warnings = _list_early_warnings
    get_early_warning = _get_early_warning
    record_early_warning_estimate = _record_early_warning_estimate
    withdraw_early_warning_estimate = _withdraw_early_warning_estimate
    record_early_warning_instruction = _record_early_warning_instruction
    withdraw_early_warning_instruction = _withdraw_early_warning_instruction
    correct_early_warning = _correct_early_warning
    set_early_warning_status = _set_early_warning_status
    early_warning_exposure = _early_warning_exposure
    create_earned_value = _create_earned_value
    list_earned_value = _list_earned_value
    get_earned_value = _get_earned_value
    correct_earned_value = _correct_earned_value
    set_earned_value_status = _set_earned_value_status
    earned_value_totals = _earned_value_totals
    create_employer_insurance = _create_employer_insurance
    list_employer_insurance = _list_employer_insurance
    get_employer_insurance = _get_employer_insurance
    correct_employer_insurance = _correct_employer_insurance
    set_employer_insurance_status = _set_employer_insurance_status
    employer_insurance_totals = _employer_insurance_totals
    create_employment_record = _create_employment_record
    list_employment_records = _list_employment_records
    get_employment_record = _get_employment_record
    correct_employment_record = _correct_employment_record
    set_employment_record_status = _set_employment_record_status
    employment_record_totals = _employment_record_totals
    create_environment = _create_environment
    list_environment = _list_environment
    get_environment = _get_environment
    agree_environment_remedy = _agree_environment_remedy
    complete_environment_remedy = _complete_environment_remedy
    withdraw_environment_agreement = _withdraw_environment_agreement
    withdraw_environment_completion = _withdraw_environment_completion
    correct_environment = _correct_environment
    set_environment_status = _set_environment_status
    environment_totals = _environment_totals
    create_environmentalist = _create_environmentalist
    list_environmentalist = _list_environmentalist
    get_environmentalist = _get_environmentalist
    correct_environmentalist = _correct_environmentalist
    set_environmentalist_status = _set_environmentalist_status
    environmentalist_totals = _environmentalist_totals
    create_erosion_control = _create_erosion_control
    list_erosion_control = _list_erosion_control
    get_erosion_control = _get_erosion_control
    correct_erosion_control = _correct_erosion_control
    set_erosion_control_status = _set_erosion_control_status
    erosion_control_totals = _erosion_control_totals
    create_ethics_requirements = _create_ethics_requirements
    list_ethics_requirements = _list_ethics_requirements
    get_ethics_requirements = _get_ethics_requirements
    correct_ethics_requirements = _correct_ethics_requirements
    set_ethics_requirements_status = _set_ethics_requirements_status
    ethics_requirements_totals = _ethics_requirements_totals
    create_claim_event = _create_claim_event
    list_claim_events = _list_claim_events
    get_claim_event = _get_claim_event
    add_prolongation_line = _add_prolongation_line
    decide_claim_event = _decide_claim_event
    set_claim_event_status = _set_claim_event_status
    final_checklist_blockers = _final_checklist_blockers
    list_final_checklist = _list_final_checklist
    set_final_checklist_item = _set_final_checklist_item
    create_completion_extension = _create_completion_extension
    eot_totals = _eot_totals
    list_completion_extensions = _list_completion_extensions
    get_completion_extension = _get_completion_extension
    revised_completion_date = _revised_completion_date
    set_completion_extension_status = _set_completion_extension_status
    create_extraction_area = _create_extraction_area
    list_extraction_areas = _list_extraction_areas
    get_extraction_area = _get_extraction_area
    correct_extraction_area = _correct_extraction_area
    set_extraction_area_status = _set_extraction_area_status
    extraction_areas_totals = _extraction_areas_totals

"""Store method bindings: store_sociologist to store_variation_rate_buildup domains."""

from .store_sociologist import (
    _correct_sociologist,
    _create_sociologist,
    _get_sociologist,
    _list_sociologist,
    _set_sociologist_status,
    _sociologist_totals,
)
from .store_spill_cleanups import (
    _correct_spill_cleanups,
    _create_spill_cleanups,
    _get_spill_cleanups,
    _list_spill_cleanups,
    _set_spill_cleanups_status,
    _spill_cleanups_totals,
)
from .store_staff_facilities import (
    _correct_staff_facility,
    _create_staff_facility,
    _get_staff_facility,
    _list_staff_facilities,
    _set_staff_facility_status,
    _staff_facilities_totals,
)
from .store_stakeholders import (
    _correct_stakeholder_request,
    _create_stakeholder_request,
    _fulfil_stakeholder_request,
    _get_stakeholder_request,
    _list_stakeholder_requests,
    _set_stakeholder_status,
    _stakeholder_totals,
    _withdraw_stakeholder_fulfilment,
)
from .store_subcontract_approvals import (
    _create_subcontract_approval,
    _get_subcontract_approval,
    _list_subcontract_approvals,
    _record_subcontract_decision,
    _record_subcontract_declaration,
    _set_subcontract_approval_status,
    _subcontract_approval_totals,
    _withdraw_subcontract_decision,
    _withdraw_subcontract_declaration,
)
from .store_subcontractors import (
    _add_sub_deduction,
    _add_sub_item,
    _add_sub_payment,
    _create_sub_claim,
    _create_subcontract,
    _delete_sub_deduction,
    _delete_sub_item,
    _delete_subcontract,
    _get_sub_claim,
    _get_subcontract,
    _list_sub_claims,
    _list_sub_deductions,
    _list_sub_items,
    _list_sub_payments,
    _list_subcontracts,
    _reverse_sub_payment,
    _set_sub_claim_delay_damages,
    _set_sub_claim_status,
    _set_sub_quantities,
    _sub_claim_chain,
    _sub_claim_lines,
    _sub_due_base_date,
    _sub_due_date,
    _sub_first_certified_date,
    _sub_frozen_terms,
    _sub_previous,
    _supersede_sub_claim,
)
from .store_suppliers import (
    _correct_supplier,
    _create_supplier,
    _get_supplier,
    _list_suppliers,
    _record_supplier_remedied,
    _record_supplier_substitution,
    _require_supplier_remedy,
    _set_supplier_status,
    _supplier_totals,
    _withdraw_supplier_fact,
)
from .store_tax_adjustments import (
    _correct_tax_adjustment,
    _create_tax_adjustment,
    _get_tax_adjustment,
    _list_tax_adjustments,
    _record_tax_adjustment,
    _set_tax_adjustment_status,
    _tax_adjustment_totals,
    _withdraw_tax_adjustment,
)
from .store_temporary_works import (
    _blocked_boq_items,
    _create_temporary_work,
    _get_temporary_work,
    _import_temporary_works_csv,
    _list_temporary_works,
    _record_temporary_works_decision,
    _record_third_party_approval,
    _set_temporary_works_status,
    _temporary_works_totals,
    _withdraw_temporary_works_decision,
    _withdraw_third_party_approval,
)
from .store_tender_bids import (
    _award_tender_bid,
    _correct_tender_bid,
    _create_tender_bid,
    _get_tender_bid,
    _list_tender_bids,
    _set_tender_bid_status,
    _tender_bid_totals,
    _unaward_tender_bid,
)
from .store_termination_payments import (
    _correct_termination_payment,
    _create_termination_payment,
    _get_termination_payment,
    _list_termination_payments,
    _set_termination_payment_status,
    _termination_payment_totals,
)
from .store_terminations import (
    _correct_termination,
    _create_termination,
    _get_termination,
    _list_terminations,
    _pm_decide_termination,
    _record_termination_duty,
    _set_termination_status,
    _terminate,
    _termination_totals,
    _withdraw_pm_decision,
    _withdraw_termination,
    _withdraw_termination_duty,
)
from .store_toolbox_talks import (
    _correct_toolbox_talk,
    _create_toolbox_talk,
    _get_toolbox_talk,
    _list_toolbox_talks,
    _set_toolbox_talk_status,
    _toolbox_talk_totals,
)
from .store_transmittals import (
    _acknowledge_transmittal,
    _correct_transmittal,
    _create_transmittal,
    _get_transmittal,
    _list_transmittals,
    _set_transmittal_status,
    _transmittal_totals,
    _withdraw_transmittal_ack,
)
from .store_tree_plantings import (
    _correct_tree_plantings,
    _create_tree_plantings,
    _get_tree_plantings,
    _list_tree_plantings,
    _set_tree_plantings_status,
    _tree_plantings_totals,
)
from .store_undo import (
    _amend_variation,
    _audit,
    _count_audit,
    _create_corrected_claim,
    _create_rework_claim,
    _delete_boq_items,
    _delete_claim,
    _delete_contract,
    _delete_deduction,
    _delete_item,
    _delete_measurement_sheet,
    _file_already_imported,
    _forget_imported_file,
    _list_audit,
    _record_imported_file,
    _return_claim,
    _return_claim_to_draft,
    _subcontractor_totals,
    _supersede_claim,
    _undo_return_claim,
    _update_contract_settings,
    _update_variation,
    _withdraw_variation,
)
from .store_unpriced_items import (
    _correct_unpriced_items,
    _create_unpriced_items,
    _get_unpriced_items,
    _list_unpriced_items,
    _set_unpriced_items_status,
    _unpriced_items_totals,
)
from .store_unresolved_es_issues import (
    _correct_unresolved_es_issues,
    _create_unresolved_es_issues,
    _get_unresolved_es_issues,
    _list_unresolved_es_issues,
    _set_unresolved_es_issues_status,
    _unresolved_es_issues_totals,
)
from .store_value_engineering import (
    _correct_value_engineering,
    _create_value_engineering,
    _get_value_engineering,
    _list_value_engineering,
    _set_value_engineering_status,
    _value_engineering_totals,
)
from .store_variation_decisions import (
    _correct_variation_decision,
    _create_variation_decision,
    _get_variation_decision,
    _list_variation_decisions,
    _set_variation_decision_status,
    _variation_decision_totals,
)
from .store_variation_programs import (
    _correct_variation_programs,
    _create_variation_programs,
    _get_variation_programs,
    _list_variation_programs,
    _set_variation_programs_status,
    _variation_programs_totals,
)
from .store_variation_quotations import (
    _correct_variation_quotation,
    _create_variation_quotation,
    _get_variation_quotation,
    _list_variation_quotations,
    _set_variation_quotation_status,
    _variation_quotation_totals,
)
from .store_variation_rate_buildup import (
    _correct_rate_component,
    _create_rate_component,
    _get_rate_component,
    _list_rate_components,
    _rate_buildup_totals,
    _set_rate_component_status,
)


class BindingsFMixin:
    create_sociologist = _create_sociologist
    list_sociologist = _list_sociologist
    get_sociologist = _get_sociologist
    correct_sociologist = _correct_sociologist
    set_sociologist_status = _set_sociologist_status
    sociologist_totals = _sociologist_totals
    create_spill_cleanups = _create_spill_cleanups
    list_spill_cleanups = _list_spill_cleanups
    get_spill_cleanups = _get_spill_cleanups
    correct_spill_cleanups = _correct_spill_cleanups
    set_spill_cleanups_status = _set_spill_cleanups_status
    spill_cleanups_totals = _spill_cleanups_totals
    create_staff_facility = _create_staff_facility
    list_staff_facilities = _list_staff_facilities
    get_staff_facility = _get_staff_facility
    correct_staff_facility = _correct_staff_facility
    set_staff_facility_status = _set_staff_facility_status
    staff_facilities_totals = _staff_facilities_totals
    create_stakeholder_request = _create_stakeholder_request
    list_stakeholder_requests = _list_stakeholder_requests
    get_stakeholder_request = _get_stakeholder_request
    fulfil_stakeholder_request = _fulfil_stakeholder_request
    withdraw_stakeholder_fulfilment = _withdraw_stakeholder_fulfilment
    correct_stakeholder_request = _correct_stakeholder_request
    set_stakeholder_status = _set_stakeholder_status
    stakeholder_totals = _stakeholder_totals
    create_subcontract_approval = _create_subcontract_approval
    list_subcontract_approvals = _list_subcontract_approvals
    get_subcontract_approval = _get_subcontract_approval
    record_subcontract_declaration = _record_subcontract_declaration
    withdraw_subcontract_declaration = _withdraw_subcontract_declaration
    record_subcontract_decision = _record_subcontract_decision
    withdraw_subcontract_decision = _withdraw_subcontract_decision
    set_subcontract_approval_status = _set_subcontract_approval_status
    subcontract_approval_totals = _subcontract_approval_totals
    create_subcontract = _create_subcontract
    list_subcontracts = _list_subcontracts
    get_subcontract = _get_subcontract
    add_sub_item = _add_sub_item
    list_sub_items = _list_sub_items
    create_sub_claim = _create_sub_claim
    get_sub_claim = _get_sub_claim
    list_sub_claims = _list_sub_claims
    set_sub_quantities = _set_sub_quantities
    set_sub_claim_delay_damages = _set_sub_claim_delay_damages
    sub_claim_lines = _sub_claim_lines
    add_sub_deduction = _add_sub_deduction
    list_sub_deductions = _list_sub_deductions
    delete_sub_deduction = _delete_sub_deduction
    delete_subcontract = _delete_subcontract
    delete_sub_item = _delete_sub_item
    supersede_sub_claim = _supersede_sub_claim
    set_sub_claim_status = _set_sub_claim_status
    add_sub_payment = _add_sub_payment
    list_sub_payments = _list_sub_payments
    reverse_sub_payment = _reverse_sub_payment
    _sub_previous = _sub_previous
    sub_claim_chain = _sub_claim_chain
    sub_first_certified_date = _sub_first_certified_date
    sub_due_base_date = _sub_due_base_date
    sub_due_date = _sub_due_date
    sub_frozen_terms = _sub_frozen_terms
    create_supplier = _create_supplier
    list_suppliers = _list_suppliers
    get_supplier = _get_supplier
    require_supplier_remedy = _require_supplier_remedy
    record_supplier_remedied = _record_supplier_remedied
    record_supplier_substitution = _record_supplier_substitution
    withdraw_supplier_fact = _withdraw_supplier_fact
    correct_supplier = _correct_supplier
    set_supplier_status = _set_supplier_status
    supplier_totals = _supplier_totals
    create_tax_adjustment = _create_tax_adjustment
    list_tax_adjustments = _list_tax_adjustments
    get_tax_adjustment = _get_tax_adjustment
    record_tax_adjustment = _record_tax_adjustment
    withdraw_tax_adjustment = _withdraw_tax_adjustment
    correct_tax_adjustment = _correct_tax_adjustment
    set_tax_adjustment_status = _set_tax_adjustment_status
    tax_adjustment_totals = _tax_adjustment_totals
    create_temporary_work = _create_temporary_work
    list_temporary_works = _list_temporary_works
    get_temporary_work = _get_temporary_work
    record_temporary_works_decision = _record_temporary_works_decision
    withdraw_temporary_works_decision = _withdraw_temporary_works_decision
    record_third_party_approval = _record_third_party_approval
    withdraw_third_party_approval = _withdraw_third_party_approval
    set_temporary_works_status = _set_temporary_works_status
    temporary_works_totals = _temporary_works_totals
    blocked_boq_items = _blocked_boq_items
    import_temporary_works_csv = _import_temporary_works_csv
    create_tender_bid = _create_tender_bid
    list_tender_bids = _list_tender_bids
    get_tender_bid = _get_tender_bid
    correct_tender_bid = _correct_tender_bid
    award_tender_bid = _award_tender_bid
    unaward_tender_bid = _unaward_tender_bid
    set_tender_bid_status = _set_tender_bid_status
    tender_bid_totals = _tender_bid_totals
    create_termination_payment = _create_termination_payment
    list_termination_payments = _list_termination_payments
    get_termination_payment = _get_termination_payment
    correct_termination_payment = _correct_termination_payment
    set_termination_payment_status = _set_termination_payment_status
    termination_payment_totals = _termination_payment_totals
    create_termination = _create_termination
    list_terminations = _list_terminations
    get_termination = _get_termination
    pm_decide_termination = _pm_decide_termination
    withdraw_pm_decision = _withdraw_pm_decision
    terminate = _terminate
    withdraw_termination = _withdraw_termination
    record_termination_duty = _record_termination_duty
    withdraw_termination_duty = _withdraw_termination_duty
    correct_termination = _correct_termination
    set_termination_status = _set_termination_status
    termination_totals = _termination_totals
    create_toolbox_talk = _create_toolbox_talk
    list_toolbox_talks = _list_toolbox_talks
    get_toolbox_talk = _get_toolbox_talk
    correct_toolbox_talk = _correct_toolbox_talk
    set_toolbox_talk_status = _set_toolbox_talk_status
    toolbox_talk_totals = _toolbox_talk_totals
    create_transmittal = _create_transmittal
    list_transmittals = _list_transmittals
    get_transmittal = _get_transmittal
    acknowledge_transmittal = _acknowledge_transmittal
    withdraw_transmittal_ack = _withdraw_transmittal_ack
    correct_transmittal = _correct_transmittal
    set_transmittal_status = _set_transmittal_status
    transmittal_totals = _transmittal_totals
    create_tree_plantings = _create_tree_plantings
    list_tree_plantings = _list_tree_plantings
    get_tree_plantings = _get_tree_plantings
    correct_tree_plantings = _correct_tree_plantings
    set_tree_plantings_status = _set_tree_plantings_status
    tree_plantings_totals = _tree_plantings_totals
    file_already_imported = _file_already_imported
    record_imported_file = _record_imported_file
    forget_imported_file = _forget_imported_file
    update_contract_settings = _update_contract_settings
    delete_boq_items = _delete_boq_items
    delete_item = _delete_item
    delete_deduction = _delete_deduction
    delete_measurement_sheet = _delete_measurement_sheet
    delete_claim = _delete_claim
    create_corrected_claim = _create_corrected_claim
    supersede_claim = _supersede_claim
    return_claim_to_draft = _return_claim_to_draft
    withdraw_variation = _withdraw_variation
    update_variation = _update_variation
    amend_variation = _amend_variation
    return_claim = _return_claim
    undo_return_claim = _undo_return_claim
    create_rework_claim = _create_rework_claim
    audit = _audit
    list_audit = _list_audit
    count_audit = _count_audit
    delete_contract = _delete_contract
    subcontractor_totals = _subcontractor_totals
    create_unpriced_items = _create_unpriced_items
    list_unpriced_items = _list_unpriced_items
    get_unpriced_items = _get_unpriced_items
    correct_unpriced_items = _correct_unpriced_items
    set_unpriced_items_status = _set_unpriced_items_status
    unpriced_items_totals = _unpriced_items_totals
    create_unresolved_es_issues = _create_unresolved_es_issues
    list_unresolved_es_issues = _list_unresolved_es_issues
    get_unresolved_es_issues = _get_unresolved_es_issues
    correct_unresolved_es_issues = _correct_unresolved_es_issues
    set_unresolved_es_issues_status = _set_unresolved_es_issues_status
    unresolved_es_issues_totals = _unresolved_es_issues_totals
    create_value_engineering = _create_value_engineering
    list_value_engineering = _list_value_engineering
    get_value_engineering = _get_value_engineering
    correct_value_engineering = _correct_value_engineering
    set_value_engineering_status = _set_value_engineering_status
    value_engineering_totals = _value_engineering_totals
    create_variation_decision = _create_variation_decision
    list_variation_decisions = _list_variation_decisions
    get_variation_decision = _get_variation_decision
    correct_variation_decision = _correct_variation_decision
    set_variation_decision_status = _set_variation_decision_status
    variation_decision_totals = _variation_decision_totals
    create_variation_programs = _create_variation_programs
    list_variation_programs = _list_variation_programs
    get_variation_programs = _get_variation_programs
    correct_variation_programs = _correct_variation_programs
    set_variation_programs_status = _set_variation_programs_status
    variation_programs_totals = _variation_programs_totals
    create_variation_quotation = _create_variation_quotation
    list_variation_quotations = _list_variation_quotations
    get_variation_quotation = _get_variation_quotation
    correct_variation_quotation = _correct_variation_quotation
    set_variation_quotation_status = _set_variation_quotation_status
    variation_quotation_totals = _variation_quotation_totals
    create_rate_component = _create_rate_component
    list_rate_components = _list_rate_components
    get_rate_component = _get_rate_component
    correct_rate_component = _correct_rate_component
    set_rate_component_status = _set_rate_component_status
    rate_buildup_totals = _rate_buildup_totals

"""Store method bindings: store_loan_suspensions to store_purchase domains."""

from .store_loan_suspensions import (
    _correct_loan_suspension,
    _create_loan_suspension,
    _get_loan_suspension,
    _list_loan_suspensions,
    _loan_suspension_totals,
    _notify_loan_suspension,
    _record_loan_suspension_sums,
    _set_loan_suspension_status,
    _termination_notice_loan_suspension,
    _withdraw_loan_suspension_fact,
)
from .store_local_labor import (
    _correct_local_labor,
    _create_local_labor,
    _get_local_labor,
    _list_local_labor,
    _local_labor_totals,
    _set_local_labor_status,
)
from .store_materials import (
    _correct_material,
    _create_material,
    _get_material,
    _import_materials,
    _list_materials,
    _materials_totals,
    _set_material_status,
)
from .store_measure_book import (
    _correct_measure_book,
    _create_measure_book,
    _get_measure_book,
    _list_measure_book,
    _measure_book_check,
    _set_measure_book_status,
)
from .store_meetings import (
    _correct_meeting,
    _correct_meeting_action,
    _create_meeting,
    _create_meeting_action,
    _get_meeting,
    _get_meeting_action,
    _list_meeting_actions,
    _list_meetings,
    _mark_meeting_action_done,
    _meeting_action_counts,
    _meeting_action_owner_counts,
    _record_meeting_record,
    _set_meeting_action_status,
    _set_meeting_status,
    _withdraw_meeting_action_done,
    _withdraw_meeting_record,
)
from .store_misprocurement import (
    _correct_misprocurement,
    _create_misprocurement,
    _get_misprocurement,
    _list_misprocurement,
    _misprocurement_totals,
    _set_misprocurement_status,
)
from .store_mobilization import (
    _cesmp_review_due,
    _correct_mobilization_submission,
    _create_mobilization_submission,
    _get_mobilization_submission,
    _list_mobilization_submissions,
    _mobilization_counts,
    _record_mobilization_decision,
    _record_mobilized,
    _set_mobilization_submission_status,
    _withdraw_mobilization_decision,
    _withdraw_mobilized,
)
from .store_monthly_progress import (
    _correct_monthly_progress,
    _create_monthly_progress,
    _get_monthly_progress,
    _list_monthly_progress,
    _monthly_progress,
    _set_monthly_progress_status,
)
from .store_next_claim import _next_claim_forecast
from .store_nominated_parties import (
    _correct_nominated_party,
    _create_nominated_party,
    _get_nominated_party,
    _list_nominated_parties,
    _nominated_party_totals,
    _set_nominated_party_status,
)
from .store_non_discrimination import (
    _correct_non_discrimination,
    _create_non_discrimination,
    _get_non_discrimination,
    _list_non_discrimination,
    _non_discrimination_totals,
    _set_non_discrimination_status,
)
from .store_non_project_incidents import (
    _correct_non_project_incidents,
    _create_non_project_incidents,
    _get_non_project_incidents,
    _list_non_project_incidents,
    _non_project_incidents_totals,
    _set_non_project_incidents_status,
)
from .store_ordered_delays import (
    _create_ordered_delay,
    _get_ordered_delay,
    _list_ordered_delays,
    _ordered_delay_totals,
    _record_ordered_delay_resume,
    _set_ordered_delay_status,
    _withdraw_ordered_delay_resume,
)
from .store_other_contractors import (
    _correct_other_contractor,
    _create_other_contractor,
    _get_other_contractor,
    _list_other_contractors,
    _other_contractor_totals,
    _record_other_contractor_finish,
    _record_other_contractor_modification,
    _record_other_contractor_start,
    _set_other_contractor_status,
    _withdraw_other_contractor_fact,
)
from .store_payments_portfolio import (
    _certified_chain,
    _correct_allocation,
    _frozen_payment_due_days,
    _list_payments,
    _portfolio,
    _receivables_aging,
    _record_payment,
    _reverse_payment,
    _set_archived,
    _workload,
)
from .store_personnel_leave import (
    _correct_personnel_leave,
    _create_personnel_leave,
    _get_personnel_leave,
    _list_personnel_leave,
    _personnel_leave_totals,
    _set_personnel_leave_status,
)
from .store_personnel_training import (
    _correct_personnel_training,
    _create_personnel_training,
    _get_personnel_training,
    _list_personnel_training,
    _personnel_training_totals,
    _set_personnel_training_status,
)
from .store_pest_nuisance import (
    _correct_pest_nuisance,
    _create_pest_nuisance,
    _get_pest_nuisance,
    _list_pest_nuisance,
    _pest_nuisance_totals,
    _set_pest_nuisance_status,
)
from .store_plant_hire import (
    _correct_plant_hire,
    _create_plant_hire,
    _get_plant_hire,
    _list_plant_hire,
    _plant_hire_totals,
    _set_plant_hire_status,
)
from .store_pm_communications import (
    _correct_pm_communication,
    _create_pm_communication,
    _deliver_pm_communication,
    _get_pm_communication,
    _list_pm_communications,
    _pm_communication_counts,
    _set_pm_communication_status,
    _withdraw_pm_communication_delivery,
)
from .store_practice_classifications import (
    _correct_practice_classification,
    _create_practice_classification,
    _get_practice_classification,
    _list_practice_classifications,
    _practice_classification_totals,
    _set_practice_classification_status,
)
from .store_preliminaries import (
    _correct_preliminary,
    _create_preliminary,
    _get_preliminary,
    _list_preliminaries,
    _preliminaries_totals,
    _set_preliminary_status,
)
from .store_procurement import (
    _correct_procurement,
    _create_procurement,
    _get_procurement,
    _list_procurement,
    _procurement_totals,
    _set_procurement_status,
)
from .store_program_reports import (
    _approve_program_report,
    _create_program_report,
    _get_program_report,
    _list_program_reports,
    _set_program_report_status,
    _withdraw_program_approval,
)
from .store_progress_es_metrics import (
    _correct_progress_es_metrics,
    _create_progress_es_metrics,
    _get_progress_es_metrics,
    _list_progress_es_metrics,
    _progress_es_metrics_totals,
    _set_progress_es_metrics_status,
)
from .store_project_vehicle_incidents import (
    _correct_project_vehicle_incident,
    _create_project_vehicle_incident,
    _get_project_vehicle_incident,
    _list_project_vehicle_incidents,
    _project_vehicle_incidents_totals,
    _set_project_vehicle_incident_status,
)
from .store_purchase import (
    _add_purchase_line,
    _correct_purchase_terms,
    _create_purchase_order,
    _import_purchase_lines,
    _list_purchase_orders,
    _purchase_match,
    _record_delivery,
    _record_supplier_invoice,
    _set_delivery_status,
    _set_purchase_order_status,
    _set_supplier_invoice_status,
)


class BindingsDMixin:
    create_loan_suspension = _create_loan_suspension
    list_loan_suspensions = _list_loan_suspensions
    get_loan_suspension = _get_loan_suspension
    notify_loan_suspension = _notify_loan_suspension
    record_loan_suspension_sums = _record_loan_suspension_sums
    termination_notice_loan_suspension = _termination_notice_loan_suspension
    withdraw_loan_suspension_fact = _withdraw_loan_suspension_fact
    correct_loan_suspension = _correct_loan_suspension
    set_loan_suspension_status = _set_loan_suspension_status
    loan_suspension_totals = _loan_suspension_totals
    create_local_labor = _create_local_labor
    list_local_labor = _list_local_labor
    get_local_labor = _get_local_labor
    correct_local_labor = _correct_local_labor
    set_local_labor_status = _set_local_labor_status
    local_labor_totals = _local_labor_totals
    create_material = _create_material
    list_materials = _list_materials
    get_material = _get_material
    correct_material = _correct_material
    set_material_status = _set_material_status
    materials_totals = _materials_totals
    import_materials = _import_materials
    create_measure_book = _create_measure_book
    list_measure_book = _list_measure_book
    get_measure_book = _get_measure_book
    correct_measure_book = _correct_measure_book
    set_measure_book_status = _set_measure_book_status
    measure_book_check = _measure_book_check
    create_meeting = _create_meeting
    list_meetings = _list_meetings
    get_meeting = _get_meeting
    record_meeting_record = _record_meeting_record
    withdraw_meeting_record = _withdraw_meeting_record
    correct_meeting = _correct_meeting
    set_meeting_status = _set_meeting_status
    create_meeting_action = _create_meeting_action
    list_meeting_actions = _list_meeting_actions
    get_meeting_action = _get_meeting_action
    mark_meeting_action_done = _mark_meeting_action_done
    withdraw_meeting_action_done = _withdraw_meeting_action_done
    set_meeting_action_status = _set_meeting_action_status
    meeting_action_counts = _meeting_action_counts
    correct_meeting_action = _correct_meeting_action
    meeting_action_owner_counts = _meeting_action_owner_counts
    create_misprocurement = _create_misprocurement
    list_misprocurement = _list_misprocurement
    get_misprocurement = _get_misprocurement
    correct_misprocurement = _correct_misprocurement
    set_misprocurement_status = _set_misprocurement_status
    misprocurement_totals = _misprocurement_totals
    create_mobilization_submission = _create_mobilization_submission
    list_mobilization_submissions = _list_mobilization_submissions
    get_mobilization_submission = _get_mobilization_submission
    record_mobilization_decision = _record_mobilization_decision
    withdraw_mobilization_decision = _withdraw_mobilization_decision
    record_mobilized = _record_mobilized
    withdraw_mobilized = _withdraw_mobilized
    correct_mobilization_submission = _correct_mobilization_submission
    set_mobilization_submission_status = _set_mobilization_submission_status
    cesmp_review_due = _cesmp_review_due
    mobilization_counts = _mobilization_counts
    create_monthly_progress = _create_monthly_progress
    list_monthly_progress = _list_monthly_progress
    get_monthly_progress = _get_monthly_progress
    monthly_progress = _monthly_progress
    correct_monthly_progress = _correct_monthly_progress
    set_monthly_progress_status = _set_monthly_progress_status
    next_claim_forecast = _next_claim_forecast
    create_nominated_party = _create_nominated_party
    list_nominated_parties = _list_nominated_parties
    get_nominated_party = _get_nominated_party
    correct_nominated_party = _correct_nominated_party
    set_nominated_party_status = _set_nominated_party_status
    nominated_party_totals = _nominated_party_totals
    create_non_discrimination = _create_non_discrimination
    list_non_discrimination = _list_non_discrimination
    get_non_discrimination = _get_non_discrimination
    correct_non_discrimination = _correct_non_discrimination
    set_non_discrimination_status = _set_non_discrimination_status
    non_discrimination_totals = _non_discrimination_totals
    create_non_project_incidents = _create_non_project_incidents
    list_non_project_incidents = _list_non_project_incidents
    get_non_project_incidents = _get_non_project_incidents
    correct_non_project_incidents = _correct_non_project_incidents
    set_non_project_incidents_status = _set_non_project_incidents_status
    non_project_incidents_totals = _non_project_incidents_totals
    create_ordered_delay = _create_ordered_delay
    list_ordered_delays = _list_ordered_delays
    get_ordered_delay = _get_ordered_delay
    record_ordered_delay_resume = _record_ordered_delay_resume
    withdraw_ordered_delay_resume = _withdraw_ordered_delay_resume
    set_ordered_delay_status = _set_ordered_delay_status
    ordered_delay_totals = _ordered_delay_totals
    create_other_contractor = _create_other_contractor
    list_other_contractors = _list_other_contractors
    get_other_contractor = _get_other_contractor
    record_other_contractor_start = _record_other_contractor_start
    record_other_contractor_finish = _record_other_contractor_finish
    record_other_contractor_modification = _record_other_contractor_modification
    withdraw_other_contractor_fact = _withdraw_other_contractor_fact
    correct_other_contractor = _correct_other_contractor
    set_other_contractor_status = _set_other_contractor_status
    other_contractor_totals = _other_contractor_totals
    certified_chain = _certified_chain
    frozen_payment_due_days = _frozen_payment_due_days
    record_payment = _record_payment
    list_payments = _list_payments
    reverse_payment = _reverse_payment
    correct_allocation = _correct_allocation
    set_archived = _set_archived
    portfolio = _portfolio
    receivables_aging = _receivables_aging
    workload = _workload
    create_personnel_leave = _create_personnel_leave
    list_personnel_leave = _list_personnel_leave
    get_personnel_leave = _get_personnel_leave
    correct_personnel_leave = _correct_personnel_leave
    set_personnel_leave_status = _set_personnel_leave_status
    personnel_leave_totals = _personnel_leave_totals
    create_personnel_training = _create_personnel_training
    list_personnel_training = _list_personnel_training
    get_personnel_training = _get_personnel_training
    correct_personnel_training = _correct_personnel_training
    set_personnel_training_status = _set_personnel_training_status
    personnel_training_totals = _personnel_training_totals
    create_pest_nuisance = _create_pest_nuisance
    list_pest_nuisance = _list_pest_nuisance
    get_pest_nuisance = _get_pest_nuisance
    correct_pest_nuisance = _correct_pest_nuisance
    set_pest_nuisance_status = _set_pest_nuisance_status
    pest_nuisance_totals = _pest_nuisance_totals
    create_plant_hire = _create_plant_hire
    list_plant_hire = _list_plant_hire
    get_plant_hire = _get_plant_hire
    correct_plant_hire = _correct_plant_hire
    set_plant_hire_status = _set_plant_hire_status
    plant_hire_totals = _plant_hire_totals
    create_pm_communication = _create_pm_communication
    list_pm_communications = _list_pm_communications
    get_pm_communication = _get_pm_communication
    deliver_pm_communication = _deliver_pm_communication
    withdraw_pm_communication_delivery = _withdraw_pm_communication_delivery
    correct_pm_communication = _correct_pm_communication
    set_pm_communication_status = _set_pm_communication_status
    pm_communication_counts = _pm_communication_counts
    create_practice_classification = _create_practice_classification
    list_practice_classifications = _list_practice_classifications
    get_practice_classification = _get_practice_classification
    correct_practice_classification = _correct_practice_classification
    set_practice_classification_status = _set_practice_classification_status
    practice_classification_totals = _practice_classification_totals
    create_preliminary = _create_preliminary
    list_preliminaries = _list_preliminaries
    get_preliminary = _get_preliminary
    correct_preliminary = _correct_preliminary
    set_preliminary_status = _set_preliminary_status
    preliminaries_totals = _preliminaries_totals
    create_procurement = _create_procurement
    list_procurement = _list_procurement
    get_procurement = _get_procurement
    correct_procurement = _correct_procurement
    set_procurement_status = _set_procurement_status
    procurement_totals = _procurement_totals
    create_program_report = _create_program_report
    list_program_reports = _list_program_reports
    get_program_report = _get_program_report
    approve_program_report = _approve_program_report
    withdraw_program_approval = _withdraw_program_approval
    set_program_report_status = _set_program_report_status
    create_progress_es_metrics = _create_progress_es_metrics
    list_progress_es_metrics = _list_progress_es_metrics
    get_progress_es_metrics = _get_progress_es_metrics
    correct_progress_es_metrics = _correct_progress_es_metrics
    set_progress_es_metrics_status = _set_progress_es_metrics_status
    progress_es_metrics_totals = _progress_es_metrics_totals
    create_project_vehicle_incident = _create_project_vehicle_incident
    list_project_vehicle_incidents = _list_project_vehicle_incidents
    get_project_vehicle_incident = _get_project_vehicle_incident
    correct_project_vehicle_incident = _correct_project_vehicle_incident
    set_project_vehicle_incident_status = _set_project_vehicle_incident_status
    project_vehicle_incidents_totals = _project_vehicle_incidents_totals
    create_purchase_order = _create_purchase_order
    add_purchase_line = _add_purchase_line
    import_purchase_lines = _import_purchase_lines
    record_delivery = _record_delivery
    record_supplier_invoice = _record_supplier_invoice
    set_purchase_order_status = _set_purchase_order_status
    set_delivery_status = _set_delivery_status
    set_supplier_invoice_status = _set_supplier_invoice_status
    correct_purchase_terms = _correct_purchase_terms
    list_purchase_orders = _list_purchase_orders
    purchase_match = _purchase_match

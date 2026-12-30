"""Variations, final accounts, permits and welfare inspections.

Decimals are stored as TEXT so no binary floating point ever touches
money or quantities.
"""

VARIATIONS_SCHEMA = """CREATE TABLE IF NOT EXISTS avoidable_costs (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    variation_cost TEXT NOT NULL,
    claimed_amount TEXT NOT NULL,
    currency TEXT NOT NULL,
    claim_date TEXT NOT NULL,
    warning_state TEXT NOT NULL,
    warning_date TEXT NOT NULL DEFAULT '',
    warning_reference TEXT NOT NULL DEFAULT '',
    assessment_state TEXT NOT NULL,
    avoidable_amount TEXT NOT NULL DEFAULT '',
    assessment_date TEXT NOT NULL DEFAULT '',
    assessment_reference TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS acceleration_proposals (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    scope TEXT NOT NULL,
    proposal_date TEXT NOT NULL,
    priced_amount TEXT NOT NULL,
    currency TEXT NOT NULL,
    target_date TEXT NOT NULL,
    decision_state TEXT NOT NULL,
    decision_date TEXT NOT NULL DEFAULT '',
    decision_reference TEXT NOT NULL DEFAULT '',
    variation_reference TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS retention_substitutions (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    retention_amount TEXT NOT NULL,
    currency TEXT NOT NULL,
    record_date TEXT NOT NULL,
    substitution_state TEXT NOT NULL,
    guarantee_reference TEXT NOT NULL DEFAULT '',
    bank TEXT NOT NULL DEFAULT '',
    guarantee_amount TEXT NOT NULL DEFAULT '',
    guarantee_date TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT '',
    claim_deadline TEXT NOT NULL DEFAULT '',
    guarantee_expiry TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS unpriced_items (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    item TEXT NOT NULL,
    claimed_amount TEXT NOT NULL,
    currency TEXT NOT NULL,
    claim_date TEXT NOT NULL,
    rate_state TEXT NOT NULL,
    rate_reference TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS rate_breakdowns (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    boq_item TEXT NOT NULL,
    rate_amount TEXT NOT NULL,
    currency TEXT NOT NULL,
    request_date TEXT NOT NULL,
    breakdown_state TEXT NOT NULL,
    provided_date TEXT NOT NULL DEFAULT '',
    labor_amount TEXT NOT NULL DEFAULT '',
    materials_amount TEXT NOT NULL DEFAULT '',
    equipment_amount TEXT NOT NULL DEFAULT '',
    other_amount TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS variation_quotations (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    variation TEXT NOT NULL,
    request_date TEXT NOT NULL,
    period_basis TEXT NOT NULL,
    period_days INTEGER NOT NULL,
    deadline_date TEXT NOT NULL,
    quotation_state TEXT NOT NULL,
    provided_date TEXT NOT NULL DEFAULT '',
    amount TEXT NOT NULL DEFAULT '',
    currency TEXT NOT NULL DEFAULT '',
    es_risks TEXT NOT NULL DEFAULT '',
    pcc_documents_state TEXT NOT NULL DEFAULT '',
    pcc_documents TEXT NOT NULL DEFAULT '',
    assessment_state TEXT NOT NULL DEFAULT '',
    assessment_date TEXT NOT NULL DEFAULT '',
    assessment_reference TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS variation_programs (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    variation TEXT NOT NULL,
    ordered_date TEXT NOT NULL,
    inclusion_state TEXT NOT NULL,
    program_reference TEXT NOT NULL DEFAULT '',
    program_date TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS insurance_conditions (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    policy TEXT NOT NULL,
    condition_text TEXT NOT NULL,
    party TEXT NOT NULL,
    compliance_state TEXT NOT NULL,
    state_date TEXT NOT NULL DEFAULT '',
    evidence TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS variation_rates (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    variation TEXT NOT NULL,
    basis_state TEXT NOT NULL,
    boq_item TEXT NOT NULL DEFAULT '',
    pm_opinion TEXT NOT NULL DEFAULT '',
    cause TEXT NOT NULL DEFAULT '',
    quotation_reference TEXT NOT NULL DEFAULT '',
    quantity TEXT NOT NULL,
    unit TEXT NOT NULL,
    rate TEXT NOT NULL,
    currency TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS variation_rate_components (
    id INTEGER PRIMARY KEY,
    entry_id INTEGER NOT NULL REFERENCES variation_rates(id),
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    kind TEXT NOT NULL,
    description TEXT NOT NULL,
    quantity_per_unit TEXT NOT NULL,
    unit TEXT NOT NULL,
    unit_rate TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS variation_decisions (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    variation TEXT NOT NULL,
    decision_date TEXT NOT NULL,
    path TEXT NOT NULL,
    quotation_reference TEXT NOT NULL DEFAULT '',
    quotation_amount TEXT NOT NULL DEFAULT '',
    currency TEXT NOT NULL DEFAULT '',
    order_state TEXT NOT NULL DEFAULT '',
    order_reference TEXT NOT NULL DEFAULT '',
    order_date TEXT NOT NULL DEFAULT '',
    forecast_amount TEXT NOT NULL DEFAULT '',
    forecast_basis TEXT NOT NULL DEFAULT '',
    urgency_reason TEXT NOT NULL DEFAULT '',
    compensation_state TEXT NOT NULL DEFAULT '',
    compensation_reference TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS ld_overpayments (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    extension_reference TEXT NOT NULL,
    damages_paid_date TEXT NOT NULL,
    extension_date TEXT NOT NULL,
    amount TEXT NOT NULL,
    currency TEXT NOT NULL,
    correction_state TEXT NOT NULL,
    certificate_reference TEXT NOT NULL DEFAULT '',
    repayment_date TEXT NOT NULL DEFAULT '',
    interest_rate_percent TEXT NOT NULL DEFAULT '',
    day_basis TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS completion_requests (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    scope TEXT NOT NULL,
    request_date TEXT NOT NULL,
    decision_state TEXT NOT NULL,
    certificate_reference TEXT NOT NULL DEFAULT '',
    certificate_date TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS final_accounts (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    submitted_date TEXT NOT NULL,
    dlp_end_date TEXT NOT NULL,
    claimed_amount TEXT NOT NULL,
    currency TEXT NOT NULL,
    response_state TEXT NOT NULL,
    response_date TEXT NOT NULL DEFAULT '',
    dlc_reference TEXT NOT NULL DEFAULT '',
    final_amount TEXT NOT NULL DEFAULT '',
    schedule_reference TEXT NOT NULL DEFAULT '',
    schedule_scope TEXT NOT NULL DEFAULT '',
    resubmitted_date TEXT NOT NULL DEFAULT '',
    payment_certificate_reference TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS area_activities (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    area TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    activity_state TEXT NOT NULL,
    major_activities TEXT NOT NULL DEFAULT '',
    protection_highlights TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS regulator_interactions (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    interaction_state TEXT NOT NULL,
    agency TEXT NOT NULL DEFAULT '',
    interaction_date TEXT NOT NULL DEFAULT '',
    subject TEXT NOT NULL DEFAULT '',
    outcome_state TEXT NOT NULL DEFAULT '',
    outcome TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS landowner_agreements (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    area TEXT NOT NULL,
    area_kind TEXT NOT NULL,
    agreement_state TEXT NOT NULL,
    agreement_date TEXT NOT NULL DEFAULT '',
    submitted_date TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS insurance_alterations (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    policy_reference TEXT NOT NULL,
    alteration TEXT NOT NULL,
    alteration_date TEXT NOT NULL,
    approval_state TEXT NOT NULL,
    decision_reference TEXT NOT NULL DEFAULT '',
    decision_date TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS rate_adjustment_cap (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    item TEXT NOT NULL,
    adjustment_date TEXT NOT NULL,
    initial_price TEXT NOT NULL,
    adjusted_price TEXT NOT NULL,
    currency TEXT NOT NULL,
    approval_state TEXT NOT NULL,
    approval_reference TEXT NOT NULL DEFAULT '',
    approval_date TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS contract_exchange_rates (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    from_currency TEXT NOT NULL,
    to_currency TEXT NOT NULL,
    rate TEXT NOT NULL,
    rate_basis TEXT NOT NULL,
    source_reference TEXT NOT NULL,
    rate_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS work_permits (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    number_required INTEGER NOT NULL,
    number_received INTEGER NOT NULL,
    actions_state TEXT NOT NULL,
    actions_taken TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS area_permits (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    area TEXT NOT NULL,
    permit_required TEXT NOT NULL,
    application_date TEXT NOT NULL,
    area_status TEXT NOT NULL,
    issued_state TEXT NOT NULL,
    issued_date TEXT NOT NULL DEFAULT '',
    submitted_date TEXT NOT NULL DEFAULT '',
    follow_up TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS quarry_relocation (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    quarry TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    relocation_state TEXT NOT NULL,
    details TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS safety_officer (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    safety_officer TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    days_worked INTEGER NOT NULL,
    full_inspections INTEGER NOT NULL,
    partial_inspections INTEGER NOT NULL,
    reports_state TEXT NOT NULL,
    reports TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS worker_ppe (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    number_workers INTEGER NOT NULL,
    work_hours INTEGER NOT NULL,
    ppe_full_percent TEXT NOT NULL,
    ppe_partial_percent TEXT NOT NULL,
    violations_state TEXT NOT NULL,
    violations_by_type TEXT NOT NULL DEFAULT '',
    warnings_given INTEGER NOT NULL,
    repeat_warnings INTEGER NOT NULL,
    follow_up_state TEXT NOT NULL,
    follow_up_actions TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS accommodation_inspection (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    accommodation TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    inspection_state TEXT NOT NULL,
    last_inspection_date TEXT NOT NULL DEFAULT '',
    highlights TEXT NOT NULL DEFAULT '',
    compliance_state TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
"""

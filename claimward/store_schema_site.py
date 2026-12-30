"""Site administration, meetings, permits and defect records.

Decimals are stored as TEXT so no binary floating point ever touches
money or quantities.
"""

SITE_SCHEMA = """CREATE TABLE IF NOT EXISTS early_warnings (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    effect_kind TEXT NOT NULL,
    warned_date TEXT NOT NULL,
    description TEXT NOT NULL,
    estimate_requested_date TEXT,
    estimate_date TEXT,
    estimate_price_effect TEXT,
    estimate_currency TEXT NOT NULL DEFAULT '',
    estimate_delay_days INTEGER,
    instruction_reference TEXT NOT NULL DEFAULT '',
    instruction_date TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS management_meetings (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    required_by TEXT NOT NULL,
    meeting_date TEXT NOT NULL,
    business TEXT NOT NULL,
    record_provided_date TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS meeting_actions (
    id INTEGER PRIMARY KEY,
    meeting_id INTEGER NOT NULL REFERENCES management_meetings(id),
    reference TEXT NOT NULL,
    action TEXT NOT NULL,
    responsible TEXT NOT NULL,
    owner_name TEXT,
    boq_item_code TEXT,
    decided_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    done_date TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS site_possessions (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    part TEXT NOT NULL,
    pcc_date TEXT NOT NULL,
    given_date TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS adjudicator_appointments (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    occasion TEXT NOT NULL,
    occasion_date TEXT NOT NULL,
    appointing_authority TEXT,
    request_received_date TEXT,
    adjudicator_name TEXT,
    appointed_by TEXT,
    appointed_date TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS site_access_events (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    kind TEXT NOT NULL,
    party_name TEXT NOT NULL,
    purpose TEXT NOT NULL,
    event_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    outcome TEXT,
    completed_date TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS mobilization_submissions (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    kind TEXT NOT NULL,
    submitted_date TEXT NOT NULL,
    description TEXT NOT NULL,
    decision TEXT,
    decision_date TEXT,
    mobilized_date TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS pm_communications (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    kind TEXT NOT NULL,
    party_name TEXT NOT NULL,
    subject TEXT NOT NULL,
    written TEXT NOT NULL,
    sent_date TEXT NOT NULL,
    delivered_date TEXT,
    decided_by TEXT NOT NULL DEFAULT '',
    delegation_reference TEXT NOT NULL DEFAULT '',
    revokes_reference TEXT NOT NULL DEFAULT '',
    pcc_position TEXT NOT NULL DEFAULT '',
    delegate_is_adjudicator TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS site_security_records (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    kind TEXT NOT NULL,
    subject TEXT NOT NULL,
    event_date TEXT NOT NULL,
    description TEXT NOT NULL,
    purpose TEXT NOT NULL DEFAULT '',
    decision TEXT,
    decision_date TEXT,
    check_date TEXT,
    training_date TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS handover_documents (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    kind TEXT NOT NULL,
    kind_other TEXT NOT NULL DEFAULT '',
    due_date TEXT NOT NULL,
    withholding_amount TEXT NOT NULL,
    currency TEXT NOT NULL,
    supplied_date TEXT,
    approved_date TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS daywork_instructions (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    instruction_date TEXT NOT NULL,
    description TEXT NOT NULL,
    currency TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS daywork_forms (
    id INTEGER PRIMARY KEY,
    instruction_id INTEGER NOT NULL REFERENCES daywork_instructions(id),
    reference TEXT NOT NULL,
    work_date TEXT NOT NULL,
    amount TEXT NOT NULL,
    percentage TEXT,
    signed_date TEXT,
    signer TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS daywork_form_lines (
    id INTEGER PRIMARY KEY,
    form_id INTEGER NOT NULL REFERENCES daywork_forms(id),
    category TEXT NOT NULL DEFAULT '',
    resource TEXT NOT NULL,
    unit TEXT NOT NULL,
    quantity TEXT NOT NULL,
    rate TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS defect_checks (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    kind TEXT NOT NULL,
    check_date TEXT NOT NULL,
    work_description TEXT NOT NULL,
    outcome TEXT,
    outcome_date TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS temporary_works (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    kind TEXT NOT NULL,
    submitted_date TEXT NOT NULL,
    description TEXT NOT NULL,
    third_party TEXT NOT NULL,
    decision TEXT,
    decision_date TEXT,
    third_party_date TEXT,
    due_date TEXT,
    revision TEXT,
    blocked_items TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS defect_tests (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    instruction_date TEXT NOT NULL,
    work_description TEXT NOT NULL,
    currency TEXT NOT NULL,
    result TEXT,
    result_date TEXT,
    test_cost TEXT,
    samples_cost TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS ordered_delays (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    instruction_date TEXT NOT NULL,
    scope TEXT NOT NULL,
    activity TEXT NOT NULL,
    delayed_from TEXT NOT NULL,
    resume_date TEXT,
    resume_reference TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS site_findings (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    discovery_date TEXT NOT NULL,
    kind TEXT NOT NULL,
    description TEXT NOT NULL,
    fenced TEXT NOT NULL,
    notification_date TEXT,
    instruction_date TEXT,
    instruction_reference TEXT,
    custody_date TEXT,
    custody_reference TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS disputes (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    pm_decision_reference TEXT NOT NULL,
    pm_decision_notified_date TEXT NOT NULL,
    ground TEXT NOT NULL,
    description TEXT NOT NULL,
    referral_date TEXT,
    decision_date TEXT,
    outcome TEXT,
    summary TEXT,
    arbitration_party TEXT,
    arbitration_date TEXT,
    arbitration_institution TEXT,
    cost_hours TEXT,
    cost_hourly_rate TEXT,
    cost_expenses TEXT,
    cost_currency TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS other_contractors (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    kind TEXT NOT NULL,
    party TEXT NOT NULL,
    source TEXT NOT NULL,
    schedule_start TEXT NOT NULL,
    schedule_end TEXT NOT NULL,
    original_start TEXT NOT NULL,
    original_end TEXT NOT NULL,
    prev_start TEXT,
    prev_end TEXT,
    modification_notified TEXT,
    modifications INTEGER NOT NULL DEFAULT 0,
    facilities TEXT NOT NULL,
    started_date TEXT,
    finished_date TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS site_data (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    source TEXT NOT NULL,
    source_name TEXT,
    title TEXT NOT NULL,
    received_date TEXT NOT NULL,
    description TEXT NOT NULL,
    examined_date TEXT,
    examined_by TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS stakeholder_requests (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    kind TEXT NOT NULL,
    requester TEXT NOT NULL,
    stakeholder TEXT NOT NULL,
    party TEXT NOT NULL,
    requested_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    description TEXT NOT NULL,
    fulfilled_date TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS suppliers (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    kind TEXT NOT NULL,
    supplier TEXT NOT NULL,
    identified_date TEXT NOT NULL,
    description TEXT NOT NULL,
    remedy_required_date TEXT,
    remedied_date TEXT,
    substituted_date TEXT,
    substitute_supplier TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS code_of_conduct_records (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    kind TEXT NOT NULL,
    subject TEXT NOT NULL,
    language TEXT NOT NULL,
    event_date TEXT NOT NULL,
    description TEXT NOT NULL,
    signed_date TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS commissions (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    kind TEXT NOT NULL,
    stage TEXT NOT NULL,
    agent_name TEXT NOT NULL,
    agent_address TEXT NOT NULL,
    amount TEXT NOT NULL,
    currency TEXT NOT NULL,
    purpose TEXT NOT NULL,
    payment_state TEXT NOT NULL,
    paid_date TEXT,
    disclosed_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS signage (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    poster_kind TEXT NOT NULL,
    poster_name TEXT NOT NULL,
    signage_kind TEXT NOT NULL,
    other_kind_name TEXT,
    location_kind TEXT NOT NULL,
    location TEXT NOT NULL,
    basis TEXT NOT NULL,
    basis_reference TEXT,
    posted_date TEXT NOT NULL,
    removed_date TEXT,
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS contract_documents (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    kind TEXT NOT NULL,
    title TEXT NOT NULL,
    document_date TEXT NOT NULL,
    pcc_listing_reference TEXT,
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS termination_payments (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    basis TEXT NOT NULL,
    termination_date TEXT NOT NULL,
    certificate_date TEXT NOT NULL,
    currency TEXT NOT NULL,
    work_done TEXT NOT NULL,
    materials_ordered TEXT NOT NULL,
    advance_received TEXT NOT NULL,
    work_not_completed TEXT,
    pcc_percent TEXT,
    removal_cost TEXT,
    repatriation_cost TEXT,
    protection_cost TEXT,
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS loan_suspensions (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    facility_kind TEXT NOT NULL,
    bank_notice_reference TEXT NOT NULL,
    employer_received_date TEXT NOT NULL,
    notified_date TEXT,
    payment_period_start TEXT,
    sums_amount TEXT,
    sums_currency TEXT,
    sums_received TEXT,
    sums_received_date TEXT,
    notice_date TEXT,
    description TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS tax_adjustments (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    levy_kind TEXT NOT NULL,
    change_date TEXT NOT NULL,
    bid_submission_date TEXT NOT NULL,
    last_completion_certificate_date TEXT,
    amount_change TEXT NOT NULL,
    currency TEXT NOT NULL,
    already_reflected TEXT NOT NULL,
    price_adjustment_result TEXT NOT NULL,
    description TEXT NOT NULL,
    adjusted_date TEXT,
    adjustment_reference TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
"""

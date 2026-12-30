"""Contracts, claims, subcontractors, payments and securities.

Decimals are stored as TEXT so no binary floating point ever touches
money or quantities.
"""

CORE_SCHEMA = """
CREATE TABLE IF NOT EXISTS contracts (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    owner TEXT NOT NULL DEFAULT '',
    consultant TEXT NOT NULL DEFAULT '',
    project TEXT NOT NULL DEFAULT '',
    currency TEXT NOT NULL,
    country TEXT NOT NULL,
    rule_set TEXT NOT NULL,
    contract_amount TEXT NOT NULL,
    retention_pct TEXT NOT NULL,
    retention_release_mode TEXT NOT NULL,
    advance_kind TEXT NOT NULL,
    advance_value TEXT,
    advance_recovery_method TEXT NOT NULL,
    advance_recovery_value TEXT,
    ld_rate_kind TEXT NOT NULL,
    ld_rate_value TEXT,
    ld_cap_kind TEXT NOT NULL,
    ld_cap_value TEXT,
    ld_cap_basis TEXT NOT NULL,
    bonus_rate_kind TEXT,
    bonus_rate_value TEXT,
    bonus_cap_kind TEXT,
    bonus_cap_value TEXT,
    bonus_cap_basis TEXT,
    completion_date TEXT NOT NULL DEFAULT '',
    rounding_rule TEXT NOT NULL,
    contract_number TEXT NOT NULL DEFAULT '',
    contractor TEXT NOT NULL DEFAULT '',
    contractor_address TEXT NOT NULL DEFAULT '',
    payee TEXT NOT NULL DEFAULT '',
    contact TEXT NOT NULL DEFAULT '',
    defects_liability_months TEXT,
    defects_liability_days TEXT,
    payment_due_days TEXT,
    rerate_mode TEXT NOT NULL DEFAULT '',
    rerate_qty_threshold_pct TEXT,
    rerate_value_threshold_pct TEXT,
    next_claim_number INTEGER NOT NULL DEFAULT 1,
    engineer TEXT NOT NULL DEFAULT '',
    fiscal_year_start_month INTEGER,
    price_adjustment_basis TEXT NOT NULL DEFAULT '',
    price_fixed_a TEXT,
    price_inputs_json TEXT NOT NULL DEFAULT '[]',
    price_retention_base TEXT NOT NULL DEFAULT '',
    interest_enabled TEXT NOT NULL DEFAULT '',
    interest_rate_pct TEXT,
    interest_day_count TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS variations (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    number TEXT NOT NULL,
    title TEXT NOT NULL DEFAULT '',
    approved INTEGER NOT NULL DEFAULT 0,
    approval_date TEXT NOT NULL DEFAULT '',
    approval_ref TEXT NOT NULL DEFAULT '',
    instruction_date TEXT NOT NULL DEFAULT '',
    applied INTEGER NOT NULL DEFAULT 0,
    value TEXT NOT NULL DEFAULT '0',
    withdrawn INTEGER NOT NULL DEFAULT 0,
    withdrawn_reason TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(contract_id, number)
);
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    code TEXT NOT NULL,
    description TEXT NOT NULL,
    unit TEXT NOT NULL,
    boq_qty TEXT NOT NULL,
    rate TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'boq',
    variation_id INTEGER REFERENCES variations(id),
    orig_boq_qty TEXT,
    orig_rate TEXT,
    UNIQUE(contract_id, code)
);
CREATE TABLE IF NOT EXISTS variation_lines (
    id INTEGER PRIMARY KEY,
    variation_id INTEGER NOT NULL REFERENCES variations(id),
    code TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    unit TEXT NOT NULL DEFAULT '',
    qty_delta TEXT NOT NULL,
    rate TEXT,
    prev_boq_qty TEXT,
    prev_rate TEXT,
    rate_change_scope TEXT NOT NULL DEFAULT '',
    certified_qty_before TEXT
);
CREATE TABLE IF NOT EXISTS claims (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    number INTEGER NOT NULL,
    period_from TEXT NOT NULL,
    period_to TEXT NOT NULL,
    is_final INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'draft',
    delay_days_cumulative TEXT NOT NULL DEFAULT '0',
    retention_release_manual TEXT NOT NULL DEFAULT '0',
    advance_recovery_manual TEXT NOT NULL DEFAULT '0',
    snapshot_json TEXT,
    certified_snapshot_json TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    certified_at TEXT,
    version INTEGER NOT NULL DEFAULT 1,
    supersedes_id INTEGER REFERENCES claims(id),
    submitted_at TEXT,
    completion_certificate_date TEXT NOT NULL DEFAULT '',
    delay_days_reason TEXT NOT NULL DEFAULT '',
    acceleration_days_paid TEXT,
    certificate_date TEXT NOT NULL DEFAULT '',
    prepared_by TEXT NOT NULL DEFAULT '',
    consultant_name TEXT NOT NULL DEFAULT '',
    submitted_date TEXT NOT NULL DEFAULT '',
    returned_date TEXT NOT NULL DEFAULT '',
    return_reason TEXT NOT NULL DEFAULT '',
    correction_reason TEXT NOT NULL DEFAULT '',
    price_adjustment_manual TEXT NOT NULL DEFAULT '0',
    price_adjustment_reason TEXT NOT NULL DEFAULT '',
    rework_of_id INTEGER REFERENCES claims(id),
    UNIQUE(contract_id, number, version)
);
CREATE TABLE IF NOT EXISTS claim_lines (
    id INTEGER PRIMARY KEY,
    claim_id INTEGER NOT NULL REFERENCES claims(id),
    item_id INTEGER NOT NULL REFERENCES items(id),
    cum_qty TEXT NOT NULL,
    UNIQUE(claim_id, item_id)
);
CREATE TABLE IF NOT EXISTS deductions (
    id INTEGER PRIMARY KEY,
    claim_id INTEGER NOT NULL REFERENCES claims(id),
    item_id INTEGER REFERENCES items(id),
    qty_deducted TEXT NOT NULL DEFAULT '0',
    amount_deducted TEXT NOT NULL DEFAULT '0',
    reason TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS withholdings (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    claim_id INTEGER NOT NULL REFERENCES claims(id),
    claim_number INTEGER NOT NULL,
    amount TEXT NOT NULL,
    obligation_kind TEXT NOT NULL,
    obligation_name TEXT NOT NULL DEFAULT '',
    reason TEXT NOT NULL,
    release_condition TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'held',
    released_claim_id INTEGER REFERENCES claims(id),
    released_claim_number INTEGER,
    release_note TEXT NOT NULL DEFAULT '',
    release_date TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS measurement_sheets (
    id INTEGER PRIMARY KEY,
    claim_id INTEGER NOT NULL REFERENCES claims(id),
    item_id INTEGER NOT NULL REFERENCES items(id),
    location TEXT NOT NULL DEFAULT '',
    dimensions TEXT NOT NULL DEFAULT '',
    count TEXT NOT NULL DEFAULT '',
    quantity TEXT NOT NULL,
    measured_on TEXT NOT NULL DEFAULT '',
    measured_by TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS audit_trail (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER REFERENCES contracts(id),
    action TEXT NOT NULL,
    details TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS imported_files (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    kind TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    filename TEXT NOT NULL,
    claim_id INTEGER REFERENCES claims(id),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(contract_id, kind, sha256)
);
CREATE TABLE IF NOT EXISTS import_previews (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    filename TEXT NOT NULL,
    rows_json TEXT NOT NULL,
    errors_json TEXT NOT NULL,
    sha256 TEXT NOT NULL DEFAULT '',
    delimiter TEXT,
    encoding TEXT NOT NULL DEFAULT 'utf-8',
    consumed INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS claim_events (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    number TEXT NOT NULL,
    title_ar TEXT NOT NULL DEFAULT '',
    title_en TEXT NOT NULL DEFAULT '',
    cause TEXT NOT NULL DEFAULT '',
    event_start TEXT NOT NULL,
    event_end TEXT NOT NULL DEFAULT '',
    notice_date TEXT NOT NULL DEFAULT '',
    notice_reference TEXT NOT NULL DEFAULT '',
    notice_window_days INTEGER,
    eot_days_claimed INTEGER,
    eot_days_granted INTEGER,
    status TEXT NOT NULL DEFAULT 'submitted',
    decision TEXT NOT NULL DEFAULT '',
    decision_date TEXT NOT NULL DEFAULT '',
    decision_reference TEXT NOT NULL DEFAULT '',
    certified_amount TEXT,
    certified_in_claim TEXT NOT NULL DEFAULT '',
    history TEXT NOT NULL DEFAULT '',
    UNIQUE(contract_id, number)
);
CREATE TABLE IF NOT EXISTS prolongation_lines (
    id INTEGER PRIMARY KEY,
    claim_event_id INTEGER NOT NULL REFERENCES claim_events(id),
    description_ar TEXT NOT NULL DEFAULT '',
    description_en TEXT NOT NULL DEFAULT '',
    quantity TEXT NOT NULL,
    rate TEXT NOT NULL,
    assessed_quantity TEXT NOT NULL,
    assessed_rate TEXT NOT NULL,
    assessed_basis TEXT NOT NULL DEFAULT '',
    evidence_reference TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS subcontracts (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    code TEXT NOT NULL, name_ar TEXT NOT NULL, name_en TEXT NOT NULL,
    scope_ar TEXT NOT NULL, scope_en TEXT NOT NULL,
    currency TEXT NOT NULL, due_rule TEXT NOT NULL, due_days TEXT NOT NULL,
    retention_pct TEXT NOT NULL, retention_release TEXT NOT NULL,
    advance_amount TEXT NOT NULL, advance_recovery_pct TEXT NOT NULL,
    rounding_rule TEXT NOT NULL, interest_basis TEXT NOT NULL,
    delay_damages TEXT NOT NULL, tax_withholding TEXT NOT NULL,
    stated_price TEXT NOT NULL, completion_date TEXT NOT NULL,
    defects_end_date TEXT NOT NULL, negative_net_rule TEXT NOT NULL,
    tax_pct TEXT NOT NULL DEFAULT '0',
    delay_damages_amount TEXT NOT NULL DEFAULT '0',
    next_claim_number INTEGER NOT NULL DEFAULT 1,
    UNIQUE(contract_id, code)
);
CREATE TABLE IF NOT EXISTS sub_items (
    id INTEGER PRIMARY KEY,
    subcontract_id INTEGER NOT NULL REFERENCES subcontracts(id),
    code TEXT NOT NULL, description_ar TEXT NOT NULL,
    description_en TEXT NOT NULL, unit TEXT NOT NULL,
    contract_qty TEXT NOT NULL, rate TEXT NOT NULL,
    main_item_code TEXT NOT NULL DEFAULT '',
    UNIQUE(subcontract_id, code)
);
CREATE TABLE IF NOT EXISTS sub_claims (
    id INTEGER PRIMARY KEY,
    subcontract_id INTEGER NOT NULL REFERENCES subcontracts(id),
    number INTEGER NOT NULL, version INTEGER NOT NULL DEFAULT 1,
    supersedes_id INTEGER REFERENCES sub_claims(id),
    period_from TEXT NOT NULL, period_to TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'draft',
    certified_date TEXT NOT NULL DEFAULT '',
    main_received_date TEXT NOT NULL DEFAULT '',
    certifier TEXT NOT NULL DEFAULT '',
    correction_reason TEXT NOT NULL DEFAULT '',
    delay_damages_amount TEXT NOT NULL DEFAULT '0',
    legacy_delay_damages_amount TEXT NOT NULL DEFAULT '',
    over_allocation_reason TEXT NOT NULL DEFAULT '',
    snapshot_json TEXT,
    UNIQUE(subcontract_id, number, version)
);
CREATE TABLE IF NOT EXISTS sub_claim_lines (
    id INTEGER PRIMARY KEY,
    sub_claim_id INTEGER NOT NULL REFERENCES sub_claims(id),
    sub_item_id INTEGER NOT NULL REFERENCES sub_items(id),
    measured_qty TEXT NOT NULL, sheet_ref TEXT NOT NULL DEFAULT '',
    UNIQUE(sub_claim_id, sub_item_id)
);
CREATE TABLE IF NOT EXISTS sub_deductions (
    id INTEGER PRIMARY KEY,
    sub_claim_id INTEGER NOT NULL REFERENCES sub_claims(id),
    kind TEXT NOT NULL, item_code TEXT NOT NULL DEFAULT '',
    qty TEXT NOT NULL DEFAULT '0', amount TEXT NOT NULL,
    reason TEXT NOT NULL, notice_date TEXT NOT NULL,
    remedial_action TEXT NOT NULL, reference TEXT NOT NULL,
    UNIQUE(sub_claim_id, reference)
);
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL, date_paid TEXT NOT NULL,
    amount TEXT NOT NULL, reversed INTEGER NOT NULL DEFAULT 0,
    reverse_reason TEXT NOT NULL DEFAULT '',
    reversed_on TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS payment_allocations (
    id INTEGER PRIMARY KEY,
    payment_id INTEGER NOT NULL REFERENCES payments(id),
    claim_id INTEGER NOT NULL REFERENCES claims(id),
    amount TEXT NOT NULL,
    UNIQUE(payment_id, claim_id)
);
CREATE TABLE IF NOT EXISTS sub_payments (
    id INTEGER PRIMARY KEY,
    sub_claim_id INTEGER NOT NULL REFERENCES sub_claims(id),
    amount TEXT NOT NULL, paid_date TEXT NOT NULL,
    reference TEXT NOT NULL, reversed INTEGER NOT NULL DEFAULT 0,
    reverse_reason TEXT NOT NULL DEFAULT '',
    reversed_on TEXT NOT NULL DEFAULT '',
    replaces_payment_id INTEGER REFERENCES sub_payments(id)
);
CREATE TABLE IF NOT EXISTS final_checklist_items (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    item_key TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',
    evidence_ref TEXT NOT NULL DEFAULT '',
    recorded_date TEXT NOT NULL DEFAULT '',
    reason TEXT NOT NULL DEFAULT '',
    pm_response_kind TEXT NOT NULL DEFAULT '',
    pm_response_date TEXT NOT NULL DEFAULT '',
    history TEXT NOT NULL DEFAULT '',
    UNIQUE(contract_id, item_key)
);
CREATE TABLE IF NOT EXISTS advance_instalments (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    amount TEXT NOT NULL,
    instalment_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'recorded',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS advance_guarantees (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    bank TEXT NOT NULL,
    amount TEXT NOT NULL,
    issue_date TEXT NOT NULL,
    expiry_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'recorded',
    history TEXT NOT NULL DEFAULT '',
    claim_deadline TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS defect_notices (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    number TEXT NOT NULL,
    description TEXT NOT NULL,
    notice_date TEXT NOT NULL,
    repair_deadline TEXT NOT NULL,
    notice_reference TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'notified',
    repaired_date TEXT NOT NULL DEFAULT '',
    pm_certified_date TEXT NOT NULL DEFAULT '',
    pm_certificate_reference TEXT NOT NULL DEFAULT '',
    assessed_cost TEXT NOT NULL DEFAULT '',
    assessed_cost_reason TEXT NOT NULL DEFAULT '',
    assessed_cost_date TEXT NOT NULL DEFAULT '',
    history TEXT NOT NULL DEFAULT '',
    kind TEXT NOT NULL DEFAULT 'defect_notice',
    location TEXT NOT NULL DEFAULT '',
    responsible_party TEXT NOT NULL DEFAULT '',
    ready_date TEXT NOT NULL DEFAULT '',
    reinspection_date TEXT NOT NULL DEFAULT '',
    reinspector TEXT NOT NULL DEFAULT '',
    reinspection_count INTEGER NOT NULL DEFAULT 0,
    UNIQUE(contract_id, number)
);
CREATE TABLE IF NOT EXISTS completion_extensions (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    decision_date TEXT NOT NULL,
    cause_kind TEXT NOT NULL,
    previous_intended_date TEXT NOT NULL,
    new_intended_date TEXT NOT NULL,
    reason TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT '',
    delay_event_number TEXT NOT NULL DEFAULT '',
    days_claimed INTEGER,
    days_assessed INTEGER,
    days_granted INTEGER,
    UNIQUE(contract_id, reference)
);
CREATE TABLE IF NOT EXISTS cash_flow_forecasts (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    forecast_date TEXT NOT NULL,
    currency TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS insurance_policies (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    event_kind TEXT NOT NULL,
    other_event TEXT NOT NULL DEFAULT '',
    insurer TEXT NOT NULL,
    joint_names TEXT NOT NULL,
    amount TEXT NOT NULL,
    deductible TEXT NOT NULL,
    currency TEXT NOT NULL,
    cover_from TEXT NOT NULL,
    cover_to TEXT NOT NULL,
    delivered_date TEXT NOT NULL,
    approval_date TEXT NOT NULL DEFAULT '',
    start_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS cost_positions (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    as_of_date TEXT NOT NULL,
    currency TEXT NOT NULL,
    actual_cost TEXT NOT NULL,
    cost_to_complete TEXT NOT NULL,
    commitments_subcontract TEXT NOT NULL,
    commitments_purchase TEXT NOT NULL,
    commitments_other TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS cash_flow_forecast_lines (
    id INTEGER PRIMARY KEY,
    forecast_id INTEGER NOT NULL REFERENCES cash_flow_forecasts(id),
    month TEXT NOT NULL,
    amount TEXT NOT NULL,
    UNIQUE(forecast_id, month)
);
CREATE TABLE IF NOT EXISTS securities (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    kind TEXT NOT NULL,
    form_kind TEXT NOT NULL,
    issuer TEXT NOT NULL,
    amount TEXT NOT NULL,
    currency TEXT NOT NULL,
    issue_date TEXT NOT NULL,
    expiry_date TEXT NOT NULL,
    provided_date TEXT NOT NULL,
    loa_deadline_date TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT '',
    claim_deadline TEXT NOT NULL DEFAULT '',
    UNIQUE(contract_id, reference)
);
"""

"""Site diary, materials, purchasing and monthly claim records.

Decimals are stored as TEXT so no binary floating point ever touches
money or quantities.
"""

CUSTOMER_SCHEMA = """CREATE TABLE IF NOT EXISTS site_diary_entries (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    diary_date TEXT NOT NULL,
    weather TEXT NOT NULL,
    stopped_hours TEXT NOT NULL,
    work_done TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT '',
    UNIQUE(contract_id, diary_date)
);
CREATE TABLE IF NOT EXISTS site_diary_resources (
    id INTEGER PRIMARY KEY,
    entry_id INTEGER NOT NULL REFERENCES site_diary_entries(id),
    kind TEXT NOT NULL,
    name TEXT NOT NULL,
    count INTEGER NOT NULL,
    hours_each TEXT NOT NULL,
    idle_hours TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS site_diary_measurement_links (
    id INTEGER PRIMARY KEY,
    entry_id INTEGER NOT NULL REFERENCES site_diary_entries(id),
    measurement_sheet_id INTEGER NOT NULL REFERENCES measurement_sheets(id),
    UNIQUE(entry_id, measurement_sheet_id)
);
CREATE TABLE IF NOT EXISTS site_diary_delay_links (
    id INTEGER PRIMARY KEY,
    entry_id INTEGER NOT NULL REFERENCES site_diary_entries(id),
    claim_event_id INTEGER REFERENCES claim_events(id),
    ordered_delay_id INTEGER REFERENCES ordered_delays(id),
    CHECK ((claim_event_id IS NULL) != (ordered_delay_id IS NULL)),
    UNIQUE(entry_id, claim_event_id),
    UNIQUE(entry_id, ordered_delay_id)
);
CREATE TABLE IF NOT EXISTS materials_on_site (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    name TEXT NOT NULL,
    boq_code TEXT NOT NULL,
    unit TEXT NOT NULL,
    delivered_qty TEXT NOT NULL,
    installed_qty TEXT NOT NULL,
    unit_value TEXT NOT NULL,
    contract_pct TEXT NOT NULL,
    recorded_on TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS purchase_orders (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    supplier TEXT NOT NULL,
    ordered_on TEXT NOT NULL,
    payment_terms_days INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS purchase_order_lines (
    id INTEGER PRIMARY KEY,
    po_id INTEGER NOT NULL REFERENCES purchase_orders(id),
    description TEXT NOT NULL,
    unit TEXT NOT NULL,
    qty_ordered TEXT NOT NULL,
    unit_price TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS delivery_notes (
    id INTEGER PRIMARY KEY,
    po_id INTEGER NOT NULL REFERENCES purchase_orders(id),
    reference TEXT NOT NULL,
    delivered_on TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS delivery_lines (
    id INTEGER PRIMARY KEY,
    delivery_id INTEGER NOT NULL REFERENCES delivery_notes(id),
    po_line_id INTEGER NOT NULL REFERENCES purchase_order_lines(id),
    qty_received TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS supplier_invoices (
    id INTEGER PRIMARY KEY,
    po_id INTEGER NOT NULL REFERENCES purchase_orders(id),
    reference TEXT NOT NULL,
    invoiced_on TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS invoice_lines (
    id INTEGER PRIMARY KEY,
    invoice_id INTEGER NOT NULL REFERENCES supplier_invoices(id),
    po_line_id INTEGER NOT NULL REFERENCES purchase_order_lines(id),
    qty_invoiced TEXT NOT NULL,
    unit_price TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS measure_book (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    item_code TEXT NOT NULL,
    kind TEXT NOT NULL,
    location TEXT NOT NULL,
    sketch_ref TEXT NOT NULL,
    measured_on TEXT NOT NULL,
    measured_by TEXT NOT NULL,
    length TEXT NOT NULL,
    width TEXT NOT NULL,
    depth TEXT NOT NULL,
    count TEXT NOT NULL,
    quantity TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS plant_hire (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    plant_name TEXT NOT NULL,
    hirer TEXT NOT NULL,
    on_hire TEXT NOT NULL,
    off_hire TEXT NOT NULL DEFAULT '',
    as_of TEXT NOT NULL,
    idle_days TEXT NOT NULL,
    daily_rate TEXT NOT NULL,
    idle_daily_rate TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS qc_tests (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    material TEXT NOT NULL,
    boq_code TEXT NOT NULL,
    location TEXT NOT NULL,
    sample_date TEXT NOT NULL,
    test_date TEXT NOT NULL DEFAULT '',
    required_value TEXT NOT NULL,
    unit TEXT NOT NULL,
    comparison TEXT NOT NULL,
    measured_value TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS wastage_records (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    material TEXT NOT NULL,
    boq_code TEXT NOT NULL,
    unit TEXT NOT NULL,
    period_from TEXT NOT NULL,
    period_to TEXT NOT NULL,
    theoretical_qty TEXT NOT NULL,
    actual_qty TEXT NOT NULL,
    allowance_pct TEXT NOT NULL,
    unit_price TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS preliminaries (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    description TEXT NOT NULL,
    kind TEXT NOT NULL,
    amount TEXT NOT NULL,
    total_days INTEGER,
    elapsed_days INTEGER,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS cost_codes (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    code TEXT NOT NULL,
    description TEXT NOT NULL,
    budget TEXT NOT NULL,
    actual TEXT NOT NULL,
    committed TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS ld_forecasts (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    forecast_date TEXT NOT NULL,
    basis TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS earned_value_months (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    month TEXT NOT NULL,
    pv TEXT NOT NULL,
    ev TEXT NOT NULL,
    ac TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS tender_bids (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    package TEXT NOT NULL,
    bidder TEXT NOT NULL,
    bid_amount TEXT NOT NULL,
    currency TEXT NOT NULL,
    compliance TEXT NOT NULL,
    validity_date TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    awarded TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS insurance_claims (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    policy_reference TEXT NOT NULL,
    incident_date TEXT NOT NULL,
    notified_date TEXT NOT NULL,
    description TEXT NOT NULL,
    claimed_amount TEXT NOT NULL,
    recovered_amount TEXT NOT NULL DEFAULT '0',
    currency TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS retention_forecast (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    label TEXT NOT NULL,
    expected_date TEXT NOT NULL,
    amount TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS claim_calendar_months (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    month TEXT NOT NULL,
    period_end TEXT NOT NULL,
    submission_days INTEGER NOT NULL,
    certification_days INTEGER NOT NULL,
    payment_days INTEGER NOT NULL,
    actual_submitted TEXT,
    actual_certified TEXT,
    actual_paid TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS advance_forecast (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    label TEXT NOT NULL,
    expected_date TEXT NOT NULL,
    expected_gross TEXT NOT NULL,
    manual_recovery TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS transmittals (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    subject TEXT NOT NULL,
    recipient TEXT NOT NULL,
    sent_date TEXT NOT NULL,
    ack_days INTEGER NOT NULL,
    ack_date TEXT NOT NULL DEFAULT '',
    ack_by TEXT NOT NULL DEFAULT '',
    notes TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS monthly_progress (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    month TEXT NOT NULL,
    planned_percent TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS rate_variances (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    boq_code TEXT NOT NULL,
    actual_unit_cost TEXT NOT NULL,
    as_of TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS procurement_items (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    item TEXT NOT NULL,
    supplier TEXT NOT NULL,
    required_on_site TEXT NOT NULL,
    lead_weeks INTEGER NOT NULL,
    order_date TEXT,
    delivered_on TEXT,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
"""

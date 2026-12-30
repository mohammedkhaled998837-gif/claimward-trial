"""Worker welfare, environmental and social compliance records.

Decimals are stored as TEXT so no binary floating point ever touches
money or quantities.
"""

ES_SCHEMA = """CREATE TABLE IF NOT EXISTS worker_accommodations (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    accommodation TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    expats_housed INTEGER NOT NULL,
    locals_housed INTEGER NOT NULL,
    inspection_state TEXT NOT NULL,
    last_inspection_date TEXT NOT NULL DEFAULT '',
    inspection_highlights TEXT NOT NULL DEFAULT '',
    actions_state TEXT NOT NULL,
    actions_taken TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS health_services (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    provider TEXT NOT NULL,
    clinic_location TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    treatments INTEGER NOT NULL,
    diagnoses INTEGER NOT NULL,
    info_state TEXT NOT NULL,
    info_training TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS gender_metric (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    workforce_group TEXT NOT NULL,
    total_workers INTEGER NOT NULL,
    female_workers INTEGER NOT NULL,
    issues_state TEXT NOT NULL,
    issues_text TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS induction_training (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    new_workers INTEGER NOT NULL,
    receiving_workers INTEGER NOT NULL,
    training_state TEXT NOT NULL,
    training_dates TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS toolbox_talks (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    talks INTEGER NOT NULL,
    workers_trained INTEGER NOT NULL,
    talks_state TEXT NOT NULL,
    talk_dates TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS sensitization_training (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    topic TEXT NOT NULL,
    events INTEGER NOT NULL,
    event_dates TEXT NOT NULL DEFAULT '',
    workers_in_period INTEGER NOT NULL,
    workers_in_past INTEGER NOT NULL,
    training_state TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS sea_sh_prevention_training (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    prevention_events INTEGER NOT NULL,
    event_dates TEXT NOT NULL DEFAULT '',
    workers_in_period INTEGER NOT NULL,
    workers_in_past INTEGER NOT NULL,
    training_state TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS environmentalist (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    environmentalist TEXT NOT NULL,
    days_worked INTEGER NOT NULL,
    areas_inspected TEXT NOT NULL,
    highlights TEXT NOT NULL,
    reports_state TEXT NOT NULL,
    reports TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS sociologist (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    sociologist TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    days_worked INTEGER NOT NULL,
    partial_inspections INTEGER NOT NULL,
    full_inspections INTEGER NOT NULL,
    inspection_areas TEXT NOT NULL DEFAULT '',
    highlights TEXT NOT NULL DEFAULT '',
    reports_state TEXT NOT NULL,
    reports TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS community_liaison (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    liaison_persons TEXT NOT NULL,
    days_worked INTEGER NOT NULL,
    center_hours INTEGER NOT NULL,
    people_met INTEGER NOT NULL,
    highlights TEXT NOT NULL,
    reports_state TEXT NOT NULL,
    reports TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS grievances_metric (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    category TEXT NOT NULL,
    allegation_state TEXT NOT NULL,
    date_received TEXT NOT NULL,
    complainant_age INTEGER NOT NULL,
    complainant_sex TEXT NOT NULL,
    how_received TEXT NOT NULL,
    referred_to TEXT NOT NULL,
    resolution_state TEXT NOT NULL,
    resolution TEXT NOT NULL DEFAULT '',
    resolution_date TEXT NOT NULL DEFAULT '',
    reported_to_complainant_date TEXT NOT NULL DEFAULT '',
    follow_up_state TEXT NOT NULL,
    follow_up TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS project_vehicle_incidents (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    incident_date TEXT NOT NULL,
    vehicle_equipment TEXT NOT NULL,
    location TEXT NOT NULL,
    damage TEXT NOT NULL,
    cause TEXT NOT NULL,
    follow_up_state TEXT NOT NULL,
    follow_up TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS vehicle_condition (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    environmentalist TEXT NOT NULL,
    overall_condition TEXT NOT NULL,
    repairs_state TEXT NOT NULL,
    repairs_needed TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS non_project_incidents (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    incident_date TEXT NOT NULL,
    vehicle_or_property TEXT NOT NULL,
    location TEXT NOT NULL,
    damage TEXT NOT NULL,
    cause TEXT NOT NULL,
    follow_up_state TEXT NOT NULL,
    follow_up TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS erosion_control (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    location TEXT NOT NULL,
    controls_implemented TEXT NOT NULL,
    water_crossings_status TEXT NOT NULL,
    inspections_results TEXT NOT NULL,
    actions_taken TEXT NOT NULL,
    emergency_repairs_state TEXT NOT NULL,
    emergency_repairs TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS dust_control (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    environmentalist TEXT NOT NULL,
    working_bowsers INTEGER NOT NULL,
    waterings_per_day INTEGER NOT NULL,
    complaints INTEGER NOT NULL,
    warnings_given INTEGER NOT NULL,
    actions_state TEXT NOT NULL,
    actions_taken TEXT NOT NULL DEFAULT '',
    quarry_highlights TEXT NOT NULL,
    covers_percent INTEGER NOT NULL,
    uncovered_state TEXT NOT NULL,
    uncovered_actions TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS extraction_areas (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    area_type TEXT NOT NULL,
    area_name TEXT NOT NULL,
    major_activities TEXT NOT NULL,
    protection_state TEXT NOT NULL,
    protection_highlights TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS spill_cleanups (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    material_spilled TEXT NOT NULL,
    location TEXT NOT NULL,
    amount TEXT NOT NULL,
    actions_taken TEXT NOT NULL,
    material_disposal TEXT NOT NULL,
    contamination TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS blasting (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    blasts_count INTEGER NOT NULL,
    locations TEXT NOT NULL DEFAULT '',
    plan_status TEXT NOT NULL,
    incidents_state TEXT NOT NULL,
    incidents TEXT NOT NULL DEFAULT '',
    cross_reference TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS tree_plantings (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    location TEXT NOT NULL,
    details TEXT NOT NULL,
    kind TEXT NOT NULL,
    species TEXT NOT NULL DEFAULT '',
    trees_planted INTEGER NOT NULL DEFAULT 0,
    mitigation_required TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS water_swamp_protection (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    area TEXT NOT NULL,
    required_mitigation TEXT NOT NULL,
    undertaken_state TEXT NOT NULL,
    undertaken_details TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS cesmp_compliance (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    requirement TEXT NOT NULL,
    compliance_status TEXT NOT NULL,
    compliance_statement TEXT NOT NULL DEFAULT '',
    issues TEXT NOT NULL DEFAULT '',
    actions TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS misprocurement (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    determined_on TEXT NOT NULL,
    representative TEXT NOT NULL,
    representative_of TEXT NOT NULL,
    practice TEXT NOT NULL,
    phase TEXT NOT NULL,
    borrower_action TEXT NOT NULL,
    action_details TEXT NOT NULL DEFAULT '',
    failure_details TEXT NOT NULL DEFAULT '',
    outcome TEXT NOT NULL,
    bank_action TEXT NOT NULL DEFAULT '',
    basis TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS nominated_parties (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    recorded_on TEXT NOT NULL,
    party TEXT NOT NULL,
    party_kind TEXT NOT NULL,
    basis TEXT NOT NULL,
    included_in TEXT NOT NULL DEFAULT '',
    experience_details TEXT NOT NULL DEFAULT '',
    qualification_requirement TEXT NOT NULL DEFAULT '',
    appointment_details TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS seash_compliance (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    requirement TEXT NOT NULL,
    compliance_status TEXT NOT NULL,
    compliance_statement TEXT NOT NULL DEFAULT '',
    issues TEXT NOT NULL DEFAULT '',
    actions TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS bank_audits (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    requested_on TEXT NOT NULL,
    auditor TEXT NOT NULL,
    subject_party TEXT NOT NULL,
    material_kind TEXT NOT NULL,
    relation TEXT NOT NULL,
    access_status TEXT NOT NULL,
    access_details TEXT NOT NULL DEFAULT '',
    refusal_reason TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS practice_classifications (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    classified_on TEXT NOT NULL,
    party TEXT NOT NULL,
    conduct TEXT NOT NULL,
    practice TEXT NOT NULL,
    obstructive_form TEXT NOT NULL DEFAULT '',
    outcome TEXT NOT NULL,
    meets_basis TEXT NOT NULL DEFAULT '',
    not_meet_basis TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);

"""

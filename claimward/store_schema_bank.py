"""Consent, sanctions, declarations and bid records.

Decimals are stored as TEXT so no binary floating point ever touches
money or quantities.
"""

BANK_SCHEMA = """CREATE TABLE IF NOT EXISTS consent_permit_compliance (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    consent_permit TEXT NOT NULL,
    scope TEXT NOT NULL,
    compliance_state TEXT NOT NULL,
    compliance_statement TEXT NOT NULL DEFAULT '',
    issues_actions TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS bank_sanctions (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    declared_on TEXT NOT NULL,
    party_name TEXT NOT NULL,
    party_kind TEXT NOT NULL,
    practice TEXT NOT NULL,
    period_kind TEXT NOT NULL,
    stated_period TEXT NOT NULL DEFAULT '',
    scope TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS sanctioned_participation (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    checked_on TEXT NOT NULL,
    party_name TEXT NOT NULL,
    participation TEXT NOT NULL,
    outcome TEXT NOT NULL,
    bar_details TEXT NOT NULL DEFAULT '',
    clearance_basis TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS waste_management (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    waste_type TEXT NOT NULL,
    quantity_generated_managed TEXT NOT NULL,
    route TEXT NOT NULL,
    amount_taken_offsite TEXT NOT NULL DEFAULT '',
    taken_offsite_by TEXT NOT NULL DEFAULT '',
    onsite_handling TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS hsmp_compliance (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    requirement TEXT NOT NULL,
    compliance_state TEXT NOT NULL,
    statement TEXT NOT NULL DEFAULT '',
    issues_actions TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS seash_declarations (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    subcontractor_name TEXT NOT NULL,
    declaration_date TEXT NOT NULL,
    contract_reference TEXT NOT NULL,
    page_number TEXT NOT NULL,
    declaration_kind TEXT NOT NULL,
    award_evidence TEXT NOT NULL DEFAULT '',
    disqualification_from TEXT NOT NULL DEFAULT '',
    disqualification_to TEXT NOT NULL DEFAULT '',
    employer_name TEXT NOT NULL DEFAULT '',
    project_name TEXT NOT NULL DEFAULT '',
    contract_description TEXT NOT NULL DEFAULT '',
    evidence_summary TEXT NOT NULL DEFAULT '',
    contact_information TEXT NOT NULL DEFAULT '',
    signer_name TEXT NOT NULL,
    signer_title TEXT NOT NULL,
    date_signed TEXT NOT NULL,
    countersignature TEXT NOT NULL,
    countersigner_name TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS unresolved_es_issues (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    reporting_period TEXT NOT NULL,
    issue TEXT NOT NULL,
    cross_reference TEXT NOT NULL,
    issue_kind TEXT NOT NULL,
    other_detail TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS award_rejections (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    recommended_party TEXT NOT NULL,
    determination_date TEXT NOT NULL,
    practice TEXT NOT NULL,
    actor_kind TEXT NOT NULL,
    engagement TEXT NOT NULL,
    outcome TEXT NOT NULL,
    rejection_details TEXT NOT NULL DEFAULT '',
    not_rejected_basis TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS beneficial_ownership (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    bidder TEXT NOT NULL,
    submitted_on TEXT NOT NULL,
    option TEXT NOT NULL,
    owner_identity TEXT NOT NULL DEFAULT '',
    shares_25 TEXT NOT NULL DEFAULT '',
    voting_25 TEXT NOT NULL DEFAULT '',
    board_appoint TEXT NOT NULL DEFAULT '',
    declaration_basis TEXT NOT NULL DEFAULT '',
    unable_explanation TEXT NOT NULL DEFAULT '',
    signer_name TEXT NOT NULL,
    signer_title TEXT NOT NULL,
    date_signed TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);


CREATE TABLE IF NOT EXISTS award_notifications (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    transmitted_on TEXT NOT NULL,
    recipient_bidder TEXT NOT NULL,
    successful_bidder TEXT NOT NULL,
    transmission_method TEXT NOT NULL,
    recipient_standing TEXT NOT NULL,
    unsuccessful_reason TEXT NOT NULL DEFAULT '',
    response_kind TEXT NOT NULL,
    response_on TEXT NOT NULL DEFAULT '',
    response_detail TEXT NOT NULL DEFAULT '',
    no_response_basis TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);


CREATE TABLE IF NOT EXISTS ethics_requirements (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    recorded_on TEXT NOT NULL,
    party TEXT NOT NULL,
    party_kind TEXT NOT NULL,
    phase TEXT NOT NULL,
    standing_kind TEXT NOT NULL,
    statement TEXT NOT NULL DEFAULT '',
    concern_detail TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS bid_validity (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    recorded_on TEXT NOT NULL,
    bidder TEXT NOT NULL,
    valid_until TEXT NOT NULL,
    standing_kind TEXT NOT NULL,
    valid_basis TEXT NOT NULL DEFAULT '',
    rejection_basis TEXT NOT NULL DEFAULT '',
    extension_kind TEXT NOT NULL,
    extension_detail TEXT NOT NULL DEFAULT '',
    extended_until TEXT NOT NULL DEFAULT '',
    security_standing TEXT NOT NULL DEFAULT '',
    security_extended_until TEXT NOT NULL DEFAULT '',
    no_security_basis TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS bid_securities (
    id INTEGER PRIMARY KEY,
    contract_id INTEGER NOT NULL REFERENCES contracts(id),
    reference TEXT NOT NULL,
    furnished_on TEXT NOT NULL,
    bidder TEXT NOT NULL,
    instrument TEXT NOT NULL,
    form_basis TEXT NOT NULL DEFAULT '',
    security_form TEXT NOT NULL DEFAULT '',
    amount TEXT NOT NULL DEFAULT '',
    currency TEXT NOT NULL DEFAULT '',
    issuer TEXT NOT NULL DEFAULT '',
    valid_until TEXT NOT NULL DEFAULT '',
    outcome TEXT NOT NULL,
    held_basis TEXT NOT NULL DEFAULT '',
    returned_on TEXT NOT NULL DEFAULT '',
    return_basis TEXT NOT NULL DEFAULT '',
    forfeit_ground TEXT NOT NULL DEFAULT '',
    forfeit_detail TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'standing',
    history TEXT NOT NULL DEFAULT ''
);

"""

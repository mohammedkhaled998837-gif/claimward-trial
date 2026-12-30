"""Migration steps 1 to 45 for existing database files.

Each step is (version, description, ((table, column, ddl), ...));
``store_migrations`` concatenates the ranges in order.
"""

from __future__ import annotations

MIGRATIONS_001_045 = (
    (
        1,
        "Claim, variation and measurement-sheet columns added after the first release.",
        (
            ("claims", "version", "ALTER TABLE claims ADD COLUMN version INTEGER NOT NULL DEFAULT 1"),
            ("claims", "supersedes_id", "ALTER TABLE claims ADD COLUMN supersedes_id INTEGER REFERENCES claims(id)"),
            ("variation_lines", "prev_boq_qty", "ALTER TABLE variation_lines ADD COLUMN prev_boq_qty TEXT"),
            ("variation_lines", "prev_rate", "ALTER TABLE variation_lines ADD COLUMN prev_rate TEXT"),
            ("variations", "withdrawn", "ALTER TABLE variations ADD COLUMN withdrawn INTEGER NOT NULL DEFAULT 0"),
            (
                "variations",
                "withdrawn_reason",
                "ALTER TABLE variations ADD COLUMN withdrawn_reason TEXT NOT NULL DEFAULT ''",
            ),
            ("claims", "submitted_at", "ALTER TABLE claims ADD COLUMN submitted_at TEXT"),
            (
                "claims",
                "completion_certificate_date",
                "ALTER TABLE claims ADD COLUMN completion_certificate_date TEXT NOT NULL DEFAULT ''",
            ),
            ("claims", "delay_days_reason", "ALTER TABLE claims ADD COLUMN delay_days_reason TEXT NOT NULL DEFAULT ''"),
            ("measurement_sheets", "notes", "ALTER TABLE measurement_sheets ADD COLUMN notes TEXT NOT NULL DEFAULT ''"),
            ("claims", "certificate_date", "ALTER TABLE claims ADD COLUMN certificate_date TEXT NOT NULL DEFAULT ''"),
            ("claims", "prepared_by", "ALTER TABLE claims ADD COLUMN prepared_by TEXT NOT NULL DEFAULT ''"),
            ("claims", "consultant_name", "ALTER TABLE claims ADD COLUMN consultant_name TEXT NOT NULL DEFAULT ''"),
            ("claims", "submitted_date", "ALTER TABLE claims ADD COLUMN submitted_date TEXT NOT NULL DEFAULT ''"),
            ("claims", "returned_date", "ALTER TABLE claims ADD COLUMN returned_date TEXT NOT NULL DEFAULT ''"),
            ("claims", "return_reason", "ALTER TABLE claims ADD COLUMN return_reason TEXT NOT NULL DEFAULT ''"),
            ("claims", "correction_reason", "ALTER TABLE claims ADD COLUMN correction_reason TEXT NOT NULL DEFAULT ''"),
            ("claims", "rework_of_id", "ALTER TABLE claims ADD COLUMN rework_of_id INTEGER REFERENCES claims(id)"),
        ),
    ),
    (
        2,
        "Contract identity and commercial settings columns.",
        (
            (
                "contracts",
                "contract_number",
                "ALTER TABLE contracts ADD COLUMN contract_number TEXT NOT NULL DEFAULT ''",
            ),
            ("contracts", "contractor", "ALTER TABLE contracts ADD COLUMN contractor TEXT NOT NULL DEFAULT ''"),
            (
                "contracts",
                "contractor_address",
                "ALTER TABLE contracts ADD COLUMN contractor_address TEXT NOT NULL DEFAULT ''",
            ),
            ("contracts", "payee", "ALTER TABLE contracts ADD COLUMN payee TEXT NOT NULL DEFAULT ''"),
            ("contracts", "contact", "ALTER TABLE contracts ADD COLUMN contact TEXT NOT NULL DEFAULT ''"),
            ("contracts", "defects_liability_months", "ALTER TABLE contracts ADD COLUMN defects_liability_months TEXT"),
            ("contracts", "payment_due_days", "ALTER TABLE contracts ADD COLUMN payment_due_days TEXT"),
            ("contracts", "rerate_mode", "ALTER TABLE contracts ADD COLUMN rerate_mode TEXT NOT NULL DEFAULT ''"),
            ("contracts", "rerate_qty_threshold_pct", "ALTER TABLE contracts ADD COLUMN rerate_qty_threshold_pct TEXT"),
            (
                "contracts",
                "rerate_value_threshold_pct",
                "ALTER TABLE contracts ADD COLUMN rerate_value_threshold_pct TEXT",
            ),
            (
                "contracts",
                "next_claim_number",
                "ALTER TABLE contracts ADD COLUMN next_claim_number INTEGER NOT NULL DEFAULT 1",
            ),
            ("contracts", "engineer", "ALTER TABLE contracts ADD COLUMN engineer TEXT NOT NULL DEFAULT ''"),
            (
                "contracts",
                "fiscal_year_start_month",
                "ALTER TABLE contracts ADD COLUMN fiscal_year_start_month INTEGER",
            ),
        ),
    ),
    (
        3,
        "Import preview bookkeeping columns.",
        (
            ("import_previews", "sha256", "ALTER TABLE import_previews ADD COLUMN sha256 TEXT NOT NULL DEFAULT ''"),
            ("import_previews", "delimiter", "ALTER TABLE import_previews ADD COLUMN delimiter TEXT"),
            (
                "import_previews",
                "encoding",
                "ALTER TABLE import_previews ADD COLUMN encoding TEXT NOT NULL DEFAULT 'utf-8'",
            ),
            (
                "import_previews",
                "consumed",
                "ALTER TABLE import_previews ADD COLUMN consumed INTEGER NOT NULL DEFAULT 0",
            ),
        ),
    ),
    (
        4,
        "Subcontractor claim and payment columns.",
        (
            (
                "subcontracts",
                "overpayment_rule",
                "ALTER TABLE subcontracts ADD COLUMN overpayment_rule TEXT NOT NULL DEFAULT ''",
            ),
            (
                "sub_deductions",
                "duplicate_confirmed",
                "ALTER TABLE sub_deductions ADD COLUMN duplicate_confirmed INTEGER NOT NULL DEFAULT 0",
            ),
            (
                "sub_deductions",
                "duplicate_note",
                "ALTER TABLE sub_deductions ADD COLUMN duplicate_note TEXT NOT NULL DEFAULT ''",
            ),
            (
                "sub_deductions",
                "withdrawn_reason",
                "ALTER TABLE sub_deductions ADD COLUMN withdrawn_reason TEXT NOT NULL DEFAULT ''",
            ),
            (
                "sub_payments",
                "replaces_payment_id",
                "ALTER TABLE sub_payments ADD COLUMN replaces_payment_id INTEGER REFERENCES sub_payments(id)",
            ),
            ("subcontracts", "tax_pct", "ALTER TABLE subcontracts ADD COLUMN tax_pct TEXT NOT NULL DEFAULT '0'"),
            (
                "subcontracts",
                "delay_damages_amount",
                "ALTER TABLE subcontracts ADD COLUMN delay_damages_amount TEXT NOT NULL DEFAULT '0'",
            ),
            (
                "sub_claims",
                "correction_reason",
                "ALTER TABLE sub_claims ADD COLUMN correction_reason TEXT NOT NULL DEFAULT ''",
            ),
        ),
    ),
    (
        5,
        "Archive, price-adjustment, interest and country settings columns.",
        (
            ("contracts", "archived", "ALTER TABLE contracts ADD COLUMN archived INTEGER NOT NULL DEFAULT 0"),
            ("contracts", "archive_reason", "ALTER TABLE contracts ADD COLUMN archive_reason TEXT NOT NULL DEFAULT ''"),
            (
                "contracts",
                "price_adjustment_basis",
                "ALTER TABLE contracts ADD COLUMN price_adjustment_basis TEXT NOT NULL DEFAULT ''",
            ),
            ("contracts", "price_fixed_a", "ALTER TABLE contracts ADD COLUMN price_fixed_a TEXT"),
            (
                "contracts",
                "price_inputs_json",
                "ALTER TABLE contracts ADD COLUMN price_inputs_json TEXT NOT NULL DEFAULT '[]'",
            ),
            (
                "contracts",
                "price_retention_base",
                "ALTER TABLE contracts ADD COLUMN price_retention_base TEXT NOT NULL DEFAULT ''",
            ),
            (
                "contracts",
                "interest_enabled",
                "ALTER TABLE contracts ADD COLUMN interest_enabled TEXT NOT NULL DEFAULT ''",
            ),
            ("contracts", "interest_rate_pct", "ALTER TABLE contracts ADD COLUMN interest_rate_pct TEXT"),
            (
                "contracts",
                "interest_day_count",
                "ALTER TABLE contracts ADD COLUMN interest_day_count TEXT NOT NULL DEFAULT ''",
            ),
            (
                "claims",
                "price_adjustment_manual",
                "ALTER TABLE claims ADD COLUMN price_adjustment_manual TEXT NOT NULL DEFAULT '0'",
            ),
            (
                "claims",
                "price_adjustment_reason",
                "ALTER TABLE claims ADD COLUMN price_adjustment_reason TEXT NOT NULL DEFAULT ''",
            ),
            ("contracts", "country", "ALTER TABLE contracts ADD COLUMN country TEXT NOT NULL DEFAULT ''"),
        ),
    ),
    (
        6,
        "Withholding lines table (created by the schema script).",
        (),
    ),
    (
        7,
        "Exact defects liability period in PCC days (GCC 38.1); existing whole-months values are preserved untouched.",
        (
            (
                "contracts",
                "defects_liability_days",
                "ALTER TABLE contracts ADD COLUMN defects_liability_days TEXT",
            ),
        ),
    ),
    (
        8,
        "Early-completion bonus settings and paid acceleration days; NULL means not recorded. Also adds defects_liability_days for a v7 database that predates it.",
        (
            (
                "contracts",
                "defects_liability_days",
                "ALTER TABLE contracts ADD COLUMN defects_liability_days TEXT",
            ),
            ("contracts", "bonus_rate_kind", "ALTER TABLE contracts ADD COLUMN bonus_rate_kind TEXT"),
            ("contracts", "bonus_rate_value", "ALTER TABLE contracts ADD COLUMN bonus_rate_value TEXT"),
            ("contracts", "bonus_cap_kind", "ALTER TABLE contracts ADD COLUMN bonus_cap_kind TEXT"),
            ("contracts", "bonus_cap_value", "ALTER TABLE contracts ADD COLUMN bonus_cap_value TEXT"),
            ("contracts", "bonus_cap_basis", "ALTER TABLE contracts ADD COLUMN bonus_cap_basis TEXT"),
            ("claims", "acceleration_days_paid", "ALTER TABLE claims ADD COLUMN acceleration_days_paid TEXT"),
        ),
    ),
    (
        9,
        "Advance instalments table (created by the schema script).",
        (),
    ),
    (
        10,
        "Advance payment guarantees table (created by the schema script).",
        (),
    ),
    (
        11,
        "Performance securities table (created by the schema script).",
        (),
    ),
    (
        12,
        "As-built drawings and O&M manuals register table (GCC 60; created by the schema script).",
        (),
    ),
    (
        13,
        "Dayworks instruction and form tables (created by the schema script).",
        (),
    ),
    (
        14,
        "Insurance policies table (created by the schema script).",
        (),
    ),
    (
        15,
        "Early warning register table (GCC 35; created by the schema script).",
        (),
    ),
    (
        16,
        "Defect-test instructions table (GCC 37.1; created by the schema script).",
        (),
    ),
    (
        17,
        "Program and progress reports register table (GCC 30; created by the schema script).",
        (),
    ),
    (
        18,
        "Management meeting and action register tables (GCC 34; created by the schema script).",
        (),
    ),
    (
        19,
        "Defect check / search register table (GCC 36.1; created by the schema script).",
        (),
    ),
    (
        20,
        "Delays ordered by the Project Manager register table (GCC 33.1; created by the schema script).",
        (),
    ),
    (
        21,
        "Possession of the site register table (GCC 20.1; created by the schema script).",
        (),
    ),
    (
        22,
        "Temporary works / drawings approval register table (GCC 17; created by the schema script).",
        (),
    ),
    (
        23,
        "Archaeological and geological findings register table (GCC 19.1; created by the schema script).",
        (),
    ),
    (
        24,
        "Appointment of the Adjudicator register table (GCC 23; created by the schema script).",
        (),
    ),
    (
        25,
        "Dispute procedure register table (GCC 24; created by the schema script).",
        (),
    ),
    (
        26,
        "Measurement-sheet origin, so a corrected measurement file replaces the imported or carried sheets for the items it names instead of doubling the evidence; existing sheets keep the empty (manual) origin.",
        (
            (
                "measurement_sheets",
                "source",
                "ALTER TABLE measurement_sheets ADD COLUMN source TEXT NOT NULL DEFAULT ''",
            ),
        ),
    ),
    (
        27,
        "Site access, PM instructions & Bank audit register table (GCC 21-22; created by the schema script).",
        (),
    ),
    (
        28,
        "Mobilization approval and C-ESMP review register table (GCC 16.2; created by the schema script).",
        (),
    ),
    (
        29,
        "Other contractors site sharing register table (GCC 8; created by the schema script).",
        (),
    ),
    (
        30,
        "PM decisions, delegation & communications register table (GCC 4.1, 5.1, 6.1; created by the schema script).",
        (),
    ),
    (
        31,
        "Cost of repairs register table (GCC 56.1; created by the schema script).",
        (),
    ),
    (
        32,
        "Security of the site register table (GCC 29.1; created by the schema script).",
        (),
    ),
    (
        33,
        "Stakeholder engagement register table (GCC 26.1; created by the schema script).",
        (),
    ),
    (
        34,
        "Suppliers register table (GCC 27.1-27.4; created by the schema script).",
        (),
    ),
    (
        35,
        "Subcontracting and assignment approval register table (GCC 7.1-7.2; created by the schema script).",
        (),
    ),
    (
        36,
        "Code of conduct register table (GCC 28.1; created by the schema script).",
        (),
    ),
    (
        37,
        "Key personnel and equipment register table (GCC 9.1-9.2; created by the schema script).",
        (),
    ),
    (
        38,
        "Commission disclosure register table (GCC 25.2; created by the schema script).",
        (),
    ),
    (
        39,
        "Signage register table (GCC 15.3; created by the schema script).",
        (),
    ),
    (
        40,
        "Tax adjustment register table (GCC 47.1; created by the schema script).",
        (),
    ),
    (
        41,
        "Site data register table (GCC 14.1; created by the schema script).",
        (),
    ),
    (
        42,
        "Environment protection register table (GCC 18.3; created by the schema script).",
        (),
    ),
    (
        43,
        "Risk events register table (GCC 11-12; created by the schema script).",
        (),
    ),
    (
        44,
        "Termination register table (GCC 61; created by the schema script).",
        (),
    ),
    (
        45,
        "Contract documents register table (GCC 2.3; created by the schema script).",
        (),
    ),
)

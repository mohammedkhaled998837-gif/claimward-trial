"""Migration steps 136 to 180 for existing database files.

Each step is (version, description, ((table, column, ddl), ...));
``store_migrations`` concatenates the ranges in order.
"""

from __future__ import annotations

MIGRATIONS_136_180 = (
    (
        136,
        "Waste management register table (Appendix B(m)(vi); created by the schema script).",
        (),
    ),
    (
        137,
        "Health and Safety Management Plan compliance register table (Appendix B(n)(iv); created by the schema script).",
        (),
    ),
    (
        138,
        "SEA/SH Performance Declaration register table (Appendix C; created by the schema script).",
        (),
    ),
    (
        139,
        "Unresolved ES issues register table (Appendix B(n)(v); created by the schema script).",
        (),
    ),
    (
        140,
        "Bank sanctions/ineligibility register table (Appendix A 2.2(d); created by the schema script).",
        (),
    ),
    (
        141,
        "Bank inspection/audit register table (Appendix A 2.2(e); created by the schema script).",
        (),
    ),
    (
        142,
        "Misprocurement declaration register table (Appendix A 2.2(c); created by the schema script).",
        (),
    ),
    (
        143,
        "Award rejection register table (Appendix A 2.2(b); created by the schema script).",
        (),
    ),
    (
        144,
        "Ethics requirement register table (Appendix A 2.1; created by the schema script).",
        (),
    ),
    (
        145,
        "Sanctioned-party participation register table (Appendix A 2.2(d) footnote 1; created by the schema script).",
        (),
    ),
    (
        146,
        "Nominated-party basis register table (Appendix A footnote 2; created by the schema script).",
        (),
    ),
    (
        147,
        "Practice classification register table (Appendix A 2.2(a); created by the schema script).",
        (),
    ),
    (
        148,
        "Beneficial ownership disclosure register table (Section X; created by the schema script).",
        (),
    ),
    (
        149,
        "Notification of Intention to Award register table (Section X; created by the schema script).",
        (),
    ),
    (
        150,
        "Bid validity register table (ITB 18; created by the schema script).",
        (),
    ),
    (
        151,
        "Bid security register table (ITB 19; created by the schema script).",
        (),
    ),
    (
        152,
        "Site diary tables (created by the schema script).",
        (),
    ),
    (
        153,
        "RFI/submittal/drawing-revision due date, revision and blocked BOQ items.",
        (
            ("temporary_works", "due_date", "ALTER TABLE temporary_works ADD COLUMN due_date TEXT"),
            ("temporary_works", "revision", "ALTER TABLE temporary_works ADD COLUMN revision TEXT"),
            (
                "temporary_works",
                "blocked_items",
                "ALTER TABLE temporary_works ADD COLUMN blocked_items TEXT NOT NULL DEFAULT ''",
            ),
        ),
    ),
    (
        154,
        "Materials on site register table (created by the schema script).",
        (),
    ),
    (
        155,
        "Cost position table (actual cost, cost to complete, commitments; created by the schema script).",
        (),
    ),
    (
        156,
        "Purchase order, delivery note and supplier invoice tables (created by the schema script).",
        (),
    ),
    (
        157,
        "Plant hire register table (created by the schema script).",
        (),
    ),
    (
        158,
        "Snagging punch list in the defects register: kind, location, responsible party, reinspection.",
        (
            (
                "defect_notices",
                "kind",
                "ALTER TABLE defect_notices ADD COLUMN kind TEXT NOT NULL DEFAULT 'defect_notice'",
            ),
            ("defect_notices", "location", "ALTER TABLE defect_notices ADD COLUMN location TEXT NOT NULL DEFAULT ''"),
            (
                "defect_notices",
                "responsible_party",
                "ALTER TABLE defect_notices ADD COLUMN responsible_party TEXT NOT NULL DEFAULT ''",
            ),
            (
                "defect_notices",
                "ready_date",
                "ALTER TABLE defect_notices ADD COLUMN ready_date TEXT NOT NULL DEFAULT ''",
            ),
            (
                "defect_notices",
                "reinspection_date",
                "ALTER TABLE defect_notices ADD COLUMN reinspection_date TEXT NOT NULL DEFAULT ''",
            ),
            (
                "defect_notices",
                "reinspector",
                "ALTER TABLE defect_notices ADD COLUMN reinspector TEXT NOT NULL DEFAULT ''",
            ),
            (
                "defect_notices",
                "reinspection_count",
                "ALTER TABLE defect_notices ADD COLUMN reinspection_count INTEGER NOT NULL DEFAULT 0",
            ),
        ),
    ),
    (
        159,
        "Bond claim deadline on guarantee registers; retention guarantee expiry.",
        (
            (
                "advance_guarantees",
                "claim_deadline",
                "ALTER TABLE advance_guarantees ADD COLUMN claim_deadline TEXT NOT NULL DEFAULT ''",
            ),
            (
                "securities",
                "claim_deadline",
                "ALTER TABLE securities ADD COLUMN claim_deadline TEXT NOT NULL DEFAULT ''",
            ),
            (
                "retention_substitutions",
                "claim_deadline",
                "ALTER TABLE retention_substitutions ADD COLUMN claim_deadline TEXT NOT NULL DEFAULT ''",
            ),
            (
                "retention_substitutions",
                "guarantee_expiry",
                "ALTER TABLE retention_substitutions ADD COLUMN guarantee_expiry TEXT NOT NULL DEFAULT ''",
            ),
        ),
    ),
    (
        160,
        "Monthly planned progress table (created by the schema script).",
        (),
    ),
    (
        161,
        "Extension-of-time delay-event link and claimed/assessed/granted days.",
        (
            (
                "completion_extensions",
                "delay_event_number",
                "ALTER TABLE completion_extensions ADD COLUMN delay_event_number TEXT NOT NULL DEFAULT ''",
            ),
            (
                "completion_extensions",
                "days_claimed",
                "ALTER TABLE completion_extensions ADD COLUMN days_claimed INTEGER",
            ),
            (
                "completion_extensions",
                "days_assessed",
                "ALTER TABLE completion_extensions ADD COLUMN days_assessed INTEGER",
            ),
            (
                "completion_extensions",
                "days_granted",
                "ALTER TABLE completion_extensions ADD COLUMN days_granted INTEGER",
            ),
        ),
    ),
    (
        162,
        "Routine QC test register table (created by the schema script).",
        (),
    ),
    (
        163,
        "Measurement book table (created by the schema script).",
        (),
    ),
    (
        164,
        "Variation rate build-up components table (created by the schema script).",
        (),
    ),
    (
        165,
        "Material wastage reconciliation table (created by the schema script).",
        (),
    ),
    (
        166,
        "Daywork sheet valuation: line category and user-entered percentage.",
        (
            (
                "daywork_forms",
                "percentage",
                "ALTER TABLE daywork_forms ADD COLUMN percentage TEXT",
            ),
            (
                "daywork_form_lines",
                "category",
                "ALTER TABLE daywork_form_lines ADD COLUMN category TEXT NOT NULL DEFAULT ''",
            ),
        ),
    ),
    (
        167,
        "Rate variance actual unit cost table (created by the schema script).",
        (),
    ),
    (
        168,
        "Preliminaries fixed/time-related table (created by the schema script).",
        (),
    ),
    (
        169,
        "Earned value months table (created by the schema script).",
        (),
    ),
    (
        170,
        "Subcontractor tender bids table (created by the schema script).",
        (),
    ),
    (
        171,
        "Insurance claim tracker table (created by the schema script).",
        (),
    ),
    (
        172,
        "Retention release forecast table (created by the schema script).",
        (),
    ),
    (
        173,
        "Delay damages forecast scenarios table (created by the schema script).",
        (),
    ),
    (
        174,
        "Claim calendar months table (created by the schema script).",
        (),
    ),
    (
        175,
        "Advance recovery forecast table (created by the schema script).",
        (),
    ),
    (
        176,
        "Document transmittals table (created by the schema script).",
        (),
    ),
    (
        177,
        "Cost codes budget/actual/committed table (created by the schema script).",
        (),
    ),
    (
        178,
        "Long-lead procurement items table (created by the schema script).",
        (),
    ),
    (
        179,
        "Variation instruction date the engineer records.",
        (
            (
                "variations",
                "instruction_date",
                "ALTER TABLE variations ADD COLUMN instruction_date TEXT NOT NULL DEFAULT ''",
            ),
        ),
    ),
    (
        180,
        "Meeting action owner and BOQ item link columns.",
        (
            ("meeting_actions", "owner_name", "ALTER TABLE meeting_actions ADD COLUMN owner_name TEXT"),
            ("meeting_actions", "boq_item_code", "ALTER TABLE meeting_actions ADD COLUMN boq_item_code TEXT"),
        ),
    ),
    (
        181,
        "Variation rate-change scope: whether the approved amendment includes quantities certified before the change.",
        (
            (
                "variation_lines",
                "rate_change_scope",
                "ALTER TABLE variation_lines ADD COLUMN rate_change_scope TEXT NOT NULL DEFAULT ''",
            ),
        ),
    ),
    (
        182,
        "Imported BOQ figures kept apart from VO changes, and the quantity certified before a forward rate change.",
        (
            ("items", "orig_boq_qty", "ALTER TABLE items ADD COLUMN orig_boq_qty TEXT"),
            ("items", "orig_rate", "ALTER TABLE items ADD COLUMN orig_rate TEXT"),
            (
                "variation_lines",
                "certified_qty_before",
                "ALTER TABLE variation_lines ADD COLUMN certified_qty_before TEXT",
            ),
        ),
    ),
    (
        183,
        "Sub-claim delay penalty written on the claim month; legacy fixed subcontract amount kept for draft warning.",
        (
            (
                "sub_claims",
                "delay_damages_amount",
                "ALTER TABLE sub_claims ADD COLUMN delay_damages_amount TEXT NOT NULL DEFAULT '0'",
            ),
            (
                "sub_claims",
                "legacy_delay_damages_amount",
                "ALTER TABLE sub_claims ADD COLUMN legacy_delay_damages_amount TEXT NOT NULL DEFAULT ''",
            ),
        ),
    ),
    (
        184,
        "Written reason when a sub-claim is certified above the owner certified cumulative quantity.",
        (
            (
                "sub_claims",
                "over_allocation_reason",
                "ALTER TABLE sub_claims ADD COLUMN over_allocation_reason TEXT NOT NULL DEFAULT ''",
            ),
        ),
    ),
    (
        185,
        "Payment reversal date, so the reversal lands in its own month.",
        (
            ("payments", "reversed_on", "ALTER TABLE payments ADD COLUMN reversed_on TEXT NOT NULL DEFAULT ''"),
            (
                "sub_payments",
                "reversed_on",
                "ALTER TABLE sub_payments ADD COLUMN reversed_on TEXT NOT NULL DEFAULT ''",
            ),
        ),
    ),
)

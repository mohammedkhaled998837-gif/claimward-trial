"""Migration steps 46 to 90 for existing database files.

Each step is (version, description, ((table, column, ddl), ...));
``store_migrations`` concatenates the ranges in order.
"""

from __future__ import annotations

MIGRATIONS_046_090 = (
    (
        46,
        "Bid exchange rates register table (GCC 48.1; created by the schema script).",
        (),
    ),
    (
        47,
        "Health and safety register table (GCC 18.1-18.2; created by the schema script).",
        (),
    ),
    (
        48,
        "Termination payment certificates table (GCC 62; created by the schema script).",
        (),
    ),
    (
        49,
        "Design parts register table (GCC 15.1-15.2; created by the schema script).",
        (),
    ),
    (
        50,
        "Language, governing law and import prohibitions register table (GCC 3.1-3.2; created by the schema script).",
        (),
    ),
    (
        51,
        "Loan suspension register table (GCC 65.1; created by the schema script).",
        (),
    ),
    (
        52,
        "Frustration events register table (GCC 64.1; created by the schema script).",
        (),
    ),
    (
        53,
        "Site property register table (GCC 63.1; created by the schema script).",
        (),
    ),
    (
        54,
        "Cyber security measures register table (GCC 66.1; created by the schema script).",
        (),
    ),
    (
        55,
        "Compensation events register table (GCC 46.1-46.4; created by the schema script).",
        (),
    ),
    (
        56,
        "Value engineering proposals register table (GCC 42.7; created by the schema script).",
        (),
    ),
    (
        57,
        "Employer-effected insurance register table (GCC 13.2; created by the schema script).",
        (),
    ),
    (
        58,
        "Currency proportions register table (GCC 45.3; created by the schema script).",
        (),
    ),
    (
        59,
        "Commencement and approved Program register table (GCC 16.1; created by the schema script).",
        (),
    ),
    (
        60,
        "Advance payment use register table (GCC 53.2; created by the schema script).",
        (),
    ),
    (
        61,
        "Local labor allocation register table (GCC 9.4.1; created by the schema script).",
        (),
    ),
    (
        62,
        "Price-index correction register table (GCC 49.2; created by the schema script).",
        (),
    ),
    (
        63,
        "Incident and allegation notification register table (GCC 30.5; created by the schema script).",
        (),
    ),
    (
        64,
        "Personnel grievance register table (GCC 9.4.19; created by the schema script).",
        (),
    ),
    (
        65,
        "Employment records of workers register table (GCC 9.4.16; created by the schema script).",
        (),
    ),
    (
        66,
        "Training of Contractor's Personnel register table (GCC 9.4.20; created by the schema script).",
        (),
    ),
    (
        67,
        "Foreign personnel register table (GCC 9.4.3; created by the schema script).",
        (),
    ),
    (
        68,
        "Conditions of labor register table (GCC 9.4.2; created by the schema script).",
        (),
    ),
    (
        69,
        "Disorderly conduct prevention register table (GCC 9.4.5; created by the schema script).",
        (),
    ),
    (
        70,
        "Repatriation register table (GCC 9.4.4; created by the schema script).",
        (),
    ),
    (
        71,
        "Personnel leave register table (GCC 9.4.7; created by the schema script).",
        (),
    ),
    (
        72,
        "Supply of foodstuffs register table (GCC 9.4.8; created by the schema script).",
        (),
    ),
    (
        73,
        "Facilities for staff and labor register table (GCC 9.4.6; created by the schema script).",
        (),
    ),
    (
        74,
        "Supply of water register table (GCC 9.4.9; created by the schema script).",
        (),
    ),
    (
        75,
        "Insect and pest nuisance register table (GCC 9.4.10; created by the schema script).",
        (),
    ),
    (
        76,
        "Arms and ammunition register table (GCC 9.4.12; created by the schema script).",
        (),
    ),
    (
        77,
        "Alcoholic liquor or drugs register table (GCC 9.4.11; created by the schema script).",
        (),
    ),
    (
        78,
        "Funeral arrangements register table (GCC 9.4.13; created by the schema script).",
        (),
    ),
    (
        79,
        "Forced labor register table (GCC 9.4.14; created by the schema script).",
        (),
    ),
    (
        80,
        "Child labor engagement-check register table (GCC 9.4.15; created by the schema script).",
        (),
    ),
    (
        81,
        "Workers' organizations register table (GCC 9.4.17; created by the schema script).",
        (),
    ),
    (
        82,
        "Progress report ES metrics register table (GCC 30.4; created by the schema script).",
        (),
    ),
    (
        83,
        "Non-discrimination and equal opportunity register table (GCC 9.4.18; created by the schema script).",
        (),
    ),
    (
        84,
        "Sectional completion register table (GCC 2.2; created by the schema script).",
        (),
    ),
    (
        85,
        "Road safety register table (GCC 9.3; created by the schema script).",
        (),
    ),
    (
        86,
        "Interpretation queries register table (GCC 2.1; created by the schema script).",
        (),
    ),
    (
        87,
        "Rate cost breakdown register table (GCC 41.2; created by the schema script).",
        (),
    ),
    (
        88,
        "Variation quotation register table (GCC 42.2; created by the schema script).",
        (),
    ),
    (
        89,
        "Variation in updated Program register table (GCC 42.1; created by the schema script).",
        (),
    ),
    (
        90,
        "Insurance conditions compliance register table (GCC 13.4; created by the schema script).",
        (),
    ),
)

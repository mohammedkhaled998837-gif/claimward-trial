"""Migration steps 91 to 135 for existing database files.

Each step is (version, description, ((table, column, ddl), ...));
``store_migrations`` concatenates the ranges in order.
"""

from __future__ import annotations

MIGRATIONS_091_135 = (
    (
        91,
        "Variation rate basis register table (GCC 42.6; created by the schema script).",
        (),
    ),
    (
        92,
        "Avoidable costs register table (GCC 42.5; created by the schema script).",
        (),
    ),
    (
        93,
        "Variation decision register table (GCC 42.3-42.4; created by the schema script).",
        (),
    ),
    (
        94,
        "Liquidated damages overpayment register table (GCC 51.2; created by the schema script).",
        (),
    ),
    (
        95,
        "Acceleration proposals register table (GCC 32.1-32.2; created by the schema script).",
        (),
    ),
    (
        96,
        "Completion certificate request register table (GCC 57.1; created by the schema script).",
        (),
    ),
    (
        97,
        "Unpriced items register table (GCC 45.4; created by the schema script).",
        (),
    ),
    (
        98,
        "Final account submissions register table (GCC 59.1; created by the schema script).",
        (),
    ),
    (
        99,
        "Insurance alterations register table (GCC 13.3; created by the schema script).",
        (),
    ),
    (
        100,
        "Retention guarantee substitution register table (GCC 50.2; created by the schema script).",
        (),
    ),
    (
        101,
        "Rate adjustment cap register table (GCC 41.1; created by the schema script).",
        (),
    ),
    (
        102,
        "Regulator interactions register table (Appendix B(c); created by the schema script).",
        (),
    ),
    (
        103,
        "Contract exchange rates register table (GCC 43.1; created by the schema script).",
        (),
    ),
    (
        104,
        "Work permits metric register table (Appendix B(d)(i); created by the schema script).",
        (),
    ),
    (
        105,
        "Area permits and consents register table (Appendix B(d)(ii); created by the schema script).",
        (),
    ),
    (
        106,
        "Landowner agreements register table (Appendix B(d)(ii); created by the schema script).",
        (),
    ),
    (
        107,
        "Area activities register table (Appendix B(d)(ii); created by the schema script).",
        (),
    ),
    (
        108,
        "Quarry relocation and compensation register table (Appendix B(d)(ii); created by the schema script).",
        (),
    ),
    (
        109,
        "Safety officer supervision register table (Appendix B(e)(i); created by the schema script).",
        (),
    ),
    (
        110,
        "Worker PPE and violations metric register table (Appendix B(e)(ii); created by the schema script).",
        (),
    ),
    (
        111,
        "Accommodation inspection register table (Appendix B(f)(ii); created by the schema script).",
        (),
    ),
    (
        112,
        "Worker accommodations metric register table (Appendix B(f); created by the schema script).",
        (),
    ),
    (
        113,
        "Health services register table (Appendix B(g); created by the schema script).",
        (),
    ),
    (
        114,
        "Gender metric register table (Appendix B(h); created by the schema script).",
        (),
    ),
    (
        115,
        "Induction training register table (Appendix B(i)(i); created by the schema script).",
        (),
    ),
    (
        116,
        "Toolbox talks register table (Appendix B(i)(ii); created by the schema script).",
        (),
    ),
    (
        117,
        "Sensitization training register table (Appendix B(i)(iii); created by the schema script).",
        (),
    ),
    (
        118,
        "SEA/SH prevention training register table (Appendix B(i)(iv); created by the schema script).",
        (),
    ),
    (
        119,
        "Environmentalist supervision register table (Appendix B(j)(i); created by the schema script).",
        (),
    ),
    (
        120,
        "Sociologist supervision register table (Appendix B(j)(ii); created by the schema script).",
        (),
    ),
    (
        121,
        "Community liaison supervision register table (Appendix B(j)(iii); created by the schema script).",
        (),
    ),
    (
        122,
        "Grievances list register table (Appendix B(k); created by the schema script).",
        (),
    ),
    (
        123,
        "Project vehicle incidents register table (Appendix B(l)(i); created by the schema script).",
        (),
    ),
    (
        124,
        "Vehicle/equipment condition register table (Appendix B(l)(iii); created by the schema script).",
        (),
    ),
    (
        125,
        "Non-project vehicle incidents register table (Appendix B(l)(ii); created by the schema script).",
        (),
    ),
    (
        126,
        "Erosion control register table (Appendix B(m)(ii); created by the schema script).",
        (),
    ),
    (
        127,
        "Dust control register table (Appendix B(m)(i); created by the schema script).",
        (),
    ),
    (
        128,
        "Extraction areas register table (Appendix B(m)(iii); created by the schema script).",
        (),
    ),
    (
        129,
        "Spill clean-ups register table (Appendix B(m)(v); created by the schema script).",
        (),
    ),
    (
        130,
        "Blasting register table (Appendix B(m)(iv); created by the schema script).",
        (),
    ),
    (
        131,
        "Tree plantings register table (Appendix B(m)(vii); created by the schema script).",
        (),
    ),
    (
        132,
        "Water/swamp protection register table (Appendix B(m)(viii); created by the schema script).",
        (),
    ),
    (
        133,
        "C-ESMP/ESIP compliance register table (Appendix B(n)(ii); created by the schema script).",
        (),
    ),
    (
        134,
        "Consent/permit compliance register table (Appendix B(n)(i); created by the schema script).",
        (),
    ),
    (
        135,
        "SEA/SH action plan compliance register table (Appendix B(n)(iii); created by the schema script).",
        (),
    ),
)

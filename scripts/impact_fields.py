"""The closed list of loss types (plan ruling D215), the only copy in code.

`schema/incident.schema.json` `$defs.loss_type` must hold the same names in the same order;
`tests/test_impact_fields.py` fails when the two differ. Anything that needs the names imports them
from here. Change a name in both places together, and never reuse a retired one.
"""
from __future__ import annotations

LOSS_TYPES = (
    "Privacy liability",
    "Regulatory fines and penalties",
    "Breach response costs",
    "Business interruption",
    "Supplier business interruption",
    "Data and model restoration",
    "Intellectual property loss",
    "Third-party liability",
    "Content and media liability",
    "Contractual penalties",
    "Fraud and extortion",
    "Reputational harm",
)

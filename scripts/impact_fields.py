"""The closed list of loss types and what each covers (user ruling D215), the only copy in code.

`schema/incident.schema.json` `$defs.loss_type` and `docs/DATA_DICTIONARY.md` must hold the same names
and descriptions in the same order; `tests/test_impact_fields.py` fails when they differ. Anything
that needs them imports them from here. Never reuse a retired name.
"""
from __future__ import annotations

LOSS_TYPES = {
    "Privacy liability":
        "Claims and settlements from people whose personal data was exposed or misused",
    "Regulatory fines and penalties":
        "Enforcement action and the cost of responding to it, for example under GDPR, Swiss revDSG, HIPAA, CCPA or the EU AI Act",
    "Breach response costs":
        "Work to respond to a breach, and what it costs: investigation and forensics, notification, legal advice, credit monitoring, credential rotation",
    "Business interruption":
        "Services down or degraded, and the revenue lost and extra cost that follow",
    "Supplier business interruption":
        "The same when the outage or compromise is at a supplier, such as a model provider, plugin or data supplier",
    "Data and model restoration":
        "Recovering or rebuilding data, indexes and embeddings; retraining or re-validating models",
    "Intellectual property loss":
        "Trade secrets, proprietary data or models disclosed or copied, and the competitive advantage lost",
    "Third-party liability":
        "Claims from customers or partners harmed by wrong outputs, wrong actions or a failure to deliver",
    "Content and media liability":
        "Claims over what the system produced or was trained on: defamation, copyright or licence breaches",
    "Contractual penalties":
        "Service credits, breach-of-contract damages, payment card assessments",
    "Fraud and extortion":
        "Financial theft, account takeover, ransom or blackmail demands",
    "Reputational harm":
        "Lost customers, lost deals and the cost of rebuilding trust after a public incident",
}

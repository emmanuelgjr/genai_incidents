"""How strong the impact evidence on each published entry is (plan U12, ruling D219).

`merge_and_dedupe.py` calls `attach` as its last step on the finished rows. It sets two things, both
recomputed from the row itself on every build, so an old or hand-set value never survives:

* `cia.potential`: what the flaw could affect according to the row's `cvss_vector`. Not what happened.
* `impact_evidence`: which kinds of evidence the row holds, strongest first, or `not-assessed`.

Nothing in the build reads either, and neither moves `updated`: they only restate values on the row.
"""
from __future__ import annotations

LEVELS = ("sourced", "rated", "technical", "not-assessed")  # strongest first; the schema enum equals it
PROPERTIES = ("confidentiality", "integrity", "availability")

# Base metrics and their allowed values, then the metrics that speak for C, I and A.
_V3 = ({"AV": "NALP", "AC": "LH", "PR": "NLH", "UI": "NR", "S": "UC", "C": "HLN", "I": "HLN", "A": "HLN"},
       ("C", "I", "A"))
_V4 = ({"AV": "NALP", "AC": "LH", "AT": "NP", "PR": "NLH", "UI": "NPA", "VC": "HLN", "VI": "HLN", "VA": "HLN",
        "SC": "HLN", "SI": "HLN", "SA": "HLN"},
       ("VC SC", "VI SI", "VA SA"))  # the vulnerable system, or a system behind it
_VERSIONS = {"CVSS:3.0": _V3, "CVSS:3.1": _V3, "CVSS:4.0": _V4}


def potential(vector: str) -> list[str]:
    """The properties whose base impact is above None. An empty list means the vector says none.
    Temporal, threat and environmental metrics are ignored. Raises on a vector it cannot parse."""
    version, *parts = str(vector).split("/")
    pairs = [p.split(":") for p in parts]
    if version not in _VERSIONS or any(len(p) != 2 or not all(p) for p in pairs):
        raise ValueError(f"cannot parse CVSS vector {vector!r}")
    metrics = dict(pairs)
    base, impact = _VERSIONS[version]
    if len(metrics) != len(pairs) or any(metrics.get(k) not in tuple(allowed) for k, allowed in base.items()):
        raise ValueError(f"cannot parse CVSS vector {vector!r}: a base metric is missing, repeated or invalid")
    return [name for name, keys in zip(PROPERTIES, impact) if any(metrics[k] != "N" for k in keys.split())]


def levels(row: dict) -> list[str]:
    has = {
        "sourced": (row.get("cia") or {}).get("observed") or row.get("compliance") or row.get("losses"),
        "rated": row.get("harm_severity"),
        "technical": row.get("cvss_vector"),
    }
    return [level for level in LEVELS if has.get(level)] or ["not-assessed"]


def attach(rows: list[dict]) -> dict[str, int]:
    """Set both values on every row, whatever its status. Returns {level: rows that hold it}."""
    counts = dict.fromkeys(LEVELS, 0)
    for row in rows:
        # A new dict: the old one can belong to the curation overrides or to the previous build.
        cia = {k: v for k, v in (row.pop("cia", None) or {}).items() if k != "potential"}
        if row.get("cvss_vector"):
            try:
                cia["potential"] = potential(row["cvss_vector"])
            except ValueError as ex:
                raise SystemExit(f"[FATAL] {row.get('id')}: {ex}. Nothing was written.") from ex
        if cia:
            row["cia"] = cia
        row.pop("impact_evidence", None)  # re-added last, so a retained row keeps its key order
        row["impact_evidence"] = levels(row)
        for level in row["impact_evidence"]:
            counts[level] += 1
    return counts

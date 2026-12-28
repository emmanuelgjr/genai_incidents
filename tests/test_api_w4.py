"""W4 (2026-12 audit R43, R62, R82): query() default, copy semantics, non-standing ids."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import genai_incidents as gi  # noqa: E402


def _non_standing():
    return [e for e in gi.load_incidents(include_retracted=True)
            if e.get("status") in ("retracted", "unverified")]


def test_query_default_matches_load_incidents_and_published_count():
    """R43 / RU-07(a): len(query()) == len(load_incidents()); it was 41 higher."""
    assert len(list(gi.query())) == len(gi.load_incidents())
    assert len(list(gi.query(include_retracted=True))) == \
        len(gi.load_incidents(include_retracted=True))
    assert len(_non_standing()) > 0  # the test is not vacuous
    ids = {e["id"] for e in gi.query()}
    assert not ids & {e["id"] for e in _non_standing()}
    assert {e["id"] for e in _non_standing()} <= {e["id"] for e in gi.query(include_retracted=True)}


def test_query_filters_agree_with_load_incidents():
    rows = gi.load_incidents()
    assert len(list(gi.query(year=2026))) == sum(1 for e in rows if e.get("year") == 2026)
    assert len(list(gi.query(has_cve=True))) == sum(1 for e in rows if e.get("cve_ids"))


def test_by_id_and_resolve_stay_unfiltered():
    e = _non_standing()[0]
    assert gi.by_id(e["id"])["id"] == e["id"]
    assert gi.resolve_id(e["id"]) == e["id"]


def test_accessors_return_copies_not_the_shared_cache():
    """R62: mutating a returned row must not corrupt later calls."""
    rows = gi.load_incidents()
    title = rows[0]["title"]
    rows[0]["title"] = "MUTATED"
    for v in rows[0].values():
        if isinstance(v, list):
            v.append("MUTATED")
    again = gi.load_incidents()[0]
    assert again["title"] == title
    assert "MUTATED" not in [x for v in again.values() if isinstance(v, list) for x in v]
    q = next(iter(gi.query()))
    q["title"] = "MUTATED"
    assert next(iter(gi.query()))["title"] != "MUTATED"
    b = gi.by_id(rows[0]["id"])
    b["title"] = "MUTATED"
    assert gi.by_id(rows[0]["id"])["title"] == title
    c = next(e for e in gi.load_incidents() if e.get("cve_ids"))
    hit = gi.by_cve(c["cve_ids"][0])
    hit[0]["title"] = "MUTATED"
    assert all(e["title"] != "MUTATED" for e in gi.by_cve(c["cve_ids"][0]))


def test_load_deprecations_returns_deep_copy_of_list_values():
    """R62 completeness: load_deprecations() holds list[str] targets for split
    records; mutating a returned list must not corrupt the cached deprecation
    table or subsequent resolve_id_group() calls."""
    deprec = gi.load_deprecations()
    list_key = next(k for k, v in deprec.items() if isinstance(v, list))
    original = list(deprec[list_key])
    original_group = gi.resolve_id_group(list_key)

    deprec[list_key].append("INC-99999999")
    deprec["INC-99999999"] = "INC-00001"

    again = gi.load_deprecations()
    assert again[list_key] == original
    assert "INC-99999999" not in again
    assert gi.resolve_id_group(list_key) == original_group


def test_resolve_id_status_does_not_call_non_standing_rows_live():
    ns = _non_standing()
    kinds = {e["status"] for e in ns}
    assert kinds == {"retracted", "unverified"}
    for e in ns:
        st = gi.resolve_id_status(e["id"])
        assert st.status == e["status"] and st.status != "live"
        assert st.standing is False and st.row_status == e["status"]
        assert st.successor == e["id"]            # backwards compatible: row still resolves
    live = next(e for e in gi.load_incidents() if e.get("status") is None)
    st = gi.resolve_id_status(live["id"])
    assert (st.status, st.standing, st.row_status) == ("live", True, None)
    d = next(e for e in gi.load_incidents() if e.get("status") == "disputed")
    st = gi.resolve_id_status(d["id"])
    assert (st.status, st.standing, st.row_status) == ("live", True, "disputed")


def test_by_id_is_case_insensitive_and_by_cve_rejects_non_strings():
    assert gi.by_id(" inc-00001 ")["id"] == "INC-00001"
    assert gi.by_id(5) is None
    assert gi.resolve_id("inc-00001") == "INC-00001"
    with pytest.raises(TypeError):
        gi.by_cve(5)


def test_typed_package_marker_ships():
    assert (Path(gi.__file__).parent / "py.typed").is_file()

"""The arXiv CONCRETE_RE evidence alternatives must use a real word boundary.

A raw 0x08 byte inside a raw string is a literal backspace, so the CVE and RCE
alternatives could never match ordinary text (audit 2026-12, V3-N01). No network.
"""
from __future__ import annotations

import pytest

import ingest_arxiv_oaipmh as AX


@pytest.mark.parametrize("text,hit", [
    ("We report CVE-2025-1234 in a popular plugin", "cve"),
    ("The attack yielded several cves in vendor products", "cves"),
    ("We found an RCE in the plugin", "rce"),
])
def test_cve_and_rce_alternatives_match(text, hit):
    m = AX.CONCRETE_RE.search(text)
    assert m is not None and m.group(0).lower() == hit


@pytest.mark.parametrize("text", ["the force of the model", "open sources of data", "a resource limit", "advances"])
def test_rce_does_not_match_inside_words(text):
    assert AX.CONCRETE_RE.search(text) is None


def test_source_has_no_backspace_byte():
    import pathlib
    assert bytes([8]) not in pathlib.Path(AX.__file__).read_bytes()

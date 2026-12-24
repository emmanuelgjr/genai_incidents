"""D208: robots.txt matching follows RFC 9309, not the standard library."""
from __future__ import annotations

import time
import urllib.robotparser

import pytest

from ingest.robots import RobotsRules, product_token

UA = "example_bot/1.0 (+https://example.org)"
HOST = "https://host.example"


def allowed(text: str, path: str, ua: str = UA) -> bool:
    rules = RobotsRules()
    rules.parse(text.splitlines())
    return rules.can_fetch(ua, HOST + path)


@pytest.mark.parametrize(
    ("text", "path"),
    [
        ("User-agent: *\nDisallow: /*/*/download/*", "/a/b/download/x"),
        ("User-agent: *\nAllow: /\nDisallow: /api/", "/api/data"),
    ],
    ids=["wildcard", "longest-match"],
)
def test_the_standard_library_allows_what_the_host_refused(text, path):
    old = urllib.robotparser.RobotFileParser()
    old.parse(text.splitlines())
    assert old.can_fetch(UA, HOST + path), "the library changed; this module may no longer be needed"
    assert not allowed(text, path)


@pytest.mark.parametrize(
    ("rules", "path", "want"),
    [
        ("Disallow: /*.json$", "/a.json", False),
        ("Disallow: /*.json$", "/a.json?x=1", True),
        ("Disallow: /a$", "/a", False),
        ("Disallow: /a$", "/ab", True),
        ("Disallow: /*ab$", "/a", True),
        ("Disallow: /*a*a$", "/a", True),
        ("Disallow: /a*b", "/axxbyy", False),
        ("Disallow: /fish", "/Fish", True),
        ("Disallow: /page\nAllow: /page", "/page", True),
        ("Disallow: /documenten\nAllow: /documenten/*", "/documenten/x", True),
        ("Disallow:", "/a", True),
        ("Disallow: /", "/", False),
        ("Disallow: /", "/robots.txt", True),
        ("Disallow: /*?q=", "/s?q=1", False),
        ("Disallow: /~me", "/%7Eme/x", False),
        ("Disallow: /caf\u00e9", "/caf%C3%A9", False),
        ("Disallow: /a/b", "/a%2Fb", True),
        ("Disallow: /a # note", "/a", False),
    ],
)
def test_rules(rules, path, want):
    assert allowed("User-agent: *\n" + rules, path) is want


def test_our_own_group_replaces_the_general_one():
    text = "User-agent: *\nDisallow: /\n\nUser-agent: Example_Bot/2\nDisallow: /private"
    assert allowed(text, "/open")
    assert not allowed(text, "/private")
    assert not allowed(text, "/open", "other/1.0")


def test_a_name_that_only_contains_ours_is_not_ours():
    assert allowed("User-agent: example\nDisallow: /", "/a")
    assert allowed("User-agent: example_bot_two\nDisallow: /", "/a")


def test_groups_for_the_same_agent_are_combined():
    text = "User-agent: *\nDisallow: /a\n\nUser-agent: x\nUser-agent: *\nCrawl-delay: 2\nDisallow: /b"
    assert not allowed(text, "/a")
    assert not allowed(text, "/b")


def test_no_rules_and_a_byte_order_mark():
    assert allowed("", "/a")
    assert not allowed("\ufeffUser-agent: *\nDisallow: /", "/a")


def test_a_hostile_pattern_finishes_quickly():
    start = time.perf_counter()
    allowed("User-agent: *\nDisallow: /" + "*a" * 2000 + "$", "/" + "a" * 5000 + "b")
    assert time.perf_counter() - start < 2


def test_product_token():
    assert product_token(UA) == "example_bot"
    assert product_token("") == ""

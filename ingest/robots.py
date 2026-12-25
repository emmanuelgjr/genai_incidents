"""robots.txt rules as RFC 9309 defines them (D208).

In many Python versions we support (3.12.10, for example) the standard library's
``urllib.robotparser`` differs from the RFC in two ways that let a fetch through
when the host refused it. The newest 3.13 release gets both right, so the answer
used to depend on the Python version:

* it treats ``*`` and ``$`` in a path as ordinary characters, so
  ``Disallow: /*/*/download/`` never matches anything;
* it takes the FIRST rule that matches, so ``Allow: /`` above
  ``Disallow: /api/`` allows ``/api/``. The RFC takes the longest match, and
  ``Allow`` wins a tie.

This module does no network access. The shared fetch helper downloads the file
and passes the lines to ``parse()``.
"""
from __future__ import annotations

import re
from urllib.parse import quote, urlsplit

_TOKEN = re.compile(r"[A-Za-z0-9_-]+")
_UNRESERVED = re.compile(r"[A-Za-z0-9._~-]")
_SAFE = "%/:?#[]@!$&'()*+,;=-._~"  # not percent-encoded when a path is normalised


def product_token(user_agent: str) -> str:
    """``name/1.0 (comment)`` -> ``name``, lower case."""
    m = _TOKEN.match(user_agent.strip())
    return m.group(0).lower() if m else ""


def _normalise(path: str) -> str:
    """One spelling per path: ``%7E`` and ``~`` match, and so do a raw and an
    encoded accent. An encoded reserved character such as ``%2F`` stays
    encoded, because it does not mean the same as ``/``."""
    def one(m: re.Match[str]) -> str:
        ch = chr(int(m.group(1), 16))
        return ch if _UNRESERVED.fullmatch(ch) else m.group(0).upper()

    return re.sub(r"%([0-9A-Fa-f]{2})", one, quote(path, safe=_SAFE))


def _matches(pattern: str, path: str) -> bool:
    """Match from the start of *path*. ``*`` is any run of characters and a
    final ``$`` is the end. Written without a regex, so a hostile pattern
    cannot make it backtrack for ever."""
    anchored = pattern.endswith("$")
    pieces = (pattern[:-1] if anchored else pattern).split("*")
    if not path.startswith(pieces[0]):
        return False
    pos = len(pieces[0])
    if len(pieces) == 1:
        return not anchored or pos == len(path)
    for piece in pieces[1:-1]:
        found = path.find(piece, pos)
        if found < 0:
            return False
        pos = found + len(piece)
    last = pieces[-1]
    if anchored:
        return len(path) - len(last) >= pos and path.endswith(last)
    return path.find(last, pos) >= 0


class RobotsRules:
    """The parts of ``RobotFileParser`` the fetch helper uses: ``parse`` and
    ``can_fetch``. No rules means everything is allowed."""

    def __init__(self) -> None:
        self._groups: dict[str, list[tuple[str, bool]]] = {}

    def parse(self, lines: list[str]) -> None:
        groups: dict[str, list[tuple[str, bool]]] = {}
        agents: list[str] = []
        in_rules = False
        for i, line in enumerate(lines):
            if i == 0:
                line = line.lstrip("\ufeff")
            key, sep, value = line.split("#", 1)[0].partition(":")
            if not sep:
                continue
            key, value = key.strip().lower(), value.strip()
            if key == "user-agent":
                if in_rules:  # a new group starts
                    agents, in_rules = [], False
                name = "*" if value.startswith("*") else product_token(value)
                if name:
                    agents.append(name)
                    groups.setdefault(name, [])
            elif key in ("allow", "disallow"):
                in_rules = True
                if value:  # an empty rule matches nothing
                    for name in agents:
                        groups[name].append((_normalise(value), key == "allow"))
        self._groups = groups

    def can_fetch(self, user_agent: str, url: str) -> bool:
        parts = urlsplit(url)
        path = _normalise((parts.path or "/") + (f"?{parts.query}" if parts.query else ""))
        if path == "/robots.txt":
            return True
        rules = self._groups.get(product_token(user_agent))
        if rules is None:
            rules = self._groups.get("*", [])
        hits = [(len(pattern), allow) for pattern, allow in rules if _matches(pattern, path)]
        # Longest pattern wins; True sorts above False, so Allow wins a tie.
        return max(hits)[1] if hits else True

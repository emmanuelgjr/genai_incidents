"""Shared offline harness for the V6 (ingest) Carlini repros.

Read-only against the repo: every output path a script would write is redirected
into a fresh temp directory, bytecode writing is off, and every socket path is
blocked so no repro can reach an upstream source. Each repro imports the real
ingest script by file path and replaces its fetch functions with stubs.

ROOT is the repo the repro sits in, unless CARLINI_ROOT points at a scratch clone
(used for fire-proofs against a corrected copy). ingest/common.py is imported
(the scripts need it) but never opened or read as text by any V6 repro.
"""
from __future__ import annotations

import importlib.util
import os
import socket
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(os.environ.get("CARLINI_ROOT") or Path(__file__).resolve().parents[6])
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(1, str(ROOT / "scripts"))


class NetworkBlocked(OSError):
    pass


def _blocked(*a, **k):
    raise NetworkBlocked("V6 harness: network is blocked")


def block_network() -> None:
    socket.socket.connect = _blocked  # type: ignore[assignment]
    socket.socket.connect_ex = _blocked  # type: ignore[assignment]
    socket.create_connection = _blocked  # type: ignore[assignment]
    socket.getaddrinfo = _blocked  # type: ignore[assignment]


block_network()


def load(script: str, name: str | None = None):
    """Import scripts/<script>.py as a fresh module object."""
    path = ROOT / "scripts" / f"{script}.py"
    spec = importlib.util.spec_from_file_location(name or f"v6_{script}", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def tmpdir(tag: str) -> Path:
    return Path(tempfile.mkdtemp(prefix=f"v6-{tag}-"))


class HTTPErr(OSError):
    """Stand-in for urllib.error.HTTPError as the scripts test it (an OSError with .code)."""

    def __init__(self, code: int, msg: str = "stub"):
        super().__init__(f"HTTP Error {code}: {msg}")
        self.code = code


def claim(cid: str, observed: str) -> None:
    print(f"CLAIM {cid} {observed}", flush=True)

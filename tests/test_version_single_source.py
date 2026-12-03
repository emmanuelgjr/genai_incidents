"""R05 (2026-12 audit): `genai_incidents.VERSION` read "2.0.0" in the 2.14.0
wheel. One source (`_version.py`); every other place that states the package
version must agree with it."""

from __future__ import annotations

import importlib.metadata
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import genai_incidents as g  # noqa: E402


def test_version_alias_and_pyproject_agree():
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert g.__version__ == g.VERSION == pyproject["project"]["version"]


def test_installed_metadata_and_build_manifest_agree_with_dunder_version():
    """importlib.metadata.version == __version__ == build_manifest()["version"].
    The metadata arm runs only where the package is installed, the manifest arm
    only on a release-stamped build (build_manifest() is None in a source
    checkout and in a clean-venv wheel from validate.yml); this test therefore
    SKIPS in validate.yml. What CI does run: test_version_alias_and_pyproject_agree
    here, and the clean-venv wheel step in validate.yml (metadata == __version__ ==
    VERSION). The manifest arm is exercised only when a stamped build is tested."""
    try:
        meta = importlib.metadata.version("genai-incidents")
    except importlib.metadata.PackageNotFoundError:
        meta = None
    manifest = g.build_manifest()
    if meta is None and manifest is None:
        pytest.skip("neither installed nor release-stamped: nothing to compare")
    if meta is not None:
        assert meta == g.__version__
    if manifest is not None:
        assert manifest["version"] == g.__version__

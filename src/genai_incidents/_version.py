"""The code (package) version: the one place the Python API reads it from.

Bumped by the release cut together with ``pyproject.toml``'s ``[project]
version`` (``tests/test_version_single_source.py`` fails if they differ, and if
the installed distribution metadata or the stamped ``build_manifest`` differ).
This is the *package* semver, not the schema version and not the data version.
"""

__version__ = "2.14.0"

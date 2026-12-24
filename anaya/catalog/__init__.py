"""Bundled obligation catalogs."""

from __future__ import annotations

from pathlib import Path

BUILT_IN_CATALOG_DIR = Path(__file__).parent


def built_in_catalog_paths() -> list[Path]:
    """Return the bundled obligation catalog YAML files."""

    return sorted(BUILT_IN_CATALOG_DIR.glob("*.yml"))

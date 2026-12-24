"""Obligation catalog loading and validation.

An obligation catalog maps regulatory obligations (for example, sections of the
Indian Digital Personal Data Protection Act) to Anaya rules with explicit scope
notes. A catalog entry states what a rule checks and what it does not check;
it never claims compliance.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

REQUIRED_CATALOG_KEYS = {"id", "version", "name", "jurisdiction", "source_url", "disclaimer"}
REQUIRED_CONTROL_KEYS = {
    "control_id",
    "title",
    "section",
    "machine_checkable",
    "rule_ids",
    "scope_notes",
    "evidence",
}
REQUIRED_SCOPE_KEYS = {"checked", "not_checked"}


class ObligationCatalogError(Exception):
    """Raised when an obligation catalog fails validation."""


@dataclass(frozen=True)
class ScopeNotes:
    checked: str
    not_checked: str


@dataclass(frozen=True)
class ObligationControl:
    control_id: str
    title: str
    section: str
    machine_checkable: bool
    rule_ids: tuple[str, ...]
    scope_notes: ScopeNotes
    evidence: str


@dataclass(frozen=True)
class ObligationCatalog:
    id: str
    version: str
    name: str
    jurisdiction: str
    source_url: str
    disclaimer: str
    controls: tuple[ObligationControl, ...]
    path: Path


def validate_obligation_catalog(path: Path) -> list[str]:
    """Return a list of validation errors for a catalog YAML file."""

    errors: list[str] = []
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        return [f"{path}: invalid YAML: {exc}"]
    if not isinstance(raw, dict) or not isinstance(raw.get("catalog"), dict):
        return [f"{path}: missing 'catalog' mapping"]
    catalog = raw["catalog"]
    missing = REQUIRED_CATALOG_KEYS - set(catalog)
    for key in sorted(missing):
        errors.append(f"{path}: catalog is missing required key '{key}'")

    controls = raw.get("controls")
    if not isinstance(controls, list) or not controls:
        errors.append(f"{path}: 'controls' must be a non-empty list")
        return errors

    seen_ids: set[str] = set()
    for index, entry in enumerate(controls):
        where = f"{path}: controls[{index}]"
        if not isinstance(entry, dict):
            errors.append(f"{where}: must be a mapping")
            continue
        for key in sorted(REQUIRED_CONTROL_KEYS - set(entry)):
            errors.append(f"{where}: missing required key '{key}'")
        control_id = entry.get("control_id")
        if isinstance(control_id, str):
            if control_id in seen_ids:
                errors.append(f"{where}: duplicate control_id '{control_id}'")
            seen_ids.add(control_id)
        machine_checkable = entry.get("machine_checkable")
        rule_ids = entry.get("rule_ids")
        if not isinstance(machine_checkable, bool):
            errors.append(f"{where}: 'machine_checkable' must be a boolean")
        if not isinstance(rule_ids, list) or not all(isinstance(item, str) for item in rule_ids):
            errors.append(f"{where}: 'rule_ids' must be a list of rule ID strings")
        elif machine_checkable is False and rule_ids:
            errors.append(f"{where}: 'rule_ids' must be empty when machine_checkable is false")
        elif machine_checkable is True and not rule_ids:
            errors.append(f"{where}: 'rule_ids' must not be empty when machine_checkable is true")
        scope_notes = entry.get("scope_notes")
        if not isinstance(scope_notes, dict):
            errors.append(f"{where}: 'scope_notes' must be a mapping")
        else:
            for key in sorted(REQUIRED_SCOPE_KEYS - set(scope_notes)):
                errors.append(f"{where}: scope_notes is missing required key '{key}'")
    return errors


def load_obligation_catalog(path: Path) -> ObligationCatalog:
    """Load and validate an obligation catalog, raising on the first problem."""

    errors = validate_obligation_catalog(path)
    if errors:
        raise ObligationCatalogError("\n".join(errors))
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    catalog_meta = raw["catalog"]
    controls = tuple(
        ObligationControl(
            control_id=entry["control_id"],
            title=entry["title"],
            section=entry["section"],
            machine_checkable=entry["machine_checkable"],
            rule_ids=tuple(entry["rule_ids"]),
            scope_notes=ScopeNotes(
                checked=entry["scope_notes"]["checked"],
                not_checked=entry["scope_notes"]["not_checked"],
            ),
            evidence=entry["evidence"],
        )
        for entry in raw["controls"]
    )
    return ObligationCatalog(
        id=catalog_meta["id"],
        version=catalog_meta["version"],
        name=catalog_meta["name"],
        jurisdiction=catalog_meta["jurisdiction"],
        source_url=catalog_meta["source_url"],
        disclaimer=catalog_meta["disclaimer"].strip(),
        controls=controls,
        path=path,
    )


def validate_catalog_rules(catalog: ObligationCatalog, known_rule_ids: set[str]) -> list[str]:
    """Return errors for catalog controls that reference unknown rules."""

    return [
        f"{catalog.path}: control '{control.control_id}' references unknown rule '{rule_id}'"
        for control in catalog.controls
        for rule_id in control.rule_ids
        if rule_id not in known_rule_ids
    ]

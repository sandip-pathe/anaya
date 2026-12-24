"""Tests for obligation catalogs and evidence reporting."""

import json
from pathlib import Path

from typer.testing import CliRunner

from anaya.cli.main import app
from anaya.engine.catalog import (
    ObligationCatalogError,
    load_obligation_catalog,
    validate_catalog_rules,
)
from anaya.engine.orchestrator import ScanOrchestrator, built_in_pack_paths
from anaya.engine.rule_loader import load_rule_pack
from anaya.reporter.evidence import (
    STATUS_NOT_CHECKED,
    STATUS_NO_SIGNAL,
    STATUS_SIGNAL,
    build_evidence_report,
    format_evidence_json,
    format_evidence_table,
)

CATALOG_PATH = Path("anaya/catalog/dpdp.yml")
DPDP_PACK_PATH = Path("anaya/packs/india/dpdp-privacy.yml")
SECRETS_PACK_PATH = Path("anaya/packs/generic/secrets-detection.yml")


def test_bundled_dpdp_catalog_loads_and_resolves_every_rule_id():
    catalog = load_obligation_catalog(CATALOG_PATH)
    assert catalog.id == "dpdp"
    known_rule_ids = set()
    for pack_path in built_in_pack_paths():
        known_rule_ids.update(rule.id for rule in load_rule_pack(pack_path).rules)
    assert validate_catalog_rules(catalog, known_rule_ids) == []
    machine_controls = [c for c in catalog.controls if c.machine_checkable]
    assert len(machine_controls) == 4
    assert all(c.rule_ids for c in machine_controls)


def test_catalog_rejects_rules_on_not_machine_checkable_control(tmp_path: Path):
    bad = tmp_path / "bad-catalog.yml"
    bad.write_text(
        "\n".join(
            [
                "catalog:",
                '  id: "test"',
                '  version: "1.0.0"',
                '  name: "Test"',
                '  jurisdiction: "Test"',
                '  source_url: "https://example.test"',
                '  disclaimer: "d"',
                "controls:",
                '  - control_id: "CTRL-1"',
                '    title: "t"',
                '    section: "s"',
                "    machine_checkable: false",
                '    rule_ids: ["ANAYA-SEC-001"]',
                "    scope_notes:",
                '      checked: "a"',
                '      not_checked: "b"',
                '    evidence: "e"',
                "",
            ]
        ),
        encoding="utf-8",
    )
    try:
        load_obligation_catalog(bad)
        raise AssertionError("expected ObligationCatalogError")
    except ObligationCatalogError as exc:
        assert "rule_ids" in str(exc)


def test_evidence_report_statuses_on_dirty_and_clean_fixtures():
    packs = [load_rule_pack(DPDP_PACK_PATH), load_rule_pack(SECRETS_PACK_PATH)]
    orchestrator = ScanOrchestrator(packs)
    loaded_rule_ids = {rule.id for rule in orchestrator.rules}
    catalog = load_obligation_catalog(CATALOG_PATH)

    dirty = orchestrator.scan_paths([Path("tests/fixtures/python/dirty/hardcoded_secret.py")])
    dirty_report = build_evidence_report(dirty, catalog, loaded_rule_ids)
    statuses = {control.control_id: control.status for control in dirty_report.controls}
    assert statuses["DPDP-CTRL-SEC-SECRETS"] == STATUS_SIGNAL
    assert statuses["DPDP-CTRL-RETENTION-ERASURE"] == STATUS_NOT_CHECKED
    secrets_control = dirty_report.controls[1]
    assert any(f.rule_id == "ANAYA-SEC-001" for f in secrets_control.findings)
    assert dirty_report.total_signals >= 1

    clean = orchestrator.scan_paths([Path("tests/fixtures/python/clean/security_matrix.py")])
    clean_report = build_evidence_report(clean, catalog, loaded_rule_ids)
    clean_statuses = {c.control_id: c.status for c in clean_report.controls}
    assert clean_statuses["DPDP-CTRL-SEC-SECRETS"] == STATUS_NO_SIGNAL
    assert clean_report.total_signals == 0


def test_evidence_report_json_serializes_and_table_disclaims():
    packs = [load_rule_pack(DPDP_PACK_PATH), load_rule_pack(SECRETS_PACK_PATH)]
    orchestrator = ScanOrchestrator(packs)
    loaded_rule_ids = {rule.id for rule in orchestrator.rules}
    catalog = load_obligation_catalog(CATALOG_PATH)
    summary = orchestrator.scan_paths([Path("tests/fixtures/python/dirty/hardcoded_secret.py")])
    report = build_evidence_report(summary, catalog, loaded_rule_ids)

    parsed = json.loads(format_evidence_json(report))
    assert parsed["catalog_id"] == "dpdp"
    assert parsed["disclaimer"]
    assert any(c["status"] == "signal" for c in parsed["controls"])

    table = format_evidence_table(report)
    assert "[signal] DPDP-CTRL-SEC-SECRETS" in table
    assert "not proof of compliance" in table
    assert "[not_checked] DPDP-CTRL-RETENTION-ERASURE" in table


def test_evidence_cli_reports_signals_and_exits_nonzero():
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "evidence",
            "tests/fixtures/python/dirty/hardcoded_secret.py",
            "--no-config",
            "--pack",
            "india/dpdp-privacy",
            "--pack",
            "generic/secrets-detection",
            "--no-color",
        ],
    )
    assert result.exit_code == 1
    assert "DPDP-CTRL-SEC-SECRETS" in result.output
    assert "not proof of compliance" in result.output


def test_evidence_cli_exits_zero_when_no_signals():
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "evidence",
            "tests/fixtures/python/clean/security_matrix.py",
            "--no-config",
            "--pack",
            "india/dpdp-privacy",
            "--pack",
            "generic/secrets-detection",
            "--no-color",
        ],
    )
    assert result.exit_code == 0
    assert "[no_signal]" in result.output

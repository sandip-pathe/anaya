from pathlib import Path

from anaya.engine.orchestrator import ScanOrchestrator
from anaya.engine.rule_loader import load_rule_pack


def test_dirty_fixture_triggers_secret_rules():
    pack = load_rule_pack(Path("anaya/packs/generic/secrets-detection.yml"))
    summary = ScanOrchestrator([pack]).scan_paths(
        [Path("tests/fixtures/python/dirty/hardcoded_secret.py")]
    )

    assert summary.total_violations >= 4
    assert summary.overall_status == "FAIL"


def test_clean_fixture_has_no_findings():
    pack = load_rule_pack(Path("anaya/packs/generic/secrets-detection.yml"))
    summary = ScanOrchestrator([pack]).scan_paths(
        [Path("tests/fixtures/python/clean/proper_secrets.py")]
    )

    assert summary.total_violations == 0
    assert summary.overall_status == "PASS"


def test_inline_rule_suppression_skips_specific_rule(tmp_path: Path):
    pack = load_rule_pack(Path("anaya/packs/generic/secrets-detection.yml"))
    source = tmp_path / "suppressed.py"
    source.write_text(
        'api_key = "anaya_test_secret_1234567890"  # noqa: ANAYA-SEC-001\n', encoding="utf-8"
    )

    summary = ScanOrchestrator([pack]).scan_paths([source])

    assert summary.total_violations == 0


def test_global_anaya_suppression_skips_all_rules(tmp_path: Path):
    pack = load_rule_pack(Path("anaya/packs/generic/secrets-detection.yml"))
    source = tmp_path / "suppressed.py"
    source.write_text('api_key = "anaya_test_secret_1234567890"  # noqa: anaya\n', encoding="utf-8")

    summary = ScanOrchestrator([pack]).scan_paths([source])

    assert summary.total_violations == 0


def test_anaya_ignore_suppression_skips_specific_rule(tmp_path: Path):
    pack = load_rule_pack(Path("anaya/packs/generic/secrets-detection.yml"))
    source = tmp_path / "suppressed.py"
    source.write_text(
        'api_key = "anaya_test_secret_1234567890"  # anaya: ignore ANAYA-SEC-001\n',
        encoding="utf-8",
    )

    summary = ScanOrchestrator([pack]).scan_paths([source])

    assert summary.total_violations == 0


def test_anaya_ignore_other_rule_does_not_suppress_target_rule(tmp_path: Path):
    pack = load_rule_pack(Path("anaya/packs/generic/secrets-detection.yml"))
    source = tmp_path / "suppressed.py"
    source.write_text(
        'api_key = "ABCDEFGHIJKLMNOPQRSTUVWXYZ123456"  # anaya: ignore ANAYA-SEC-002\n',
        encoding="utf-8",
    )

    summary = ScanOrchestrator([pack]).scan_paths([source])

    assert summary.total_violations == 1
    assert summary.results[0].violations[0].rule_id == "ANAYA-SEC-001"


def test_bare_anaya_ignore_suppresses_all_rules(tmp_path: Path):
    pack = load_rule_pack(Path("anaya/packs/generic/secrets-detection.yml"))
    source = tmp_path / "suppressed.py"
    source.write_text(
        'api_key = "ABCDEFGHIJKLMNOPQRSTUVWXYZ123456"  # anaya: ignore\n',
        encoding="utf-8",
    )

    summary = ScanOrchestrator([pack]).scan_paths([source])

    assert summary.total_violations == 0

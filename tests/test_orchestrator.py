from pathlib import Path

from anaya.engine.orchestrator import MAX_SOURCE_LINE_LENGTH, ScanOrchestrator
from anaya.engine.repo_config import DEFAULT_PACKS
from anaya.engine.rule_loader import load_rule_pack


def test_summary_includes_metadata_and_skipped_files(tmp_path: Path):
    pack = load_rule_pack(Path("anaya/packs/generic/secrets-detection.yml"))
    source = tmp_path / "source.py"
    ignored = tmp_path / "ignored.py"
    unsupported = tmp_path / "notes.txt"
    binary = tmp_path / "binary.py"

    source.write_text('api_key = "anaya_test_secret_1234567890"\n', encoding="utf-8")
    ignored.write_text('api_key = "anaya_test_secret_1234567890"\n', encoding="utf-8")
    unsupported.write_text("hello\n", encoding="utf-8")
    binary.write_bytes(b"abc\x00def")

    summary = ScanOrchestrator([pack]).scan_paths(
        [tmp_path],
        ignore=(ignored.name,),
        config_path="anaya.yml",
    )

    assert summary.config_path == "anaya.yml"
    assert summary.rules_checked == len(pack.rules)
    assert summary.pack_versions == {"generic/secrets-detection": "1.0.0"}
    assert summary.skipped_files["ignored"] == 1
    assert summary.skipped_files["unsupported"] == 1
    assert summary.skipped_files["binary"] == 1
    assert summary.total_files == 1
    assert summary.total_violations == 1


def test_ignored_rules_reduce_rules_checked_and_findings():
    pack = load_rule_pack(Path("anaya/packs/generic/secrets-detection.yml"))
    summary = ScanOrchestrator([pack]).scan_paths(
        [Path("tests/fixtures/python/dirty/hardcoded_secret.py")],
        ignored_rules=("ANAYA-SEC-001", "ANAYA-SEC-002", "ANAYA-SEC-003", "ANAYA-SEC-006"),
    )

    assert summary.rules_checked == len(pack.rules) - 4
    assert summary.total_violations == 0


def test_scan_languages_filters_files_and_rules(tmp_path: Path):
    pack = load_rule_pack(Path("anaya/packs/generic/secrets-detection.yml"))
    source = tmp_path / "source.py"
    source.write_text('api_key = "anaya_test_secret_1234567890"\n', encoding="utf-8")

    summary = ScanOrchestrator([pack]).scan_paths([tmp_path], languages=("javascript",))

    assert summary.total_files == 0
    assert summary.total_violations == 0
    assert summary.rules_checked == len(pack.rules)
    assert summary.skipped_files["language_filtered"] == 1


def test_scan_languages_filters_rule_set(tmp_path: Path):
    pack = load_rule_pack(Path("anaya/packs/generic/owasp-top10.yml"))
    source = tmp_path / "source.rs"
    source.write_text("fn main() {}\n", encoding="utf-8")

    summary = ScanOrchestrator([pack]).scan_paths([source], languages=("rust",))

    assert summary.total_files == 1
    assert summary.rules_checked == 0
    assert summary.total_violations == 0


def test_default_ignores_skip_vendored_and_minified_javascript(tmp_path: Path):
    source = tmp_path / "app.py"
    source.write_text("print('application code')\n", encoding="utf-8")
    (tmp_path / "node_modules" / "package").mkdir(parents=True)
    (tmp_path / "node_modules" / "package" / "index.js").write_text("// dependency\n")
    (tmp_path / "static" / "cdn").mkdir(parents=True)
    (tmp_path / "static" / "cdn" / "chart.js").write_text("// vendor bundle\n")
    (tmp_path / "vendor").mkdir()
    (tmp_path / "vendor" / "library.js").write_text("// vendored code\n")
    (tmp_path / "app.min.js").write_text("// minified code\n")
    (tmp_path / "app.bundle.js").write_text("// bundled code\n")

    summary = ScanOrchestrator([]).scan_paths([tmp_path])

    assert summary.total_files == 1
    assert summary.results[0].file_path.endswith("app.py")
    assert summary.skipped_files["ignored"] == 5


def test_scan_skips_files_with_extremely_long_lines(tmp_path: Path):
    source = tmp_path / "generated.js"
    source.write_text("x" * (MAX_SOURCE_LINE_LENGTH + 1), encoding="utf-8")

    summary = ScanOrchestrator([]).scan_paths([source])

    assert summary.total_files == 0
    assert summary.skipped_files["long_line"] == 1


def test_scan_paths_reports_discovery_and_per_file_progress(tmp_path: Path):
    (tmp_path / "first.py").write_text("print('first')\n", encoding="utf-8")
    (tmp_path / "second.py").write_text("print('second')\n", encoding="utf-8")
    progress_events: list[tuple[str, int, int]] = []

    summary = ScanOrchestrator([]).scan_paths(
        [tmp_path],
        progress_callback=lambda phase, completed, total: progress_events.append(
            (phase, completed, total)
        ),
    )

    assert summary.total_files == 2
    assert progress_events == [
        ("discovering", 0, 0),
        ("scanning", 0, 2),
        ("scanning", 1, 2),
        ("scanning", 2, 2),
        ("complete", 2, 2),
    ]


def test_scan_paths_reports_empty_scan_progress(tmp_path: Path):
    progress_events: list[tuple[str, int, int]] = []

    summary = ScanOrchestrator([]).scan_paths(
        [tmp_path / "missing-source-directory"],
        progress_callback=lambda phase, completed, total: progress_events.append(
            (phase, completed, total)
        ),
    )

    assert summary.total_files == 0
    assert progress_events == [
        ("discovering", 0, 0),
        ("scanning", 0, 0),
        ("complete", 0, 0),
    ]


def test_pack_status_tracks_warns_even_after_overall_fail():
    packs = [
        load_rule_pack(Path("anaya/packs").joinpath(*pack_id.split("/")).with_suffix(".yml"))
        for pack_id in DEFAULT_PACKS
    ]
    summary = ScanOrchestrator(packs).scan_paths(
        [Path("tests/fixtures/python/dirty/security_matrix.py")]
    )

    assert summary.overall_status == "FAIL"
    assert summary.by_pack["generic/secrets-detection"]["status"] == "FAIL"
    assert summary.by_pack["generic/owasp-top10"]["status"] == "WARN"
    assert summary.by_pack["generic/audit-logging"]["status"] == "WARN"


def test_scan_contents_uses_repo_relative_paths():
    pack = load_rule_pack(Path("anaya/packs/generic/secrets-detection.yml"))
    summary = ScanOrchestrator([pack]).scan_contents(
        [("src/app.py", 'api_key = "anaya_test_secret_1234567890"\n')]
    )

    assert summary.total_violations == 1
    assert summary.results[0].file_path == "src/app.py"
    assert summary.results[0].violations[0].file_path == "src/app.py"

import json
import os
import subprocess
import sys
from pathlib import Path

from typer.testing import CliRunner

import anaya.cli.main as cli_main
from anaya.cli.main import _console_safe_text, _scan_with_progress, app
from anaya.engine.orchestrator import ScanOrchestrator


def test_root_version_flag():
    runner = CliRunner()

    result = runner.invoke(app, ["--version"])

    assert result.exit_code == 0
    assert result.output.strip() == "anaya 1.1.3"


def test_console_safe_text_escapes_characters_legacy_windows_cannot_print():
    rendered = _console_safe_text("customer name: राम, amount: ₹500", encoding="cp1252")

    rendered.encode("cp1252")
    assert "customer name:" in rendered
    assert "\\u0930" in rendered
    assert "\\u20b9" in rendered


def test_scan_progress_uses_stderr_and_keeps_json_stdout_parseable():
    runner = CliRunner()

    result = runner.invoke(
        app,
        [
            "scan",
            "tests/fixtures/python/clean/security_matrix.py",
            "--no-config",
            "--format",
            "json",
            "--progress",
        ],
    )

    assert result.exit_code == 0
    assert json.loads(result.stdout)["total_files"] == 1
    assert "Scan finished (1 files)" in result.stderr


def test_scan_no_progress_suppresses_progress_display():
    runner = CliRunner()

    result = runner.invoke(
        app,
        [
            "scan",
            "tests/fixtures/python/clean/security_matrix.py",
            "--no-config",
            "--no-progress",
        ],
    )

    assert result.exit_code == 0
    assert result.stderr.strip() == ""


def test_scan_progress_reports_interrupt_and_returns_interrupt_exit_code(monkeypatch, tmp_path: Path):
    def interrupt_after_four_files(self, paths, *, progress_callback=None, **options):
        del self, paths, options
        assert progress_callback is not None
        progress_callback("scanning", 0, 10)
        progress_callback("scanning", 4, 10)
        raise KeyboardInterrupt

    monkeypatch.setattr(ScanOrchestrator, "scan_paths", interrupt_after_four_files)

    result = CliRunner().invoke(
        app,
        ["scan", str(tmp_path), "--no-config", "--progress", "--no-color"],
    )

    assert result.exit_code == 130
    assert "Scan interrupted after 4/10 files." in result.stderr


def test_scan_progress_prints_periodic_status_lines(capsys, monkeypatch):
    timestamps = iter([0.0, 0.0, 0.0, 6.0, 6.0])
    monkeypatch.setattr(cli_main, "monotonic", lambda: next(timestamps))

    class FakeScanner:
        def scan_paths(self, paths, *, progress_callback, **options):
            del paths, options
            progress_callback("discovering", 0, 0)
            progress_callback("scanning", 0, 10)
            progress_callback("scanning", 1, 10)
            progress_callback("complete", 10, 10)
            return "done"

    summary = _scan_with_progress(
        FakeScanner(), [], {}, force_terminal=False, no_color=True
    )
    captured = capsys.readouterr()

    assert summary == "done"
    assert "Finding source files..." in captured.err
    assert "Found 10 source files; scanning." in captured.err
    assert "Scanning files (1/10)" in captured.err
    assert "Scan finished (10 files)." in captured.err


def test_scan_progress_and_table_output_survive_legacy_windows_encoding(tmp_path: Path):
    source = tmp_path / "unicode_finding.py"
    source.write_text(
        'api_key = "anaya_test_secret_1234567890"  # \u0930\u093e\u092e \u20b9\n',
        encoding="utf-8",
    )
    environment = {**os.environ, "PYTHONIOENCODING": "cp1252"}

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "anaya.cli.main",
            "scan",
            str(source),
            "--no-config",
            "--pack",
            "generic/secrets-detection",
            "--progress",
        ],
        capture_output=True,
        check=False,
        cwd=Path(__file__).resolve().parents[1],
        env=environment,
        encoding="cp1252",
    )

    assert result.returncode == 1
    assert "ANAYA-SEC-001" in result.stdout
    assert "\\u0930" in result.stdout
    assert "\\u20b9" in result.stdout
    assert "Scan finished (1 files)" in result.stderr


def test_scan_output_creates_parent_directory(tmp_path: Path):
    runner = CliRunner()
    output_path = tmp_path / "reports" / "dirty.json"

    result = runner.invoke(
        app,
        [
            "scan",
            "tests/fixtures/python/dirty/hardcoded_secret.py",
            "--no-config",
            "--format",
            "json",
            "--output",
            str(output_path),
        ],
    )

    assert result.exit_code == 1
    assert output_path.exists()
    assert '"total_violations": 4' in output_path.read_text(encoding="utf-8")


def test_scan_uses_config_ignores(tmp_path: Path):
    fixture = Path("tests/fixtures/python/dirty/hardcoded_secret.py")
    config_path = tmp_path / "anaya.yml"
    config_path.write_text(
        "\n".join(
            [
                'version: "1"',
                "packs:",
                "  - id: generic/secrets-detection",
                "thresholds:",
                "  fail_on: CRITICAL",
                "  warn_on: HIGH",
                "ignore:",
                "  rules:",
                "    - ANAYA-SEC-001",
                "    - ANAYA-SEC-002",
                "    - ANAYA-SEC-003",
                "    - ANAYA-SEC-006",
                "",
            ]
        ),
        encoding="utf-8",
    )

    runner = CliRunner()
    result = runner.invoke(app, ["scan", str(fixture), "--config", str(config_path)])

    assert result.exit_code == 0
    assert "0 violation(s)" in result.output


def test_init_validate_and_list_commands(tmp_path: Path):
    runner = CliRunner()
    config_path = tmp_path / "anaya.yml"

    init_result = runner.invoke(app, ["init", "--path", str(config_path)])
    validate_result = runner.invoke(
        app,
        ["validate-pack", "anaya/packs/generic/secrets-detection.yml"],
    )
    list_result = runner.invoke(app, ["packs", "list"])

    assert init_result.exit_code == 0
    assert config_path.exists()
    assert "generic/audit-logging" in config_path.read_text(encoding="utf-8")
    assert validate_result.exit_code == 0
    assert "is valid" in validate_result.output
    assert list_result.exit_code == 0
    assert "generic/secrets-detection" in list_result.output
    assert "generic/audit-logging" in list_result.output


def test_scan_rejects_unknown_format():
    runner = CliRunner()

    result = runner.invoke(
        app,
        [
            "scan",
            "tests/fixtures/python/clean/proper_secrets.py",
            "--no-config",
            "--format",
            "xml",
        ],
    )

    assert result.exit_code != 0
    assert "format must be one of" in result.output


def test_scan_supports_machine_readable_m5_formats():
    runner = CliRunner()

    audit_result = runner.invoke(
        app,
        [
            "scan",
            "tests/fixtures/python/dirty/hardcoded_secret.py",
            "--no-config",
            "--format",
            "audit-json",
        ],
    )
    check_result = runner.invoke(
        app,
        [
            "scan",
            "tests/fixtures/python/dirty/hardcoded_secret.py",
            "--no-config",
            "--format",
            "check-run",
        ],
    )
    comment_result = runner.invoke(
        app,
        [
            "scan",
            "tests/fixtures/python/dirty/hardcoded_secret.py",
            "--no-config",
            "--format",
            "pr-comment",
        ],
    )

    assert audit_result.exit_code == 1
    assert '"tool": {' in audit_result.output
    assert check_result.exit_code == 1
    assert '"annotations": [' in check_result.output
    assert comment_result.exit_code == 1
    assert "## Anaya Policy Scan" in comment_result.output


def test_scan_pass_exit_code_and_no_findings_output():
    runner = CliRunner()

    result = runner.invoke(
        app,
        [
            "scan",
            "tests/fixtures/python/clean/security_matrix.py",
            "--no-config",
        ],
    )

    assert result.exit_code == 0
    assert "No findings." in result.output


def test_scan_invalid_config_exits_with_usage_error(tmp_path: Path):
    runner = CliRunner()
    config_path = tmp_path / "anaya.yml"
    config_path.write_text(
        "packs:\n  - generic/secrets-detection\nthresholds:\n  fail_on: EXTREME\n",
        encoding="utf-8",
    )

    result = runner.invoke(
        app,
        [
            "scan",
            "tests/fixtures/python/clean/security_matrix.py",
            "--config",
            str(config_path),
        ],
    )

    assert result.exit_code != 0
    assert "thresholds.fail_on" in result.output


def test_scan_diff_uses_changed_files(tmp_path: Path):
    runner = CliRunner()
    source = tmp_path / "source.py"

    subprocess.run(["git", "init", "-b", "main"], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"],
        cwd=tmp_path,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Test User"],
        cwd=tmp_path,
        check=True,
        capture_output=True,
    )
    source.write_text("print('clean')\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "initial"], cwd=tmp_path, check=True, capture_output=True)
    source.write_text('api_key = "anaya_test_secret_1234567890"\n', encoding="utf-8")

    result = runner.invoke(app, ["scan", str(tmp_path), "--no-config", "--diff", "HEAD"])

    assert result.exit_code == 1
    assert "ANAYA-SEC-001" in result.output


def test_scan_config_resolves_custom_pack_relative_to_config(tmp_path: Path):
    runner = CliRunner()
    pack_dir = tmp_path / "packs"
    pack_dir.mkdir()
    pack_path = pack_dir / "custom.yml"
    config_path = tmp_path / "anaya.yml"
    source_path = tmp_path / "service.py"

    pack_path.write_text(
        "\n".join(
            [
                "pack:",
                '  id: "custom/internal-policy"',
                '  version: "1.0.0"',
                '  name: "Internal Policy"',
                '  description: "User-authored policy pack"',
                "rules:",
                '  - id: "CUSTOM-001"',
                '    name: "No Debug Payment Bypass"',
                '    description: "Debug payment bypass must not be enabled."',
                "    type: pattern",
                "    severity: HIGH",
                "    languages: [python]",
                "    patterns:",
                "      - regex: 'debug_payment_bypass\\s*=\\s*True'",
                '    message: "Debug payment bypass enabled at line {line}."',
                '    fix_hint: "Remove the bypass flag."',
                "    tags: [custom]",
                "",
            ]
        ),
        encoding="utf-8",
    )
    config_path.write_text(
        "packs:\n  - packs/custom.yml\nthresholds:\n  fail_on: HIGH\n",
        encoding="utf-8",
    )
    source_path.write_text("debug_payment_bypass = True\n", encoding="utf-8")

    result = runner.invoke(app, ["scan", str(tmp_path), "--config", str(config_path)])

    assert result.exit_code == 1
    assert "CUSTOM-001" in result.output


def test_scan_llm_enabled_without_openai_key_warns_and_skips(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("ANAYA_OPENAI_API_KEY", "")
    runner = CliRunner()
    pack_dir = tmp_path / "packs"
    pack_dir.mkdir()
    pack_path = pack_dir / "llm.yml"
    config_path = tmp_path / "anaya.yml"
    source_path = tmp_path / "service.py"

    pack_path.write_text(
        "\n".join(
            [
                "pack:",
                '  id: "custom/llm"',
                '  version: "1.0.0"',
                '  name: "LLM"',
                '  description: "Optional LLM rules"',
                "rules:",
                '  - id: "CUSTOM-LLM-001"',
                '    name: "LLM Rule"',
                '    description: "Optional LLM policy review."',
                "    type: llm",
                "    severity: HIGH",
                "    languages: [python]",
                "    llm:",
                "      scope: file",
                '      prompt: "Decide whether the code violates this policy."',
                '    message: "LLM finding at line {line}."',
                '    fix_hint: "Fix the policy issue."',
                "",
            ]
        ),
        encoding="utf-8",
    )
    config_path.write_text(
        "packs:\n  - packs/llm.yml\nllm:\n  enabled: true\n",
        encoding="utf-8",
    )
    source_path.write_text("def transfer():\n    pass\n", encoding="utf-8")

    result = runner.invoke(app, ["scan", str(source_path), "--config", str(config_path)])

    assert result.exit_code == 0
    assert "ANAYA_OPENAI_API_KEY" in result.output
    assert "Rules checked: 0" in result.output
    assert "No findings." in result.output


def test_test_rule_runs_one_rule():
    runner = CliRunner()

    result = runner.invoke(
        app,
        [
            "test-rule",
            "--rule",
            "ANAYA-SEC-001",
            "--file",
            "tests/fixtures/python/dirty/security_matrix.py",
            "--no-config",
            "--format",
            "json",
        ],
    )

    assert result.exit_code == 1
    assert '"total_violations": 1' in result.output
    assert '"rule_id": "ANAYA-SEC-001"' in result.output
    assert '"rule_id": "ANAYA-SEC-002"' not in result.output


def test_test_rule_rejects_unknown_rule():
    runner = CliRunner()

    result = runner.invoke(
        app,
        [
            "test-rule",
            "--rule",
            "ANAYA-DOES-NOT-EXIST",
            "--file",
            "tests/fixtures/python/dirty/security_matrix.py",
            "--no-config",
        ],
    )

    assert result.exit_code != 0
    assert "Unknown rule" in result.output

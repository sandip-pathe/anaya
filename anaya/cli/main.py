"""Anaya CLI."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from time import monotonic
from typing import Optional

import typer
from rich.console import Console
from rich.progress import (
    BarColumn,
    Progress,
    SpinnerColumn,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
)

from anaya import __version__
from anaya.catalog import BUILT_IN_CATALOG_DIR
from anaya.config import load_settings
from anaya.engine.catalog import (
    ObligationCatalogError,
    load_obligation_catalog,
    validate_catalog_rules,
)
from anaya.engine.git_utils import GitDiffError, changed_files_since
from anaya.engine.orchestrator import (
    DEFAULT_IGNORES,
    ScanOrchestrator,
    built_in_pack_paths,
    resolve_pack_identifier,
)
from anaya.engine.repo_config import (
    DEFAULT_PACKS,
    RepositoryConfig,
    RepositoryConfigError,
    find_config,
    load_repository_config,
)
from anaya.engine.rule_loader import RulePackError, load_rule_pack, validate_rule_pack
from anaya.evals.corpus import CorpusError, load_golden_corpus
from anaya.evals.report import render_eval_json, render_eval_markdown, render_eval_table
from anaya.evals.runner import run_evaluation
from anaya.llm.judge import create_openai_judge
from anaya.reporter.audit_json import format_audit_json
from anaya.reporter.check_run import build_check_run_payloads
from anaya.reporter.evidence import (
    format_evidence_json,
    format_evidence_table,
    build_evidence_report,
)
from anaya.reporter.json_report import format_json
from anaya.reporter.pr_comment import format_pr_comment
from anaya.reporter.sarif import format_sarif
from anaya.reporter.table import format_table

app = typer.Typer(help="Policy-as-code compliance scanner.")
packs_app = typer.Typer(help="Inspect bundled rule packs.")
app.add_typer(packs_app, name="packs")


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"anaya {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(
        False,
        "--version",
        callback=_version_callback,
        is_eager=True,
        help="Show version and exit.",
    ),
) -> None:
    """Policy-as-code compliance scanner."""


@app.command()
def scan(
    path: Path = typer.Argument(Path("."), help="File or directory to scan."),
    pack: Optional[list[str]] = typer.Option(
        None,
        "--pack",
        "-p",
        help="Rule pack path or built-in id, e.g. generic/secrets-detection.",
    ),
    config: Optional[Path] = typer.Option(
        None,
        "--config",
        "-c",
        help="Path to anaya.yml. Auto-discovered when omitted.",
    ),
    no_config: bool = typer.Option(False, "--no-config", help="Ignore anaya.yml discovery."),
    output_format: str = typer.Option(
        "table",
        "--format",
        "-f",
        help="Output format: table, json, sarif, audit-json, check-run, or pr-comment.",
    ),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Write output to a file."),
    diff: Optional[str] = typer.Option(None, "--diff", help="Scan files changed since REF."),
    fail_on: Optional[str] = typer.Option(None, "--fail-on", help="Minimum severity that fails."),
    warn_on: Optional[str] = typer.Option(None, "--warn-on", help="Minimum severity that warns."),
    no_color: bool = typer.Option(False, "--no-color", help="Disable color output."),
    progress: bool = typer.Option(
        True,
        "--progress/--no-progress",
        help="Show scan progress (default: on).",
    ),
) -> None:
    """Scan a path with deterministic rule packs."""

    config_path, repo_config, orchestrator = _load_scan_context(path, pack, config, no_config)
    scan_paths = [path]
    if diff:
        diff_cwd = path if path.is_dir() else path.parent
        try:
            changed_paths = changed_files_since(diff, cwd=diff_cwd)
        except GitDiffError as exc:
            raise typer.BadParameter(str(exc)) from exc
        scan_paths = [
            changed_path if changed_path.is_absolute() else diff_cwd / changed_path
            for changed_path in changed_paths
        ]
    scan_options = {
        "fail_on": fail_on or repo_config.thresholds.fail_on,
        "warn_on": warn_on or repo_config.thresholds.warn_on,
        "ignore": DEFAULT_IGNORES + repo_config.ignore.paths,
        "ignored_rules": repo_config.ignore.rules,
        "languages": repo_config.languages,
        "config_path": str(config_path) if config_path else None,
    }
    if progress:
        summary = _scan_with_progress(
            orchestrator,
            scan_paths,
            scan_options,
            force_terminal=not sys.stderr.isatty(),
            no_color=no_color,
        )
    else:
        summary = orchestrator.scan_paths(scan_paths, **scan_options)

    rendered = _render(summary, output_format)
    _write_or_echo(rendered, output)

    raise typer.Exit(code=1 if summary.overall_status == "FAIL" else 0)


@app.command("test-rule")
def test_rule(
    rule_id: str = typer.Option(..., "--rule", help="Rule ID to run in isolation."),
    file: Path = typer.Option(..., "--file", help="Source file to scan with the selected rule."),
    pack: Optional[list[str]] = typer.Option(
        None,
        "--pack",
        "-p",
        help="Rule pack path or built-in id, e.g. generic/secrets-detection.",
    ),
    config: Optional[Path] = typer.Option(
        None,
        "--config",
        "-c",
        help="Path to anaya.yml. Auto-discovered when omitted.",
    ),
    no_config: bool = typer.Option(False, "--no-config", help="Ignore anaya.yml discovery."),
    output_format: str = typer.Option(
        "table",
        "--format",
        "-f",
        help="Output format: table, json, sarif, audit-json, check-run, or pr-comment.",
    ),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Write output to a file."),
    fail_on: Optional[str] = typer.Option(None, "--fail-on", help="Minimum severity that fails."),
    warn_on: Optional[str] = typer.Option(None, "--warn-on", help="Minimum severity that warns."),
    no_color: bool = typer.Option(False, "--no-color", help="Disable color output."),
) -> None:
    """Run one rule against one file for pack authoring and debugging."""

    config_path, repo_config, orchestrator = _load_scan_context(file, pack, config, no_config)
    if not any(rule.id == rule_id for rule in orchestrator.rules):
        raise typer.BadParameter(f"Unknown rule: {rule_id}")

    ignored_rules = tuple(rule.id for rule in orchestrator.rules if rule.id != rule_id)
    summary = orchestrator.scan_paths(
        [file],
        fail_on=(fail_on or repo_config.thresholds.fail_on),
        warn_on=(warn_on or repo_config.thresholds.warn_on),
        ignore=DEFAULT_IGNORES + repo_config.ignore.paths,
        ignored_rules=ignored_rules,
        languages=repo_config.languages,
        config_path=str(config_path) if config_path else None,
    )
    rendered = _render(summary, output_format)
    _write_or_echo(rendered, output)

    raise typer.Exit(code=1 if summary.overall_status == "FAIL" else 0)


@app.command("evidence")
def evidence(
    path: Path = typer.Argument(Path("."), help="File or directory to scan."),
    pack: Optional[list[str]] = typer.Option(
        None,
        "--pack",
        "-p",
        help="Rule pack path or built-in id, e.g. generic/secrets-detection.",
    ),
    config: Optional[Path] = typer.Option(
        None,
        "--config",
        "-c",
        help="Path to anaya.yml. Auto-discovered when omitted.",
    ),
    no_config: bool = typer.Option(False, "--no-config", help="Ignore anaya.yml discovery."),
    catalog: Optional[Path] = typer.Option(
        None,
        "--catalog",
        help="Obligation catalog YAML. Defaults to the bundled DPDP catalog.",
    ),
    output_format: str = typer.Option(
        "table",
        "--format",
        "-f",
        help="Output format: table or json.",
    ),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Write output to a file."),
    no_color: bool = typer.Option(False, "--no-color", help="Disable color output."),
    progress: bool = typer.Option(
        True,
        "--progress/--no-progress",
        help="Show scan progress (default: on).",
    ),
) -> None:
    """Scan a path and emit an obligation evidence report."""

    config_path, repo_config, orchestrator = _load_scan_context(path, pack, config, no_config)
    catalog_path = catalog if catalog is not None else BUILT_IN_CATALOG_DIR / "dpdp.yml"
    try:
        obligation_catalog = load_obligation_catalog(catalog_path)
    except ObligationCatalogError as exc:
        raise typer.BadParameter(str(exc)) from exc
    for error in validate_catalog_rules(
        obligation_catalog, {rule.id for rule in orchestrator.rules}
    ):
        typer.echo(error, err=True)

    scan_options = {
        "fail_on": repo_config.thresholds.fail_on,
        "warn_on": repo_config.thresholds.warn_on,
        "ignore": DEFAULT_IGNORES + repo_config.ignore.paths,
        "ignored_rules": repo_config.ignore.rules,
        "languages": repo_config.languages,
        "config_path": str(config_path) if config_path else None,
    }
    if progress:
        summary = _scan_with_progress(
            orchestrator,
            [path],
            scan_options,
            force_terminal=not sys.stderr.isatty(),
            no_color=no_color,
        )
    else:
        summary = orchestrator.scan_paths([path], **scan_options)
    report = build_evidence_report(
        summary,
        obligation_catalog,
        {rule.id for rule in orchestrator.rules},
    )
    normalized = output_format.lower()
    if normalized == "table":
        rendered = format_evidence_table(report)
    elif normalized == "json":
        rendered = format_evidence_json(report)
    else:
        raise typer.BadParameter("format must be one of: table, json")
    _write_or_echo(rendered, output)

    raise typer.Exit(code=1 if report.total_signals > 0 else 0)


@app.command("eval")
def eval_rule_quality(
    corpus_path: Path = typer.Argument(
        Path("evals/corpus"),
        help="Golden corpus directory containing manifest.yml.",
    ),
    pack: Optional[list[str]] = typer.Option(
        None,
        "--pack",
        "-p",
        help="Rule pack path or built-in id. Defaults to the built-in pack set.",
    ),
    output_format: str = typer.Option(
        "table",
        "--format",
        "-f",
        help="Output format: table, json, or markdown.",
    ),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Write output to a file."),
) -> None:
    """Measure per-rule precision and recall against the golden corpus."""

    try:
        pack_ids = tuple(pack) if pack else DEFAULT_PACKS
        pack_paths = [resolve_pack_identifier(item) for item in pack_ids]
        orchestrator = ScanOrchestrator.from_pack_paths(pack_paths)
    except (FileNotFoundError, RulePackError) as exc:
        raise typer.BadParameter(str(exc)) from exc

    known_rule_ids = {rule.id for rule in orchestrator.rules}
    try:
        corpus = load_golden_corpus(corpus_path, known_rule_ids)
    except CorpusError as exc:
        raise typer.BadParameter(str(exc)) from exc

    result = run_evaluation(corpus, orchestrator, known_rule_ids)
    corpus_id = corpus.name
    normalized = output_format.lower()
    if normalized == "table":
        rendered = render_eval_table(result, corpus_id)
    elif normalized == "json":
        rendered = render_eval_json(result)
    elif normalized == "markdown":
        rendered = render_eval_markdown(result, corpus_id)
    else:
        raise typer.BadParameter("format must be one of: table, json, markdown")
    _write_or_echo(rendered, output)


@app.command("init")
def init_config(
    path: Path = typer.Option(Path("anaya.yml"), "--path", help="Config path."),
) -> None:
    """Create a starter anaya.yml file."""

    if path.exists():
        raise typer.BadParameter(f"{path} already exists")
    path.write_text(
        "\n".join(
            [
                'version: "1"',
                "",
                "packs:",
                *[f"  - id: {pack_id}" for pack_id in DEFAULT_PACKS],
                "",
                "scan:",
                "  mode: diff",
                "  languages: []",
                "",
                "thresholds:",
                "  fail_on: CRITICAL",
                "  warn_on: HIGH",
                "",
                "ignore:",
                "  paths:",
                '    - "tests/**"',
                '    - "node_modules/**"',
                '    - "vendor/**"',
                "",
            ]
        ),
        encoding="utf-8",
    )
    typer.echo(f"Created {path}")


@app.command("validate-pack")
def validate_pack(path: Path) -> None:
    """Validate a rule pack YAML file."""

    errors = validate_rule_pack(path)
    if errors:
        for error in errors:
            typer.echo(error, err=True)
        raise typer.Exit(code=1)
    typer.echo(f"{path} is valid")


@packs_app.command("list")
def list_packs() -> None:
    """List bundled rule packs."""

    for path in built_in_pack_paths():
        pack = load_rule_pack(path)
        typer.echo(f"{pack.id} {pack.version} - {len(pack.rules)} rule(s)")


def _load_scan_context(
    path: Path,
    pack: Optional[list[str]],
    config: Optional[Path],
    no_config: bool,
) -> tuple[Path | None, RepositoryConfig, ScanOrchestrator]:
    config_path = None if no_config else (config if config is not None else find_config(path))
    try:
        repo_config = load_repository_config(config_path)
        pack_ids = tuple(pack) if pack else repo_config.packs
        pack_base_dir = None if pack else (config_path.parent if config_path else None)
        pack_paths = [resolve_pack_identifier(item, base_dir=pack_base_dir) for item in pack_ids]
        llm_judge, llm_warnings = _llm_judge_for_config(repo_config)
        orchestrator = ScanOrchestrator.from_pack_paths(
            pack_paths,
            llm_judge=llm_judge,
            llm_warnings=llm_warnings,
        )
    except (FileNotFoundError, RepositoryConfigError, RulePackError) as exc:
        raise typer.BadParameter(str(exc)) from exc
    return config_path, repo_config, orchestrator


def _llm_judge_for_config(repo_config: RepositoryConfig):
    if not repo_config.llm.enabled:
        return None, ()
    return create_openai_judge(load_settings())


def _write_or_echo(rendered: str, output: Path | None) -> None:
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered + "\n", encoding="utf-8")
    else:
        typer.echo(_console_safe_text(rendered))


def _scan_with_progress(
    orchestrator: ScanOrchestrator,
    paths: list[Path],
    scan_options: dict,
    *,
    force_terminal: bool,
    no_color: bool,
):
    """Show discovery and per-file scan progress on stderr."""

    console = Console(stderr=True, force_terminal=force_terminal, no_color=no_color)
    scan_state = {"phase": "discovering", "completed": 0, "total": 0}
    last_refresh = monotonic()
    last_status_line = last_refresh
    console.print("Finding source files...", markup=False)

    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            TimeElapsedColumn(),
            console=console,
            transient=False,
            redirect_stdout=False,
            redirect_stderr=False,
            refresh_per_second=4,
        ) as progress_display:
            task_id = progress_display.add_task("Finding source files", total=None)
            progress_display.refresh()

            def update_progress(phase: str, completed: int, total: int) -> None:
                nonlocal last_refresh, last_status_line
                scan_state.update(phase=phase, completed=completed, total=total)
                if phase == "discovering":
                    progress_display.update(task_id, description="Finding source files", total=None)
                elif phase == "scanning":
                    progress_display.update(
                        task_id,
                        description=f"Scanning files ({completed}/{total})",
                        completed=completed,
                        total=total,
                    )
                    if completed == 0:
                        console.print(f"Found {total} source files; scanning.", markup=False)
                elif phase == "complete":
                    progress_display.update(
                        task_id,
                        description=f"Scan finished ({completed} files)",
                        completed=completed,
                        total=total,
                    )
                    console.print(f"Scan finished ({completed} files).", markup=False)

                now = monotonic()
                if phase == "scanning" and completed > 0 and now - last_status_line >= 5:
                    console.print(f"Scanning files ({completed}/{total})", markup=False)
                    last_status_line = now
                if phase == "complete" or now - last_refresh >= 0.5:
                    progress_display.refresh()
                    last_refresh = now

            return orchestrator.scan_paths(paths, progress_callback=update_progress, **scan_options)
    except KeyboardInterrupt:
        if scan_state["phase"] == "discovering":
            console.print(
                "Scan interrupted during file discovery.", style="yellow", highlight=False
            )
        else:
            console.print(
                f"Scan interrupted after {scan_state['completed']}/{scan_state['total']} files.",
                style="yellow",
                highlight=False,
            )
        raise typer.Exit(code=130) from None


def _console_safe_text(text: str, encoding: str | None = None) -> str:
    """Return text that can be printed by the active console encoding."""

    console_encoding = encoding or getattr(sys.stdout, "encoding", None)
    if not console_encoding:
        return text
    try:
        text.encode(console_encoding)
    except UnicodeEncodeError:
        return text.encode(console_encoding, errors="backslashreplace").decode(console_encoding)
    return text


def _render(summary, output_format: str) -> str:
    normalized = output_format.lower()
    if normalized == "table":
        return format_table(summary)
    if normalized == "json":
        return format_json(summary)
    if normalized == "sarif":
        return format_sarif(summary)
    if normalized == "audit-json":
        return format_audit_json(summary)
    if normalized == "check-run":
        return json.dumps(build_check_run_payloads(summary), indent=2, ensure_ascii=False)
    if normalized == "pr-comment":
        return format_pr_comment(summary)
    raise typer.BadParameter(
        "format must be one of: table, json, sarif, audit-json, check-run, pr-comment"
    )


if __name__ == "__main__":
    app()

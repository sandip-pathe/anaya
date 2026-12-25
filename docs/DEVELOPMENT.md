# Developer Guide

This guide is for engineers working on Anaya itself: setting up the repo,
running checks, understanding the scan flow, and adding rules, scanners,
reporters, or catalog controls.

New to the product? Start with [PRD v2](PRD.md) and [Policy Pack Authoring](PACK_AUTHORING.md).

## Prerequisites

- Python 3.11 or newer
- Git
- Optional: `make` (the `Makefile` wraps the same commands)

## Local setup

```bash
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
```

On macOS/Linux:

```bash
python -m venv .venv
./.venv/bin/python -m pip install -e '.[dev]'
```

Optional extras:

- `.[llm]` — OpenAI-backed `type: llm` rules (off unless a repo opts in).
- `.[server]` — FastAPI GitHub App foundation and webhook worker.
- `.[dev]` already includes server, llm, pytest, coverage, jsonschema, and ruff.

Verify the install:

```bash
.\.venv\Scripts\anaya.exe --version
.\.venv\Scripts\anaya.exe packs list
```

`packs list` should show five generic packs plus `india/dpdp-privacy`.

## Everyday commands

```bash
python -m pytest
python -m pytest --cov          # branch coverage; fail_under = 80
python -m ruff check .
python -m ruff format .
```

`Makefile` targets: `install`, `test`, `coverage`, `lint`, `format`, `scan-fixtures`.

Useful CLI invocations from a checkout:

```bash
python -m anaya.cli.main scan . --no-config --format table
python -m anaya.cli.main scan . --no-config --pack india/dpdp-privacy --format table
python -m anaya.cli.main evidence . --format json
python -m anaya.cli.main eval --format table
python -m anaya.cli.main validate-pack anaya/packs/india/dpdp-privacy.yml
```

## Repository layout

| Path | Purpose |
| --- | --- |
| `anaya/cli/main.py` | Typer CLI: `scan`, `test-rule`, `evidence`, `init`, `validate-pack`, `packs list`; progress rendering and console-safe output. |
| `anaya/engine/models.py` | Frozen dataclasses: `RulePattern`, `Rule`, `RulePack`, `Violation`, `ScanResult`, `ScanSummary`; `SEVERITY_ORDER`, `SUPPORTED_LANGUAGES`, `RULE_TYPES`. |
| `anaya/engine/orchestrator.py` | `ScanOrchestrator`: file collection, ignore/language filtering, per-file routing, summary building, progress callback. |
| `anaya/engine/rule_loader.py` | YAML pack loading and validation (`load_rule_pack`, `validate_rule_pack`). |
| `anaya/engine/repo_config.py` | `anaya.yml` discovery and validation (`RepositoryConfig`, `DEFAULT_PACKS`). |
| `anaya/engine/scanners/pattern.py` | Regex scanner, language detection, suppression, redaction. |
| `anaya/engine/scanners/ast_scanner.py` | Python function-level AST scanner. |
| `anaya/engine/catalog.py` | Obligation catalog schema, validation, and loading. |
| `anaya/engine/git_utils.py` | Changed files since a Git ref for `--diff`. |
| `anaya/evals/` | Golden-corpus loader, evaluation runner, and precision/recall reports. |
| `anaya/packs/generic/*.yml` | Bundled generic packs (secrets, OWASP, PII, TLS, audit logging). |
| `anaya/packs/india/dpdp-privacy.yml` | Experimental India DPDP pack. |
| `anaya/catalog/dpdp.yml` | Bundled DPDP obligation catalog. |
| `anaya/reporter/*.py` | Output formats: table, JSON, SARIF, audit JSON, Check Run, PR comment, evidence. |
| `anaya/llm/` | Optional OpenAI judge and prompt/schema helpers. |
| `anaya/api/`, `anaya/worker/` | GitHub App foundation: FastAPI app, webhooks, HMAC security, PR scan worker. |
| `anaya/config.py` | `Settings` from environment variables (GitHub App, OpenAI, Redis). |
| `tests/` | pytest suite and fixtures under `tests/fixtures/{python,javascript}/{dirty,clean,edge}`. |
| `evals/` | Golden corpus (`evals/corpus/`) and generated `evals/QUALITY_REPORT.md`. |
| `docs/` | Docsify docs site, guides, runbooks, PRD, architecture. |

## How a scan works

1. **CLI** (`anaya/cli/main.py`) parses options and calls `_load_scan_context`:
   resolves `anaya.yml` unless `--no-config`, resolves packs (`--pack` overrides
   config), and builds the optional LLM judge only when `llm.enabled: true`.
2. **`ScanOrchestrator.scan_paths`** (`anaya/engine/orchestrator.py`) emits
   `discovering`, collects files with `DEFAULT_IGNORES` plus configured
   `ignore.paths`, filters by `languages`, then scans each file.
3. Files with a source line longer than `MAX_SOURCE_LINE_LENGTH` (20,000 chars)
   are skipped and counted under `skipped_files.long_line`. Files over
   `MAX_FILE_SIZE_BYTES` (1,000,000) are skipped during collection.
4. **`_scan_one`** routes each active rule by `type`:
   - `pattern` → `PatternScanner` (regex over text; Python, JS, TS, and other
     supported suffixes; redacts matched secrets; honors inline suppression)
   - `ast` → `AstScanner` (Python only; top-level functions; function-name and
     required-call regex checks)
   - `llm` → optional `LlmJudgeProtocol` judge; failures become warnings, not
     violations
5. **`ScanSummary`** aggregates results, severity counts, per-pack status,
   warnings, skipped files, and `overall_status` (`FAIL` when any violation meets
   `fail_on`, `WARN` when it meets `warn_on`).
6. **Reporter** renders the summary. `--format` accepts `table`, `json`, `sarif`,
   `audit-json`, `check-run`, or `pr-comment`; `--output` writes to a file.
7. **Exit code**: `1` when `overall_status == "FAIL"`, otherwise `0`.

Output contract: reports go to stdout or `--output`; progress and warnings go
to stderr. Keep machine-readable formats parseable on stdout.

## `anaya.yml`

`anaya scan` discovers `anaya.yml` from the scanned path or its parents.
`--config PATH` selects one explicitly; `--no-config` ignores discovery.

```yaml
version: "1"
packs:
  - id: generic/secrets-detection
  - ./policies/internal-payments.yml
scan:
  mode: diff            # diff | full
  languages: [python, javascript]
thresholds:
  fail_on: CRITICAL
  warn_on: HIGH
ignore:
  paths: ["tests/**", "node_modules/**"]
  rules: [ANAYA-SEC-006]
llm:
  enabled: false
```

Validation rejects unknown packs, malformed YAML, unsupported languages,
invalid severities, and `ignore.rules` entries that do not match a loaded rule.

## Core models

- `Rule`: id, name, description, type (`pattern` | `ast` | `llm`), severity,
  languages, message, fix_hint, references, tags, enabled, pack_id,
  pack_version, patterns, raw.
- `Violation`: rule_id, rule_name, severity, file_path, line_number, end_line,
  column, snippet, message, fix_hint, references, pack_id, confidence.
- `ScanSummary`: total_files, total_violations, by_severity, by_pack,
  overall_status, scan_duration_ms, results, rules_checked, skipped_files,
  config_path, pack_versions, warnings.

Severities, lowest to highest: `INFO`, `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`.

## Adding things

### A new rule or pack

Follow [Policy Pack Authoring](PACK_AUTHORING.md). Every rule needs a dirty
fixture, a clean fixture, and an edge case; bundled packs also need expected
rule IDs asserted in fixture tests.

### A new scanner type

1. Add the rule type to `RULE_TYPES` in `anaya/engine/models.py`.
2. Extend `rule_loader.py` validation (see `_validate_ast_rule` and
   `_validate_llm_rule`).
3. Implement scanner mechanics under `anaya/engine/scanners/`.
4. Route it in `ScanOrchestrator._scan_one`.
5. Return standard `Violation` objects so every reporter keeps working.
6. Add fixtures and unit tests.

### A new reporter

1. Accept `ScanSummary` (and a catalog for evidence-style reports).
2. Keep rendering pure and side-effect free.
3. Wire a `--format` branch in `anaya/cli/main.py` (`_render`) if user-facing.
4. Add contract tests in `tests/test_reporters.py` (or the matching test file).

### A new catalog control

See [Obligation Catalog and Evidence](OBLIGATION_CATALOG.md). Catalog controls
reference existing rule IDs and must state both `checked` and `not_checked`
scope notes.

### A new CLI command

Add a Typer command in `anaya/cli/main.py`. Keep progress on stderr, keep
reports on stdout or `--output`, and reuse `_load_scan_context` so pack and
config behavior stays consistent.

## Testing

- Run the full suite with `python -m pytest`; CI runs `ruff check .` and
  `pytest --cov` on Python 3.11.
- Fixtures live in `tests/fixtures/python/{dirty,clean,edge}` and
  `tests/fixtures/javascript/{dirty,clean}`.
- Scanner tests: `test_pattern_scanner.py`, `test_ast_scanner.py`,
  `test_orchestrator.py`.
- Pack and config tests: `test_rule_loader.py`, `test_repo_config.py`,
  `test_generic_packs.py`, `test_india_dpdp_pack.py`, `test_external_packs.py`.
- CLI and reporter tests: `test_cli.py`, `test_reporters.py`.
- Catalog and evidence tests: `test_catalog_evidence.py`.
- Evaluation tests: `test_evals.py`; corpus lives in `evals/corpus/` and the
  generated quality report in `evals/QUALITY_REPORT.md`. Run
  `anaya eval --format table` after changing rules.
- LLM and GitHub App tests: `test_llm_judge.py`, `test_api_*.py`,
  `test_worker_pr_scan.py`.

Use `anaya test-rule --rule RULE_ID --file FILE` while debugging a single rule:
it runs one rule against one file through the same engine path as `scan`.

## Debugging tips

- Add `--no-config` to isolate behavior from `anaya.yml`.
- Use `--format json` for machine-readable inspection; warnings stay on stderr.
- Use `--no-progress` to remove progress rendering from output.
- `anaya scan` and `anaya evidence` return exit code 1 when status is `FAIL` or
  when signals exist, which is expected during manual checks.

## Conventions

- Keep deterministic scanner behavior; LLM rules stay opt-in (`llm.enabled: true`).
- Do not change scanner rule behavior or the DPDP pack as part of unrelated changes.
- Do not hardcode policy behavior in Python when YAML can express it.
- Never commit secrets, private keys, or `.env` files.
- Version lives in both `pyproject.toml` and `anaya/__init__.py`; keep them equal.
- Add or update tests for behavior changes and run `ruff check .` before a PR.

## Docs workflow

Docs are Markdown files in `docs/` rendered by Docsify at
https://sandip-pathe.github.io/anaya/docs/ (deployed with the landing page by `.github/workflows/pages.yml`).
When you add a doc:

1. Put it in `docs/` with relative links to sibling pages (not `docs/...`).
2. Add it to `docs/_sidebar.md` and the docs map in `docs/README.md`.
3. Link it from `README.md` if it is a top-level guide.

See also: [Technical Architecture](TECHNICAL_ARCHITECTURE.md),
[CLI Reference](CLI_REFERENCE.md), [PyPI Release](PYPI_RELEASE.md).

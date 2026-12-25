# Anaya

Anaya is the **DPDP compliance engine for Indian engineering teams**: a local-first, open-source CLI that maps Digital Personal Data Protection obligations to code — finding violations, gating merges, and producing auditor-facing evidence — with published, measured rule quality. See [docs/PRD.md](docs/PRD.md) for the current product direction.

- **CLI** (`anaya scan`): local and CI usage, offline deterministic scans, OSS under AGPL-3.0-or-later.
- **Landing page**: https://sandip-pathe.github.io/anaya/
- **Docs**: https://sandip-pathe.github.io/anaya/docs/ — PRD, guides, architecture, release and deployment runbooks.
- **GitHub App**: FastAPI foundation for PR checks, annotations, and optional SARIF upload (frozen until the CLI/evidence loop is real).

Findings are engineering signals for a human DPO or auditor — not legal advice or a compliance verdict.

## Current Scope

- Load rule packs from YAML
- Load built-in or user-authored external policy packs
- Run deterministic pattern rules against source files
- Emit table, JSON, or SARIF-style output from the CLI
- Ship five generic OSS packs for secrets, OWASP, PII handling, TLS, and audit logging
- Include an experimental India DPDP privacy pack for early policy-pack testing
- Cover 29 built-in rules with Python and JavaScript fixture tests
- Provide a FastAPI GitHub App foundation with webhook verification, PR scanning, Check Run updates, and optional SARIF upload
- Support optional OpenAI-backed `type: llm` rules, disabled by default and guarded by repository opt-in

## Quick Start

```bash
python -m venv .venv
.\.venv\Scripts\python -m pip install -e .[dev]
anaya scan . --no-config --format table
```

Scans show file-discovery and per-file progress on stderr by default. Use
`--no-progress` to turn it off. Long scans also print a short status line every
few seconds so progress stays visible in terminals that do not redraw live bars
reliably. Reports remain on stdout or in the file selected with `--output`.

By default, Anaya skips common dependency and generated-code paths such as
`node_modules`, `vendor`, `static/cdn`, minified JavaScript, and bundled
JavaScript. Files containing a source line longer than 20,000 characters are
also skipped and listed under `skipped_files.long_line` in machine-readable
reports.

For CLI-only usage from PyPI, install the base package. Server/GitHub App
dependencies are optional:

```bash
pipx install anaya
pip install "anaya[server,llm]"
```

Without installing the console script:

```bash
python -m anaya.cli.main scan . --no-config --format json
```

## Commands

```bash
anaya scan PATH
anaya scan PATH --diff HEAD~1
anaya scan PATH --format sarif -o anaya.sarif
anaya scan PATH --format audit-json
anaya scan PATH --format check-run
anaya test-rule --rule ANAYA-SEC-001 --file app.py
anaya evidence . --format table
anaya eval --format table
anaya init
anaya validate-pack anaya\packs\generic\secrets-detection.yml
anaya validate-pack anaya\packs\india\dpdp-privacy.yml
anaya packs list
```

Custom packs are first-class:

```bash
anaya scan . --pack path\to\my-policy-pack.yml
```

Pack paths in `anaya.yml` are resolved relative to the config file.

Diff scans are supported for local Git worktrees:

```bash
anaya scan . --diff origin/main
anaya scan . --no-progress
```

## Repository Config

`anaya scan` auto-discovers `anaya.yml` from the scanned path or its parents.
Use `--config path\to\anaya.yml` to choose a specific config file.

Repository config can choose packs, thresholds, ignored paths, ignored rule IDs, and language filters:

```yaml
scan:
  languages: [python, javascript]

ignore:
  rules:
    - ANAYA-SEC-006
```

Configured packs, thresholds, languages, and ignored rule IDs are validated before scanning.

Optional OpenAI-backed rules require explicit repository opt-in:

```yaml
llm:
  enabled: true
```

LLM rules are skipped with a warning when OpenAI is not configured. See
`docs/LLM_RULES.md` for the rule schema, safety limits, and data-handling notes.

## CLI vs GitHub App

The CLI and GitHub App intentionally ship as different surfaces over the same
engine:

- CLI: installed with the base `anaya` package; no hosted GitHub App runtime
  dependencies are needed.
- GitHub App/server: install with `anaya[server]`; add `anaya[llm]` only when
  hosted LLM rules should run.
- Railway/Docker: installs `.[server,llm]` because the hosted app needs FastAPI,
  GitHub API dependencies, Uvicorn, and optional OpenAI support.

## Status

Engine models, rule loader, pattern and Python AST scanners, repository config, reporters, tested generic packs, OSS CLI, in-process GitHub App PR scanning, and optional OpenAI-backed LLM judging are present. The GitHub App is demoted in PRD v2 until the CLI and evidence loop are real; Redis/Celery hosted queueing, retry hardening, and JavaScript AST scanning are not wired yet. Current priorities are the DPDP obligation catalog, evidence export, PII dataflow analysis, and measured rule quality — see [docs/PRD.md](docs/PRD.md).

## Development

```bash
python -m pip install -e .[dev]
python -m pytest
python -m pytest --cov
python -m ruff check .
```

The same commands are wrapped in the repository `Makefile` for contributors who have `make` installed.

## Docs

Full docs are published on GitHub Pages: https://sandip-pathe.github.io/anaya/docs/ (Docsify site in `docs/`, deployed with the landing page by `.github/workflows/pages.yml`; repository Pages source is GitHub Actions).

- [Quickstart](https://sandip-pathe.github.io/anaya/docs/#/QUICKSTART)
- [CLI Reference](https://sandip-pathe.github.io/anaya/docs/#/CLI_REFERENCE)
- [Bundled Packs](https://sandip-pathe.github.io/anaya/docs/#/PACKS)
- [PRD v2](https://sandip-pathe.github.io/anaya/docs/#/PRD)
- [Technical Architecture](https://sandip-pathe.github.io/anaya/docs/#/TECHNICAL_ARCHITECTURE)
- [Developer Guide](https://sandip-pathe.github.io/anaya/docs/#/DEVELOPMENT)
- [Policy Pack Authoring](https://sandip-pathe.github.io/anaya/docs/#/PACK_AUTHORING)
- [Obligation Catalog and Evidence](https://sandip-pathe.github.io/anaya/docs/#/OBLIGATION_CATALOG)
- [LLM Rules](https://sandip-pathe.github.io/anaya/docs/#/LLM_RULES)
- [GitHub Actions](https://sandip-pathe.github.io/anaya/docs/#/GITHUB_ACTION)
- [PyPI Release](https://sandip-pathe.github.io/anaya/docs/#/PYPI_RELEASE)

# AGENTS.md

Guidance for coding agents working in this repository.

Anaya is a policy-pack-agnostic compliance-as-code engine: one deterministic engine with an OSS CLI (`anaya scan`) and a FastAPI GitHub App foundation. License: AGPL-3.0-or-later. Requires Python >= 3.11.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
```

Optional extras: `server` (FastAPI GitHub App), `llm` (OpenAI-backed `type: llm` rules, disabled by default).

## Checks

```powershell
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\python -m ruff check .
.\.venv\Scripts\python -m ruff format --check .
```

Or `make test`, `make lint`, `make coverage` where `make` is available. CI runs Ruff and pytest (`.github/workflows/ci.yml`).

## Layout

- `anaya/cli/` — Typer CLI entry point (`anaya = anaya.cli.main:app`)
- `anaya/engine/` — scan orchestrator, pattern/AST scanners, discovery and filtering
- `anaya/packs/` — built-in YAML policy packs: `generic/` (secrets, OWASP, PII, TLS, audit logging) and experimental `india/` (DPDP)
- `anaya/reporter/` — table, JSON, SARIF, audit-json, and check-run outputs
- `anaya/api/`, `anaya/worker/`, `anaya/llm/` — GitHub App foundation, webhook worker, optional LLM rules
- `tests/` — pytest suite, including `tests/fixtures/python/{clean,dirty}` rule fixtures
- `docs/` — architecture, pack authoring, GitHub App/Actions, LLM rules, PyPI release runbook

## Conventions

- Keep deterministic scanner behavior; LLM rules stay opt-in (`llm.enabled: true`).
- Rule packs use one YAML schema for built-in and user-authored packs; each rule needs a dirty fixture, a clean fixture, and an edge case (see `docs/PACK_AUTHORING.md`).
- Progress output goes to stderr; reports (table/JSON/SARIF/etc.) go to stdout or `--output` and must stay valid machine-readable output.
- Do not change scanner rule behavior or the DPDP pack as part of unrelated changes.
- Never commit secrets, private keys, or `.env` files.

## Release

Version lives in both `pyproject.toml` and `anaya/__init__.py`; keep them equal. Follow `docs/PYPI_RELEASE.md`: build the wheel, run `twine check`, smoke-test in a clean venv, tag `v<VERSION>`, and create a GitHub Release. `.github/workflows/publish.yml` publishes to PyPI via trusted publishing on the `pypi` environment.

# Quickstart

Get from install to a real finding in your own repository in a few minutes.

## Install

```bash
pipx install anaya
```

Or with pip:

```bash
pip install anaya
```

The base package is the CLI and scan engine. Optional extras:

- `pip install "anaya[llm]"` — OpenAI-backed `type: llm` rules (off unless a repo opts in).
- `pip install "anaya[server,llm]"` — FastAPI GitHub App foundation.

Without installing the console script:

```bash
python -m anaya.cli.main scan . --no-config --format table
```

## First scan

Run the default packs (secrets, OWASP, PII handling, TLS, audit logging) on your repo:

```bash
anaya scan . --no-config --format table
```

Run the experimental India DPDP pack:

```bash
anaya scan . --no-config --pack india/dpdp-privacy --format table
```

Read the table output from top to bottom:

- summary header: violation count, overall status, files scanned, rules checked, pack versions
- findings: severity, `file:line`, rule ID and name, message, matching snippet, fix hint

## Exit codes

| Code | Meaning |
| --- | --- |
| `0` | Scan completed without reaching `fail_on` (default `CRITICAL`). |
| `1` | `overall_status` is `FAIL` (a violation met `fail_on`), or `anaya evidence` found at least one signal. |
| `130` | Scan interrupted with Ctrl+C. |

Use `--fail-on` and `--warn-on` (or `anaya.yml`) to change thresholds.

## Progress and output streams

- Reports (table, JSON, SARIF, audit JSON, Check Run, PR comment, evidence) go to stdout or the file passed with `--output`.
- Progress goes to stderr and is on by default. Use `--no-progress` to turn it off. Machine-readable reports stay parseable on stdout.
- Files over 1 MB, files with a source line longer than 20,000 characters, dependency/vendor directories (`node_modules`, `vendor`, `dist`, `build`, …), and unsupported extensions are skipped.

## Configuration

Create a starter `anaya.yml` in your repository:

```bash
anaya init
```

`anaya scan` auto-discovers `anaya.yml` from the scanned path or its parents. Use `--config PATH` to select one, `--no-config` to ignore it.

```yaml
version: "1"
packs:
  - id: generic/secrets-detection
  - id: india/dpdp-privacy
  - ./policies/internal-payments.yml
scan:
  languages: [python, javascript]
thresholds:
  fail_on: CRITICAL
  warn_on: HIGH
ignore:
  paths: ["tests/**"]
  rules: [ANAYA-SEC-006]
llm:
  enabled: false
```

## Common commands

```bash
# scan only files changed since a Git ref
anaya scan . --diff origin/main

# machine-readable outputs
anaya scan . --no-config --format json
anaya scan . --no-config --format sarif -o anaya.sarif
anaya scan . --no-config --format audit-json -o anaya-audit.json

# debug one rule against one file
anaya test-rule --rule DPDP-DATA-001 --file api/kyc.py --pack india/dpdp-privacy

# obligation evidence report (DPDP catalog)
anaya evidence . --format table
anaya evidence . --format json -o evidence.json

# validate a pack and list bundled packs
anaya validate-pack anaya/packs/india/dpdp-privacy.yml
anaya packs list
```

## Evidence report

`anaya evidence` joins a scan with an obligation catalog (`anaya/catalog/dpdp.yml` by default) and reports each control as:

- `signal` — a rule fired; review the finding
- `no_signal` — no rule fired; absence of pattern evidence, not proof of compliance
- `not_checked` — not machine-checkable, or none of its rules are loaded

See [Obligation Catalog and Evidence](OBLIGATION_CATALOG.md).

## LLM rules

LLM rules are off by default. Enable per repository with `llm.enabled: true` and `ANAYA_OPENAI_API_KEY`. Deterministic scans never need an LLM and run offline. See [LLM Rules](LLM_RULES.md).

## In CI

See [GitHub Actions](GITHUB_ACTION.md) for the workflow that runs the CLI and uploads SARIF to GitHub Code Scanning.

## Scope

Findings are engineering signals for a human DPO or auditor — not legal advice, not a certification, and not a compliance verdict. Anaya is not a SAST or dependency scanner; it complements them.

Next: [CLI Reference](CLI_REFERENCE.md) · [Bundled Packs](PACKS.md) · [Policy Pack Authoring](PACK_AUTHORING.md).

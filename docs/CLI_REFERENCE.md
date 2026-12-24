# CLI Reference

`anaya` is the command-line entry point (`anaya = anaya.cli.main:app`).

```bash
anaya --version
anaya --help
```

## Commands

| Command | Purpose |
| --- | --- |
| `anaya scan [PATH]` | Scan a file or directory with rule packs. |
| `anaya test-rule` | Run one rule against one file. |
| `anaya evidence [PATH]` | Scan and emit an obligation evidence report. |
| `anaya eval [CORPUS]` | Measure per-rule precision and recall on the golden corpus. |
| `anaya init` | Create a starter `anaya.yml`. |
| `anaya validate-pack PATH` | Validate a rule pack YAML file. |
| `anaya packs list` | List bundled rule packs and rule counts. |

## `anaya scan`

```bash
anaya scan [PATH] [OPTIONS]
```

| Option | Default | Description |
| --- | --- | --- |
| `PATH` | `.` | File or directory to scan. |
| `--pack`, `-p` | config packs or default packs | Pack path or built-in id (for example `generic/secrets-detection`, `india/dpdp-privacy`). Repeatable. Overrides `anaya.yml` packs. |
| `--config`, `-c` | auto-discovered | Path to `anaya.yml`. |
| `--no-config` | off | Ignore `anaya.yml` discovery. |
| `--format`, `-f` | `table` | One of `table`, `json`, `sarif`, `audit-json`, `check-run`, `pr-comment`. |
| `--output`, `-o` | stdout | Write the rendered report to a file (UTF-8). |
| `--diff REF` | none | Scan only files changed since the Git ref. |
| `--fail-on SEV` | config or `CRITICAL` | Minimum severity that fails the scan. |
| `--warn-on SEV` | config or `HIGH` | Minimum severity that warns. |
| `--no-color` | off | Disable color in output. |
| `--progress` / `--no-progress` | progress on | Show or hide progress on stderr. |

Severities: `INFO`, `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`.

Exit codes: `0` when status is not `FAIL`; `1` when `overall_status == "FAIL"`; `130` on Ctrl+C.

### Default packs

When no `--pack` is passed and no `anaya.yml` exists:

- `generic/secrets-detection`
- `generic/owasp-top10`
- `generic/pii-handling`
- `generic/tls-encryption`
- `generic/audit-logging`

The India DPDP pack (`india/dpdp-privacy`) is opt-in.

### Files and languages

Supported extensions: `.py`, `.js`, `.jsx`, `.ts`, `.tsx`, `.java`, `.go`, `.rb`, `.rs`.

Skipped by default: `.git`, `.venv`, `venv`, `env`, `node_modules`, `vendor`, `third_party`, `static/cdn`, `dist`, `build`, minified/bundled JavaScript (`*.min.js`, `*.bundle.js`), `*.generated.*`. Files larger than 1,000,000 bytes are skipped, and files with a source line longer than 20,000 characters are skipped and counted in `skipped_files.long_line` in machine-readable reports.

`scan.languages` in `anaya.yml` limits scanning to selected languages.

### Suppression

Inline suppression works per line:

```python
api_key = "..."  # anaya: ignore ANAYA-SEC-001
secret = "..."   # anaya: ignore              (suppresses all rules on this line)
token = "..."    # noqa: ANAYA-SEC-006
value = "..."    # noqa                       (suppresses all rules on this line)
```

Rule packs can also define `exclude_patterns` per pattern.

### Redaction

Rules tagged `secrets`, `passwords`, `private-key`, `pii`, or `privacy` replace the matched text with `[REDACTED]` in the snippet and in the `{match}` template value.

### Output formats

- `table` — human-readable summary and findings.
- `json` — structured scan summary and results.
- `sarif` — SARIF 2.1.0 for GitHub Code Scanning upload.
- `audit-json` — audit-oriented JSON output.
- `check-run` — JSON payloads for GitHub Check Run annotations.
- `pr-comment` — Markdown PR comment.

Machine-readable output stays valid on stdout; progress is written to stderr.

## `anaya test-rule`

```bash
anaya test-rule --rule RULE_ID --file FILE [OPTIONS]
```

| Option | Description |
| --- | --- |
| `--rule` | Rule ID to run in isolation (required). |
| `--file` | Source file to scan with the selected rule (required). |
| `--pack`, `-p` | Pack path or built-in id. Repeatable. |
| `--config`, `-c` / `--no-config` | Config selection. |
| `--format`, `-f` | Same formats as `scan` (default `table`). |
| `--output`, `-o` | Write output to a file. |
| `--fail-on`, `--warn-on`, `--no-color` | Same as `scan`. |

Runs one rule against one file through the same engine path as `scan`. Useful for debugging pack regexes, suppression, and snippets.

## `anaya evidence`

```bash
anaya evidence [PATH] [OPTIONS]
```

| Option | Default | Description |
| --- | --- | --- |
| `PATH` | `.` | File or directory to scan. |
| `--pack`, `-p` | config packs or default packs | Pack path or built-in id. Repeatable. |
| `--config`, `-c` / `--no-config` | auto-discovered | Config selection. |
| `--catalog` | bundled `anaya/catalog/dpdp.yml` | Obligation catalog YAML. |
| `--format`, `-f` | `table` | `table` or `json`. |
| `--output`, `-o` | stdout | Write output to a file. |
| `--no-color` | off | Disable color. |

Exit codes: `1` when the report has at least one `signal` status or a catalog control references an unknown rule; otherwise `0`. See [Obligation Catalog and Evidence](OBLIGATION_CATALOG.md).

## `anaya eval`

```bash
anaya eval [CORPUS] [OPTIONS]
```

Measures per-rule line-level precision and recall against a golden corpus (`manifest.yml` with hand-labeled expectations).

| Option | Default | Description |
| --- | --- | --- |
| `CORPUS` | `evals/corpus` | Golden corpus directory containing `manifest.yml`. |
| `--pack`, `-p` | built-in pack set | Pack path or built-in id. Repeatable. |
| `--format`, `-f` | `table` | `table`, `json`, or `markdown`. |
| `--output`, `-o` | stdout | Write output to a file. |

See the generated report at `evals/QUALITY_REPORT.md` and the developer guide for corpus layout.

## `anaya init`

```bash
anaya init [--path anaya.yml]
```

Writes a starter config with the default packs, `scan.mode: diff`, `fail_on: CRITICAL`, `warn_on: HIGH`, and common ignore paths. Fails if the file already exists.

## `anaya validate-pack PATH`

Validates a pack YAML file against the pack schema. Prints `PATH is valid` or prints errors to stderr and exits `1`.

## `anaya packs list`

Lists bundled packs with version and rule count, for example:

```text
generic/secrets-detection 1.0.0 - 6 rule(s)
india/dpdp-privacy 0.1.1 - 5 rule(s)
```

## `anaya.yml` reference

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

- `packs` — non-empty list of built-in ids or relative pack paths (resolved relative to the config file).
- `scan.mode` — `diff` or `full` (parsed and validated; `--diff` controls diff scans on the CLI).
- `scan.languages` — subset of `python`, `javascript`, `typescript`, `java`, `go`, `ruby`, `rust`.
- `thresholds` — severities for fail and warn.
- `ignore.paths` — glob patterns; `ignore.rules` — rule IDs that must exist in loaded packs.
- `llm.enabled` — boolean; enables opt-in LLM rules.

Invalid configs fail before scanning with a clear error message.

## Environment variables

Optional OpenAI judge (only used when `llm.enabled: true`):

```bash
ANAYA_OPENAI_API_KEY=your-openai-api-key
ANAYA_OPENAI_MODEL=gpt-4o-mini
ANAYA_OPENAI_MAX_TOKENS=300
ANAYA_OPENAI_TEMPERATURE=0.1
ANAYA_OPENAI_TIMEOUT_SECONDS=10
```

## Troubleshooting

- **No findings on a file** — check the extension is supported, the path is not ignored, the pack/rule is enabled and loaded, and the language filter allows it.
- **Scan skipped files** — machine-readable reports include `skipped_files` counts (`ignored`, `unsupported`, `language_filtered`, `binary`, `too_large`, `missing`, `long_line`).
- **Progress in CI logs** — use `--no-progress` to remove stderr progress output.
- **Windows console encoding** — report output falls back safely when the active code page cannot encode characters.
- **Custom pack not found** — paths in `anaya.yml` resolve relative to the config file; `--pack` paths resolve from the current directory.

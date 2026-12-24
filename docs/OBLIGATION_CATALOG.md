# Obligation Catalog and Evidence

Anaya's obligation catalog maps regulatory obligations — for example, sections
of the Indian Digital Personal Data Protection Act, 2023 — to rules and to
explicit scope notes. The `anaya evidence` command joins a scan with a catalog
and emits an obligation report.

The vocabulary is deliberately honest: a report lists engineering signals, not
a compliance verdict. `no_signal` means no rule matched; it is not proof of
compliance. Only a Data Protection Officer or auditor can assess compliance.

## CLI usage

```bash
anaya evidence . --format table
anaya evidence . --format json -o evidence.json
anaya evidence . --no-config --pack india/dpdp-privacy --format table
anaya evidence . --catalog path/to/catalog.yml
```

- `--catalog` defaults to the bundled `anaya/catalog/dpdp.yml`.
- `--pack`, `--config`, `--no-config`, `--output`, and `--no-color` behave as in
  `anaya scan`.
- `--format` accepts `table` or `json`.
- The command scans the path, validates that every catalog control references a
  loaded rule ID, and exits `1` when the report has any `signal` status or when
  a catalog control references an unknown rule.

## Bundled catalog

`anaya/catalog/dpdp.yml` (catalog id `dpdp`) contains the current control set.
Controls that are not machine-checkable carry `machine_checkable: false`,
empty `rule_ids`, and scope notes explaining what requires manual review.

## Catalog YAML schema

```yaml
catalog:
  id: "dpdp"
  version: "0.1.0"
  name: "India Digital Personal Data Protection Act obligations"
  jurisdiction: "India"
  source_url: "https://www.meity.gov.in/static/uploads/2024/02/Digital-Personal-Data-Protection-Act-2023.pdf"
  disclaimer: >
    This catalog maps obligations to machine signals produced by Anaya rules.
    It is not legal advice and produces no compliance determination.

controls:
  - control_id: "DPDP-CTRL-SEC-LOG-EXPOSURE"
    title: "Personal data must not be exposed in logs or output"
    section: "DPDP Act s.8(5) (reasonable security safeguards) - context"
    machine_checkable: true
    rule_ids: ["DPDP-DATA-001", "ANAYA-PII-001"]
    scope_notes:
      checked: "Single-line pattern detection of Aadhaar/PAN-like field names in print, logger, f-string, and file-write statements."
      not_checked: "Runtime data flow, structured log payloads, log aggregation pipelines, and non-Indian identifier fields."
    evidence: "Each finding lists file, line, and rule ID. Absence of findings is absence of pattern signals, not proof of compliance."
```

Required keys:

- Top-level `catalog`: `id`, `version`, `name`, `jurisdiction`, `source_url`,
  `disclaimer`.
- Top-level `controls`: non-empty list of mappings.
- Each control: `control_id`, `title`, `section`, `machine_checkable`,
  `rule_ids`, `scope_notes`, `evidence`.
- `scope_notes`: `checked` and `not_checked`.

Validation rules (`anaya/engine/catalog.py`):

- `control_id` values must be unique.
- `machine_checkable` must be a boolean.
- `rule_ids` must be a list of strings.
- If `machine_checkable` is `false`, `rule_ids` must be empty.
- If `machine_checkable` is `true`, `rule_ids` must not be empty.
- Referenced rule IDs must exist in the loaded packs.

## Evidence statuses

| Status | Meaning |
| --- | --- |
| `signal` | At least one rule for the control fired. An engineering finding a human must review — not a legal determination. |
| `no_signal` | No rule fired. Absence of pattern evidence, not proof of compliance. |
| `not_checked` | No machine check is available: the control is not machine-checkable, or none of its rules are loaded in this scan. |

Every control report includes `status_reason`, `checked`, `not_checked`,
`evidence`, and any findings (`rule_id`, `rule_name`, `severity`, `file_path`,
`line_number`, `message`).

## Data model

Defined in `anaya/engine/catalog.py`:

- `ScopeNotes(checked, not_checked)`
- `ObligationControl(control_id, title, section, machine_checkable, rule_ids, scope_notes, evidence)`
- `ObligationCatalog(id, version, name, jurisdiction, source_url, disclaimer, controls, path)`
- `validate_obligation_catalog(path) -> list[str]`
- `load_obligation_catalog(path) -> ObligationCatalog`
- `validate_catalog_rules(catalog, known_rule_ids) -> list[str]`

Defined in `anaya/reporter/evidence.py`:

- `ControlFinding`, `ControlReport`, `EvidenceReport`
- `build_evidence_report(summary, catalog, loaded_rule_ids, generated_at="")`
- `format_evidence_table(report)`, `format_evidence_json(report)`

## Adding or changing a control

1. Add or update the control entry in `anaya/catalog/dpdp.yml` (or a custom
   catalog file).
2. Reference only rule IDs that exist in the loaded packs. If no machine check
   exists, set `machine_checkable: false` and leave `rule_ids: []`.
3. Write honest `checked` and `not_checked` scope notes. If you cannot write
   defensible scope notes, the obligation is not machine-checkable yet — mark it
   accordingly rather than faking coverage.
4. Run `anaya evidence . --format table` and check the control status.
5. Add or update tests in `tests/test_catalog_evidence.py`.

See also: [PRD v2](PRD.md) for the catalog roadmap and honesty constraints,
[Developer Guide](DEVELOPMENT.md), and [Policy Pack Authoring](PACK_AUTHORING.md).

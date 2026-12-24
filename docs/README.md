# Anaya Docs

Anaya is the **DPDP compliance engine for Indian engineering teams**: a local-first, open-source CLI that maps Digital Personal Data Protection obligations to code — finding violations, gating merges, and producing auditor-facing evidence — with published, measured rule quality.

> Findings are engineering signals for a human DPO or auditor, not legal advice or a compliance verdict.

## Quickstart

```bash
pipx install anaya
anaya scan . --no-config --format table
```

Run the experimental India DPDP pack explicitly:

```bash
anaya scan . --no-config --pack india/dpdp-privacy --format table
```

Default packs cover secrets, OWASP, PII handling, TLS, and audit logging (29 rules). The India DPDP pack is experimental (5 rules). Regex and Python AST run offline; LLM rules are opt-in (`llm.enabled: true`) and OpenAI-only today.

## What it checks today

| Rule | Checks | Severity |
| --- | --- | --- |
| DPDP-DATA-001 | Aadhaar / PAN identifiers in logs, prints, or file writes | HIGH |
| DPDP-DATA-002 | Hardcoded credentials and secrets | HIGH |
| DPDP-DATA-003 | Encryption disabled or TLS verification off | MEDIUM |
| DPDP-DATA-004 | Unmasked PII in API responses | HIGH |
| DPDP-DATA-005 | Hardcoded sensitive configuration | MEDIUM |
| — | Consent notices, purpose limitation, retention, grievance redressal | Manual review |

## Docs map

- **For users**: [Quickstart](QUICKSTART.md), [CLI Reference](CLI_REFERENCE.md), [Bundled Packs](PACKS.md)
- **Guides**: [Policy Pack Authoring](PACK_AUTHORING.md), [Obligation Catalog and Evidence](OBLIGATION_CATALOG.md), [LLM Rules](LLM_RULES.md), [GitHub Actions](GITHUB_ACTION.md)
- **Development**: [Developer Guide](DEVELOPMENT.md), [Technical Architecture](TECHNICAL_ARCHITECTURE.md)
- **Product**: [PRD v2](PRD.md)
- **Reference**: [PyPI Release](PYPI_RELEASE.md)

## Links

- [GitHub repository](https://github.com/sandip-pathe/anaya)
- [PyPI package](https://pypi.org/project/anaya/)
- [Contributing guide](https://github.com/sandip-pathe/anaya/blob/main/CONTRIBUTING.md)
- [License](https://github.com/sandip-pathe/anaya/blob/main/LICENSE) — AGPL-3.0-or-later

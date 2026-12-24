# Bundled Packs

Anaya ships five generic packs and one experimental India DPDP pack. List them with:

```bash
anaya packs list
```

Run a specific pack with `--pack <id>` (repeatable):

```bash
anaya scan . --no-config --pack generic/secrets-detection --format table
anaya scan . --no-config --pack india/dpdp-privacy --format table
```

Without `--pack` and without `anaya.yml`, the five generic packs run by default. The India DPDP pack is opt-in and experimental.

## `generic/secrets-detection` (v1.0.0)

| Rule | Name | Type | Severity | Languages |
| --- | --- | --- | --- | --- |
| ANAYA-SEC-001 | Hardcoded API Key | pattern | CRITICAL | python, javascript, typescript, java, go, ruby, rust |
| ANAYA-SEC-002 | Hardcoded Password | pattern | CRITICAL | python, javascript, typescript, java, go, ruby, rust |
| ANAYA-SEC-003 | Credentials In Database URL | pattern | CRITICAL | python, javascript, typescript, java, go, ruby, rust |
| ANAYA-SEC-004 | AWS Access Key | pattern | CRITICAL | python, javascript, typescript, java, go, ruby, rust |
| ANAYA-SEC-005 | Private Key Material | pattern | CRITICAL | python, javascript, typescript, java, go, ruby, rust |
| ANAYA-SEC-006 | Hardcoded Authorization Header | pattern | HIGH | python, javascript, typescript, java, go, ruby, rust |

## `generic/owasp-top10` (v1.0.0)

| Rule | Name | Type | Severity | Languages |
| --- | --- | --- | --- | --- |
| ANAYA-OWASP-001 | SQL Injection Risk | pattern | HIGH | python, javascript, typescript |
| ANAYA-OWASP-002 | Command Injection Risk | pattern | HIGH | python, javascript, typescript |
| ANAYA-OWASP-003 | Unsafe Eval | pattern | HIGH | python, javascript, typescript |
| ANAYA-OWASP-004 | Insecure Deserialization | pattern | HIGH | python |
| ANAYA-OWASP-005 | Path Traversal Risk | pattern | HIGH | python, javascript, typescript |
| ANAYA-OWASP-006 | Weak Cryptographic Hash | pattern | MEDIUM | python, javascript, typescript, java |
| ANAYA-OWASP-007 | Server-Side Request Forgery Risk | pattern | HIGH | python, javascript, typescript |
| ANAYA-OWASP-008 | CSRF Protection Disabled | pattern | HIGH | python, javascript, typescript |

## `generic/pii-handling` (v1.0.0)

| Rule | Name | Type | Severity | Languages |
| --- | --- | --- | --- | --- |
| ANAYA-PII-001 | PII In Logs | pattern | HIGH | python, javascript, typescript |
| ANAYA-PII-002 | PII In API Response | pattern | HIGH | python, javascript, typescript |
| ANAYA-PII-003 | PII In Error Message | pattern | MEDIUM | python, javascript, typescript |
| ANAYA-PII-004 | PII In Comments | pattern | MEDIUM | python, javascript, typescript |
| ANAYA-PII-005 | Unmasked PII String Formatting | pattern | HIGH | python, javascript, typescript |

## `generic/tls-encryption` (v1.0.0)

| Rule | Name | Type | Severity | Languages |
| --- | --- | --- | --- | --- |
| ANAYA-TLS-001 | TLS Verification Disabled | pattern | HIGH | python, javascript, typescript |
| ANAYA-TLS-002 | Insecure HTTP URL | pattern | MEDIUM | python, javascript, typescript, java, go, ruby, rust |
| ANAYA-TLS-003 | Database SSL Disabled | pattern | HIGH | python, javascript, typescript |
| ANAYA-TLS-004 | Weak TLS Version | pattern | HIGH | python, javascript, typescript, java |

## `generic/audit-logging` (v1.0.0)

| Rule | Name | Type | Severity | Languages |
| --- | --- | --- | --- | --- |
| ANAYA-AUDIT-001 | Audit Logging Disabled | pattern | HIGH | python, javascript, typescript |
| ANAYA-AUDIT-002 | Transaction Audit Bypass | pattern | HIGH | python, javascript, typescript |
| ANAYA-AUDIT-003 | Authentication Audit Bypass | pattern | HIGH | python, javascript, typescript |
| ANAYA-AUDIT-004 | Transaction Function Missing Audit Call | ast | HIGH | python |
| ANAYA-AUDIT-005 | Authentication Function Missing Audit Call | ast | HIGH | python |
| ANAYA-AUDIT-006 | Deletion Function Missing Audit Call | ast | HIGH | python |

## `india/dpdp-privacy` (v0.1.1, experimental)

| Rule | Name | Type | Severity | Languages |
| --- | --- | --- | --- | --- |
| DPDP-DATA-001 | Sensitive Identifiers In Logs Or Files | pattern | HIGH | python, javascript, typescript |
| DPDP-DATA-002 | Hardcoded Credentials Or Secrets | pattern | HIGH | python, javascript, typescript |
| DPDP-DATA-003 | Encryption Disabled Or Missing | pattern | MEDIUM | python, javascript, typescript |
| DPDP-DATA-004 | Unmasked PII In API Responses | pattern | HIGH | python, javascript, typescript |
| DPDP-DATA-005 | Hardcoded Sensitive Configuration | pattern | MEDIUM | python, javascript, typescript |

The pack is experimental and not legal advice. It does not check consent notices, purpose limitation, retention, or grievance redressal. Findings are code signals for review, not a compliance verdict.

## Custom packs

User-authored packs use the same YAML schema. Validate and test them with:

```bash
anaya validate-pack path/to/pack.yml
anaya test-rule --rule MY-RULE-001 --file app.py --pack path/to/pack.yml
```

See [Policy Pack Authoring](PACK_AUTHORING.md) for the schema and fixture rules, and [Obligation Catalog and Evidence](OBLIGATION_CATALOG.md) for mapping rules to DPDP obligations.

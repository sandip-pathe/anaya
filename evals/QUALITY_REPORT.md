# Anaya rule quality report - corpus `python-v1`

Line-level precision and recall of the current rules against hand-labeled ground truth. False positives and false negatives are listed so every number can be audited.

> **How to read this.** A golden corpus authored alongside the rules measures agreement with its own labels, not real-world accuracy. High numbers here mean the rules behave as documented on these cases; they do not certify behavior on unseen code. The corpus must grow from findings in real repositories before these numbers can be quoted as product quality.

- Cases: **26**
- Micro precision: **0.96**
- Micro recall: **1.00**

| rule | TP | FP | FN | precision | recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| `ANAYA-PII-001` | 6 | 0 | 0 | 1.00 | 1.00 |
| `ANAYA-PII-002` | 2 | 0 | 0 | 1.00 | 1.00 |
| `ANAYA-PII-003` | 4 | 1 | 0 | 0.80 | 1.00 |
| `ANAYA-PII-004` | 3 | 0 | 0 | 1.00 | 1.00 |
| `ANAYA-PII-005` | 3 | 0 | 0 | 1.00 | 1.00 |
| `ANAYA-SEC-001` | 3 | 0 | 0 | 1.00 | 1.00 |
| `ANAYA-SEC-002` | 4 | 0 | 0 | 1.00 | 1.00 |
| `ANAYA-SEC-003` | 2 | 0 | 0 | 1.00 | 1.00 |
| `ANAYA-SEC-004` | 2 | 0 | 0 | 1.00 | 1.00 |
| `ANAYA-SEC-005` | 2 | 0 | 0 | 1.00 | 1.00 |
| `ANAYA-SEC-006` | 2 | 0 | 0 | 1.00 | 1.00 |
| `DPDP-DATA-001` | 5 | 0 | 0 | 1.00 | 1.00 |
| `DPDP-DATA-002` | 10 | 0 | 0 | 1.00 | 1.00 |
| `DPDP-DATA-003` | 1 | 0 | 0 | 1.00 | 1.00 |
| `DPDP-DATA-004` | 1 | 1 | 0 | 0.50 | 1.00 |

## Mismatches

- **false_positive** `DPDP-DATA-004` at `python/anaya-pii-002/negative.py:6`
- **false_positive** `ANAYA-PII-003` at `python/anaya-pii-003/negative.py:8`

## Not covered by this corpus

- `ANAYA-AUDIT-001`
- `ANAYA-AUDIT-002`
- `ANAYA-AUDIT-003`
- `ANAYA-AUDIT-004`
- `ANAYA-AUDIT-005`
- `ANAYA-AUDIT-006`
- `ANAYA-OWASP-001`
- `ANAYA-OWASP-002`
- `ANAYA-OWASP-003`
- `ANAYA-OWASP-004`
- `ANAYA-OWASP-005`
- `ANAYA-OWASP-006`
- `ANAYA-OWASP-007`
- `ANAYA-OWASP-008`
- `ANAYA-TLS-001`
- `ANAYA-TLS-002`
- `ANAYA-TLS-003`
- `ANAYA-TLS-004`
- `DPDP-DATA-005`

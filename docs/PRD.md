# Anaya PRD v2 — Privacy compliance at the code layer

Status: Active · Date: 2026-12-24 · Supersedes: docs/IMPLEMENTATION_PLAN.md (deleted)
Published docs: https://sandip-pathe.github.io/anaya/docs/#/PRD

This PRD replaces the v1 implementation plan. It is written after three honest inputs:

1. A full code audit of what Anaya actually is today (see "Where we honestly stand").
2. A market study of who else does compliance-as-code, globally and in India.
3. The positioning already committed to on anaya.legal: DPDP compliance infrastructure for Indian fintech, local-first, free CLI.

---

## 0. Where we honestly stand (postmortem of v1)

**What we shipped:** a clean, tested (94 tests), deterministic scan engine on PyPI at 1.1.3; six YAML packs with 34 rules; table/JSON/SARIF/audit-json/check-run reporters; a FastAPI GitHub App foundation; an opt-in LLM judge with sane safety clamps.

**What it actually is:** ~85–90% commodity. The packs are single-line regexes duplicating gitleaks (secrets) and Semgrep community rules (OWASP/PII/TLS); the "AST scanner" is function-name matching, not structural analysis; the DPDP pack is five secret/TLS regexes with statute citations attached — it does not check a single actual DPDP obligation. The GitHub App is scaffolding with real operational bugs (no PR-file pagination, per-file fetches that abort on error, check-run batch updates that overwrite earlier batches, no queue/retries). One known engine bug: `anaya: ignore <RULE_ID>` suppresses all rules on that line. Matched secrets are echoed raw into SARIF/audit outputs.

**What v1 got right and we keep:** the pack/config/validation design, deterministic-first principle, stderr/stdout separation, auditable output formats, the LLM safety posture, and a release pipeline that works. The chassis is good. The product built on it was a toy replica of tools that already exist at industrial scale.

**The v1 mistake:** competing where incumbents are strongest (generic security linting) and calling it "compliance" without mapping any real obligation.

---

## 1. The problem, for real

Indian fintech and consumer-tech companies now face the Digital Personal Data Protection Act, 2023. The DPDP Rules have been notified with enforcement from May 13, 2027 (per anaya.legal's public commitment). DPDP obligations that live in code — and are checked today by grepping before an audit:

- **Purpose limitation & consent**: is personal data processed only for a stated purpose, with consent verified before processing?
- **Data minimization / retention**: is personal data deleted after its purpose expires? Is a retention policy encoded anywhere?
- **PII exposure in logs and errors**: personal data flowing into log lines, error messages, analytics, and third-party endpoints.
- **Encryption in transit and at rest**: plaintext PII in databases, object storage, queues, and internal APIs.
- **Audit trails and breach notification**: are processing, access, deletion, and grievance actions logged in a tamper-evident way? Is there a reachable breach-notification path?
- **Data-principal rights**: are erase/correct/nominate/port requests actually implemented as reachable code paths?

Today these are checked in one of three failing ways: consultants reading code by hand weeks before an audit; GRC platforms (Vanta/Drata-style) that scan infrastructure and policies but not application code semantics; or security linters (Semgrep/Snyk) that find vulnerabilities, not privacy obligations. **Nobody maps a DPDP section to a code location with evidence of both violation and satisfaction.** That gap — "which DPDP sections does this codebase violate, which file, which line, how to fix, and where is it already satisfied" — is the problem Anaya exists to solve.

**Why now:** a hard enforcement deadline (May 2027), AI-generated code growing the surface faster than human review, and no incumbent owning the India-specific code layer.

---

## 2. Customer

- **ICP:** Indian regulated startups and scale-ups — fintech (NBFC, PA-PG, lending, payments), consumer apps handling personal data at volume — roughly 5–200 engineers, moving fast, using AI coding agents, with a real audit event ahead (RBI/SEBI inspection or DPDP obligations).
- **User:** the engineer who has to answer the compliance questionnaire without slowing down. Secondary: the compliance lead/consultant who needs evidence, and the auditor/DPO who needs to trust it.
- **Buyer:** CTO or Head of Compliance/Engineering, triggered by an audit, a licence application (RBI/SEBI), or the 2027 deadline.
- **Anti-ICP (for now):** global enterprises needing SOC2/HIPAA/EU-AI-Act breadth (Sentrik, Janus, Semgrep own that), and companies that want a questionnaire-and-policy GRC tool (Drata, Scrut, ComplyDP own that).

## 3. Jobs to be done

1. "Tell me which DPDP sections my codebase violates, with file/line and a fix, before my auditor asks." (scan)
2. "Stop new violations from merging." (gate in CI)
3. "Give me an evidence bundle mapping obligations → code → tests, not a list of sins." (evidence export)
4. "Let me encode our internal privacy policy the same way we encode lint rules." (pack authoring)
5. "Do all of this without my source leaving my machine." (local-first)

---

## 4. Market landscape (studied 2026-12)

**Global code-level compliance-as-code (hot, crowded):**
- **Semgrep** — the engine incumbent. 2,800+ community rules, Pro rules with cross-file/taint analysis, $30–40/contributor/month. Forked as **Opengrep** (Aikido, Jit, Endor Labs) after its 2024 rule-license change. We do not compete here; we can interoperate (SARIF) and even consume its ecosystem.
- **Sentrik** (sentrik.dev) — closest spiritual competitor: 632 rules across 26 frameworks, CI gating, signed attestations, Evidence Map, agent governance, MCP integration. Broad and global; nothing India-specific; early access stage.
- **Janus** (januscomp.com) — governance-as-code for AI features; maps code to EU AI Act/NIST AI RMF/ISO 42001.
- **Kodix** — "prove your code does what the regulation requires", regulation→code chain with quoted evidence lines.
- **Drata / ComplyDo / RegScale** — GRC/compliance-automation platforms; IaC and process evidence, not application-code semantics.

**India DPDP tooling (growing, mostly not code-semantic):**
- **SVORAH** — AI-native DPDP: code + cloud + live website scanning, consent/tracker checks.
- **ComplyDP / DPDP Bridge / dcomply** — GRC-style platforms: ROPA, consent, data-rights workflows; code scanning is discovery of PII locations, not obligation checking.
- **Scrutora** — data-flow source→sink across code and cloud, with honest reachability labeling; the most technically adjacent.
- **svikruti** (OSS, privacy-as-code, v0.13) and **dpdp-scan** (OSS, v0.2, Apache-2.0, repository PII scanning) — early open-source efforts; signal that the OSS wedge is wanted but not yet owned.
- **RuleFix** — finds/fixes privacy issues in code, exports per-control evidence.

**Read of the field:** the "scan code for rules, gate CI, emit evidence" pattern is proven and commoditizing fast. The defensible ground is (a) **India-specific obligation depth** — DPDP/RBI/SEBI mapped to real code semantics, which global players won't prioritize — and (b) **measured rule quality** (published precision/recall on a public corpus), which none of the above publish. Everyone sells claims; nobody publishes false-positive rates. A solo founder wins by being the most honest and the deepest in one jurisdiction, not the broadest.

---

## 5. Positioning

**Anaya is the DPDP compliance engine for Indian engineering teams: a local-first, open-source CLI that maps Digital Personal Data Protection obligations to code — finding violations, gating merges, and producing auditor-facing evidence — with published, measured rule quality.**

- **Wedge:** free OSS CLI (`anaya scan`) that any engineer in an Indian startup can run in 30 seconds and show their CTO something true.
- **Moat:** the DPDP obligation catalog as a maintained, versioned artifact (section → control → rule → evidence), plus a public quality corpus and measured precision/recall nobody else publishes. Depth in one jurisdiction beats breadth.
- **Revenue later (matching anaya.legal's tiers):** Team — curated DPDP pack with updates, evidence exports; Enterprise — RBI and SEBI packs, on-prem deployment, regulator-ready evidence bundles.
- **What we are NOT (explicitly):** not a Semgrep/Snyk replacement for generic security scanning (interop via SARIF instead); not a GRC/ROPA/consent platform; not a legal-advice or certification product (findings are engineering signals for a human DPO/auditor); not AI-first — deterministic first, LLM assist only where determinism can't reach, opt-in and bounded as today.

---

## 6. Product surfaces (priority order)

1. **CLI** (`anaya scan`, `anaya evidence`): the product. Local, offline, deterministic. Python and TypeScript/JavaScript first (India startup stack), extensible after.
2. **CI gate**: documented GitHub Actions recipe using the CLI + SARIF (exists today; promote to a maintained composite action later).
3. **Evidence export**: per-obligation report (control ID, DPDP section, status, file/line evidence, satisfied-and-violating) — the artifact a compliance lead can hand an auditor. Builds on today's audit-json reporter.
4. **GitHub App**: demoted. Today it is scaffolding with operational bugs; it stays frozen until the CLI/evidence loop is real, then gets rebuilt with a queue, pagination, and retries.

---

## 7. Target architecture

Four layers, all local-first:

```
┌─────────────────────────────────────────────────────┐
│ Surfaces: CLI · CI gate · evidence export · (App)   │
├─────────────────────────────────────────────────────┤
│ Obligation layer: DPDP catalog (YAML, versioned)    │
│   section → control → rule IDs → evidence template  │
├─────────────────────────────────────────────────────┤
│ Analysis layer:                                     │
│   PII model (typed personal-data taxonomy, IN names)│
│   Discovery: PII sources/sinks per language         │
│   Dataflow: source→sink taint (tree-sitter + graph) │
│   Structural rules (tree-sitter AST, not name regex)│
│   Pattern rules (regex; demoted to last resort)     │
│   LLM judge (opt-in, bounded — semantic gaps only)  │
├─────────────────────────────────────────────────────┤
│ Engine core (exists): packs, config, orchestration, │
│   dedupe, suppression, reporters, SARIF             │
└─────────────────────────────────────────────────────┘
```

Key decisions:

- **The obligation catalog is a first-class artifact, not marketing garnish.** Each DPDP section Anaya claims to check gets a catalog entry: obligation text, control ID, machine-checkable portion, rule IDs, what counts as evidence of satisfaction, and honest scope notes ("checked: log exposure of PII; not checked: consent UX"). Reports cite it. This is the thing competitors stitch together in marketing pages and never version.
- **PII dataflow is the core technical bet.** Real privacy obligations are cross-cutting: personal data enters at a source (request, model field, API), flows through the app, and reaches sinks (logs, external APIs, storage, responses). Checking them needs source→sink analysis — exactly where line-regex fails and where our current engine has nothing. Phase in tree-sitter per language, then intra-file taint, then cross-file. Scrutora validates this direction; our differentiator is DPDP obligation mapping plus OSS depth, not the graph itself.
- **Pattern rules are demoted to bootstrap/SAST-parity**, used only where structure doesn't matter (secret literals, insecure URLs). Reuse, don't reinvent: where gitleaks/semgrep already do it well, we interop (SARIF ingestion) instead of shipping worse copies.
- **Evidence of compliance, not only violations.** Every obligation report shows both violated locations and satisfied controls with file/line proof — the "Evidence Map" idea Sentrik validated, applied to DPDP.
- **Security hygiene non-negotiable:** matched secrets redacted in every output (fixes today's raw-echo bug); suppression correctness fixed (`anaya: ignore <ID>` scopes to that rule); ignore.paths honored by all surfaces.

---

## 8. Quality system (the differentiator)

None of the studied competitors publish measured rule quality. We will, and it becomes the brand.

1. **Golden corpus.** A versioned, public eval corpus: (a) real-world Indian-relevant OSS codebases (e.g., open-source fintech/e-commerce Python/TS), (b) synthetic dirty/clean fixtures per rule (extends today's matrix), (c) adversarial cases (suppressions, comments, tests, false-positive traps found in the wild).
2. **Per-rule measured precision/recall.** Every rule ships with eval numbers; a rule with unmeasured quality cannot be labeled stable. Rules below precision thresholds get flagged or cut. CI runs the eval suite on every pack change.
3. **Published quality report.** A public page/JSON: per-pack and per-rule FP rate on the golden corpus, updated per release. Claims like "72 PII fields found" are only ever shown with the corpus and method that produced them.
4. **Rule RFC + review.** New rules land as PRs with: rule YAML, dirty/clean/edge fixtures, eval numbers, obligation-catalog link, and a named reviewer. No rule merges without the loop.
5. **Regression gates in CI.** Fixture tests (exist), eval thresholds (new), suppression tests (fix the bug first), redaction tests (secrets never appear in any reporter output), SARIF validation against the official OASIS schema (replaces the hand-rolled mini-schema).
6. **Honesty constraints in-product.** Every finding and every evidence entry carries scope notes; "not checked by this rule" is a first-class output. No compliance score or verdict — a determination belongs to the DPO/auditor, not the tool. (Same stance as svikruti's and Scrutora's honest positioning; it is also the law-safe stance.)

---

## 9. Roadmap (phased, with kill criteria)

**P0 — Truth cleanup (weeks, engineering).** Fix the suppression bug; redact secrets in all outputs; honor ignore.paths everywhere; SARIF validated against the real schema; rebuild DPDP pack claims to honestly state current coverage or remove them. *Exit: zero known false claims in repo or packs.*

**P1 — DPDP catalog v0 + evidence export.** Obligation catalog for a first slice of DPDP (say 8–12 machine-checkable obligations: PII in logs/errors/responses, plaintext PII at rest, TLS, retention hooks, breach-notification reachability, audit-trail presence, erasure path). `anaya evidence` emits the obligation report. *Exit: a compliance lead can hand the output to an auditor without embarrassment. Kill criterion: if we cannot write defensible scope notes for a catalog entry, the obligation is not machine-checkable yet and gets dropped — not faked.*

**P2 — Semantic engine.** Tree-sitter for Python + TS/JS; structural rules replace name-matching; intra-file PII source→sink dataflow for the log/error/response sinks. Golden corpus + per-rule evals live, quality report published. *Exit: measured precision ≥90% and recall reported per rule on the corpus; a real codebase scan produces findings an engineer accepts without tuning.*

**P3 — CI gate + adoption.** Maintained composite GitHub Action; diff-scan with changed-line annotations; quickstart for Indian startup stacks. *Exit: 3+ design partners running it on main; a scan on a 100k-LOC repo completes in minutes locally.*

**P4 — Paid surface.** Team tier (curated pack updates + evidence exports), then RBI/SEBI packs and on-prem per anaya.legal's stated tiers. *Entry condition: P2 quality numbers published and design-partner retention. Only then.*

**Explicitly deprioritized:** generic pack expansion, the hosted GitHub App, the LLM judge beyond maintenance, web dashboard, non-Indian frameworks.

---

## 10. Metrics

- Engineering truth: eval precision/recall per rule; corpus size; FP reports per 1k findings from real users.
- Adoption: CLI downloads/installs, scans run, repos with `anaya.yml`, CI gate activations.
- Business (later): design partners retained, evidence bundles generated for real audits, paid pack subscriptions.

## 11. Risks (honest)

- **Solo founder vs. funded category.** Semgrep-scale engineering is impossible; we win only on India depth + honesty + OSS distribution. If a funded Indian player (SVORAH-class) ships code-semantic DPDP checks with real dataflow first, reassess.
- **"Machine-checkable" overreach.** Most of DPDP is process/legal, not code. Overclaiming is the category's disease and the fastest way to lose auditor trust. The catalog's scope notes and the no-verdict stance are the guardrail.
- **Dataflow is hard.** Intra-file taint is tractable; cross-file is a multi-quarter grind. P2's exit criteria exist to keep us honest about how far we got.
- **Timeline.** Enforcement May 2027 gives ~17 months; design partners must be in hand by mid-2026 to matter.

---

## Appendix A — Sources (market study, retrieved 2026-12-24)

- anaya.legal (our own committed positioning; DPDP Rules/enforcement claims)
- semgrep.dev/pricing; research.contrary.com/report/semgrep; socket.dev/blog/opengrep-forks-semgrep
- sentrik.dev (full product page)
- januscomp.com; kodixsecurity.com; drata.com compliance-as-code
- svorah.com; complydp.com; dpdpbridge.com; dcomply.in; rulefix.in; scrutora.com (LinkedIn)
- pypi.org/project/svikruti; pypi.org/project/dpdp-scan
- emergecapital.vc compliance-as-code thesis (2026-07)

## Appendix B — Audit evidence (v1 weaknesses, from code review)

- Suppression: `anaya/engine/scanners/pattern.py` `_has_inline_suppression` — `anaya: ignore` branch makes per-rule suppression dead code.
- Raw secrets in reports: `pattern.py` snippet capture → `sarif.py`/`audit_json.py`/`check_run.py`.
- OWASP-002 regex misses `subprocess.run(..., shell=True)`: `anaya/packs/generic/owasp-top10.yml`.
- AST = name matching, module-level functions only: `anaya/engine/scanners/ast_scanner.py`.
- GitHub App: no PR-file pagination (`anaya/api/github.py`), per-file fetch aborts (`anaya/worker/pr_scan.py`), check-run batch overwrite (`pr_scan.py` PATCHes same run per batch), no queue despite `redis_url` setting.
- `scan.mode` parsed but unused: `anaya/engine/repo_config.py`.

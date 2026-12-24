"""Obligation evidence reporting.

Builds a per-obligation report from a scan summary and an obligation catalog.
The status vocabulary is deliberately honest:

- ``signal``: at least one rule fired. A signal is an engineering finding that
  a human must review; it is not a legal determination.
- ``no_signal``: no rule fired. This is absence of pattern evidence, not proof
  of compliance.
- ``not_checked``: no machine check is available (either the obligation is not
  machine-checkable, or none of its rules are loaded).
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass

from anaya.engine.catalog import ObligationCatalog, ObligationControl
from anaya.engine.models import ScanSummary

STATUS_SIGNAL = "signal"
STATUS_NO_SIGNAL = "no_signal"
STATUS_NOT_CHECKED = "not_checked"

DISCLAIMER = (
    "This report lists pattern-level engineering signals mapped to regulatory "
    "obligations. It is not a compliance determination, not an audit, and not "
    "legal advice. 'no_signal' means no rule matched; it is not proof of "
    "compliance. Only a Data Protection Officer or auditor can assess "
    "compliance."
)


@dataclass(frozen=True)
class ControlFinding:
    rule_id: str
    rule_name: str
    severity: str
    file_path: str
    line_number: int
    message: str


@dataclass(frozen=True)
class ControlReport:
    control_id: str
    title: str
    section: str
    status: str
    status_reason: str
    checked: str
    not_checked: str
    evidence: str
    findings: tuple[ControlFinding, ...]


@dataclass(frozen=True)
class EvidenceReport:
    catalog_id: str
    catalog_version: str
    catalog_name: str
    jurisdiction: str
    source_url: str
    disclaimer: str
    generated_at: str
    files_scanned: int
    total_signals: int
    controls: tuple[ControlReport, ...]


def build_evidence_report(
    summary: ScanSummary,
    catalog: ObligationCatalog,
    loaded_rule_ids: set[str],
    generated_at: str = "",
) -> EvidenceReport:
    """Build an evidence report by joining scan findings with catalog controls."""

    findings_by_rule: dict[str, list[ControlFinding]] = {}
    for result in summary.results:
        for violation in result.violations:
            findings_by_rule.setdefault(violation.rule_id, []).append(
                ControlFinding(
                    rule_id=violation.rule_id,
                    rule_name=violation.rule_name,
                    severity=violation.severity,
                    file_path=violation.file_path,
                    line_number=violation.line_number,
                    message=violation.message,
                )
            )

    control_reports: list[ControlReport] = []
    total_signals = 0
    for control in catalog.controls:
        status, reason, findings = _evaluate_control(control, findings_by_rule, loaded_rule_ids)
        if status == STATUS_SIGNAL:
            total_signals += 1
        control_reports.append(
            ControlReport(
                control_id=control.control_id,
                title=control.title,
                section=control.section,
                status=status,
                status_reason=reason,
                checked=control.scope_notes.checked,
                not_checked=control.scope_notes.not_checked,
                evidence=control.evidence,
                findings=tuple(findings),
            )
        )

    return EvidenceReport(
        catalog_id=catalog.id,
        catalog_version=catalog.version,
        catalog_name=catalog.name,
        jurisdiction=catalog.jurisdiction,
        source_url=catalog.source_url,
        disclaimer=catalog.disclaimer or DISCLAIMER,
        generated_at=generated_at,
        files_scanned=summary.total_files,
        total_signals=total_signals,
        controls=tuple(control_reports),
    )


def _evaluate_control(
    control: ObligationControl,
    findings_by_rule: dict[str, list[ControlFinding]],
    loaded_rule_ids: set[str],
) -> tuple[str, str, list[ControlFinding]]:
    if not control.machine_checkable:
        return (
            STATUS_NOT_CHECKED,
            "not machine-checkable: requires analysis beyond current rule capabilities",
            [],
        )
    active_rules = [rule_id for rule_id in control.rule_ids if rule_id in loaded_rule_ids]
    if not active_rules:
        return (
            STATUS_NOT_CHECKED,
            "none of the control's rules are loaded in this scan",
            [],
        )
    findings: list[ControlFinding] = []
    for rule_id in active_rules:
        findings.extend(findings_by_rule.get(rule_id, []))
    if findings:
        return (
            STATUS_SIGNAL,
            f"{len(findings)} finding(s) from {len(active_rules)} rule(s)",
            findings,
        )
    return (
        STATUS_NO_SIGNAL,
        f"no findings from {len(active_rules)} rule(s); this is not proof of compliance",
        [],
    )


def format_evidence_table(report: EvidenceReport) -> str:
    """Render an evidence report as readable text."""

    lines: list[str] = []
    lines.append(f"Anaya Obligation Evidence - {report.catalog_id}@{report.catalog_version}")
    lines.append(f"Catalog: {report.catalog_name}")
    lines.append(f"Jurisdiction: {report.jurisdiction}")
    lines.append(f"Source: {report.source_url}")
    if report.generated_at:
        lines.append(f"Generated at: {report.generated_at}")
    lines.append(
        f"Scan basis: {report.files_scanned} file(s) scanned, "
        f"{report.total_signals} control(s) with signals"
    )
    lines.append("")
    lines.append(f"Disclaimer: {report.disclaimer}")
    lines.append("")
    lines.append("Controls:")
    for control in report.controls:
        lines.append(f"  [{control.status}] {control.control_id} - {control.title}")
        lines.append(f"    Section: {control.section}")
        lines.append(f"    Reason: {control.status_reason}")
        lines.append(f"    Checked: {control.checked}")
        lines.append(f"    Not checked: {control.not_checked}")
        if control.findings:
            lines.append("    Findings:")
            for finding in control.findings:
                lines.append(
                    f"      {finding.severity} {finding.file_path}:{finding.line_number} "
                    f"{finding.rule_id} {finding.message}"
                )
        lines.append("")
    return "\n".join(lines).rstrip()


def format_evidence_json(report: EvidenceReport) -> str:
    """Render an evidence report as JSON."""

    return json.dumps(asdict(report), indent=2, ensure_ascii=False)

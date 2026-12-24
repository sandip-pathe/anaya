"""Renderers for rule-quality evaluation results.

Table and markdown render as plain text; JSON is machine-readable detail
including every mismatch so a failure can be reproduced line by line.
"""

from __future__ import annotations

import json
from dataclasses import asdict

from anaya.evals.runner import EvaluationResult


def _ratio(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.2f}"


def render_eval_table(result: EvaluationResult, corpus_id: str) -> str:
    """Render an evaluation result as readable text."""

    lines: list[str] = []
    lines.append(f"Anaya Rule Quality - corpus {corpus_id}")
    lines.append(f"Cases: {result.total_cases}")
    lines.append("")
    lines.append("Per-rule scores (line-level):")
    lines.append("  rule                TP  FP  FN  precision  recall")
    for score in result.scores:
        lines.append(
            f"  {score.rule_id:<19}{score.true_positives:>3} {score.false_positives:>3} "
            f"{score.false_negatives:>3}  {_ratio(score.precision):>9}  "
            f"{_ratio(score.recall):>6}"
        )
    lines.append("")
    lines.append(
        f"Micro precision: {_ratio(result.micro_precision)}  "
        f"Micro recall: {_ratio(result.micro_recall)}"
    )
    if result.mismatches:
        lines.append("")
        lines.append("Mismatches (review each before changing rules or ground truth):")
        for mismatch in result.mismatches:
            lines.append(f"  [{mismatch.kind}] {mismatch.case}:{mismatch.line} {mismatch.rule_id}")
    if result.uncovered_rules:
        lines.append("")
        lines.append(
            "Not covered by this corpus (no measured quality): " + ", ".join(result.uncovered_rules)
        )
    return "\n".join(lines).rstrip()


def render_eval_markdown(result: EvaluationResult, corpus_id: str) -> str:
    """Render an evaluation result as a publishable markdown report."""

    lines: list[str] = []
    lines.append(f"# Anaya rule quality report - corpus `{corpus_id}`")
    lines.append("")
    lines.append(
        "Line-level precision and recall of the current rules against hand-labeled "
        "ground truth. False positives and false negatives are listed so every "
        "number can be audited."
    )
    lines.append("")
    lines.append(
        "> **How to read this.** A golden corpus authored alongside the rules "
        "measures agreement with its own labels, not real-world accuracy. High "
        "numbers here mean the rules behave as documented on these cases; they "
        "do not certify behavior on unseen code. The corpus must grow from "
        "findings in real repositories before these numbers can be quoted as "
        "product quality."
    )
    lines.append("")
    lines.append(f"- Cases: **{result.total_cases}**")
    lines.append(f"- Micro precision: **{_ratio(result.micro_precision)}**")
    lines.append(f"- Micro recall: **{_ratio(result.micro_recall)}**")
    lines.append("")
    lines.append("| rule | TP | FP | FN | precision | recall |")
    lines.append("| --- | ---: | ---: | ---: | ---: | ---: |")
    for score in result.scores:
        lines.append(
            f"| `{score.rule_id}` | {score.true_positives} | {score.false_positives} "
            f"| {score.false_negatives} | {_ratio(score.precision)} | {_ratio(score.recall)} |"
        )
    if result.mismatches:
        lines.append("")
        lines.append("## Mismatches")
        lines.append("")
        for mismatch in result.mismatches:
            lines.append(
                f"- **{mismatch.kind}** `{mismatch.rule_id}` at `{mismatch.case}:{mismatch.line}`"
            )
    if result.uncovered_rules:
        lines.append("")
        lines.append("## Not covered by this corpus")
        lines.append("")
        for rule_id in result.uncovered_rules:
            lines.append(f"- `{rule_id}`")
    return "\n".join(lines).rstrip()


def render_eval_json(result: EvaluationResult) -> str:
    """Render an evaluation result as JSON with full mismatch detail."""

    payload = {
        **asdict(result),
        "micro_precision": result.micro_precision,
        "micro_recall": result.micro_recall,
        "per_rule": {
            score.rule_id: {
                "precision": score.precision,
                "recall": score.recall,
                "true_positives": score.true_positives,
                "false_positives": score.false_positives,
                "false_negatives": score.false_negatives,
            }
            for score in result.scores
        },
    }
    payload.pop("scores", None)
    return json.dumps(payload, indent=2, ensure_ascii=False)

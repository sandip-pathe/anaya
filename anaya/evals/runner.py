"""Rule-quality evaluation against the golden corpus.

Metrics are computed per rule at line granularity:

- true positive: a finding on a line the ground truth endorses for that rule.
- false positive: a finding on a line the ground truth does not endorse.
- false negative: an endorsed line the rule did not flag.

Precision and recall are reported per rule, plus micro-averaged totals across
all rules. Rules the corpus does not cover are reported separately: they have
no measured quality yet and must not be silently averaged in.
"""

from __future__ import annotations

from dataclasses import dataclass

from anaya.engine.models import ScanSummary
from anaya.evals.corpus import CorpusCase, GoldenCorpus
from anaya.engine.orchestrator import ScanOrchestrator


@dataclass(frozen=True)
class RuleScore:
    rule_id: str
    true_positives: int
    false_positives: int
    false_negatives: int

    @property
    def precision(self) -> float | None:
        found = self.true_positives + self.false_positives
        return self.true_positives / found if found else None

    @property
    def recall(self) -> float | None:
        expected = self.true_positives + self.false_negatives
        return self.true_positives / expected if expected else None


@dataclass(frozen=True)
class Mismatch:
    case: str
    rule_id: str
    line: int
    kind: str  # "false_positive" | "false_negative"


@dataclass(frozen=True)
class EvaluationResult:
    total_cases: int
    scores: tuple[RuleScore, ...]
    mismatches: tuple[Mismatch, ...]
    uncovered_rules: tuple[str, ...]

    @property
    def micro_precision(self) -> float | None:
        found = sum(score.true_positives + score.false_positives for score in self.scores)
        return sum(score.true_positives for score in self.scores) / found if found else None

    @property
    def micro_recall(self) -> float | None:
        expected = sum(score.true_positives + score.false_negatives for score in self.scores)
        return sum(score.true_positives for score in self.scores) / expected if expected else None


def _found_by_rule(summary: ScanSummary) -> dict[str, set[int]]:
    found: dict[str, set[int]] = {}
    for result in summary.results:
        for violation in result.violations:
            found.setdefault(violation.rule_id, set()).add(violation.line_number)
    return found


def _evaluate_case(
    case: CorpusCase,
    found: dict[str, set[int]],
    counts: dict[str, list[int]],
    mismatches: list[Mismatch],
    case_label: str,
) -> None:
    for rule_id in set(case.expectations) | set(found):
        expected_lines = set(case.expectations.get(rule_id, frozenset()))
        found_lines = found.get(rule_id, set())
        rule_counts = counts.setdefault(rule_id, [0, 0, 0])
        for _ in expected_lines & found_lines:
            rule_counts[0] += 1
        for line in sorted(found_lines - expected_lines):
            rule_counts[1] += 1
            mismatches.append(Mismatch(case_label, rule_id, line, "false_positive"))
        for line in sorted(expected_lines - found_lines):
            rule_counts[2] += 1
            mismatches.append(Mismatch(case_label, rule_id, line, "false_negative"))


def run_evaluation(
    corpus: GoldenCorpus,
    orchestrator: ScanOrchestrator,
    known_rule_ids: set[str],
) -> EvaluationResult:
    """Scan every corpus case and score the rules against ground truth."""

    counts: dict[str, list[int]] = {}
    mismatches: list[Mismatch] = []
    for case in corpus.cases:
        summary = orchestrator.scan_paths([case.path])
        found = _found_by_rule(summary)
        _evaluate_case(
            case,
            found,
            counts,
            mismatches,
            case.path.relative_to(corpus.root).as_posix(),
        )

    scores = tuple(
        RuleScore(rule_id, tp, fp, fn) for rule_id, (tp, fp, fn) in sorted(counts.items())
    )
    uncovered = tuple(
        sorted(rule_id for rule_id in known_rule_ids if rule_id not in corpus.covered_rules)
    )
    return EvaluationResult(
        total_cases=len(corpus.cases),
        scores=scores,
        mismatches=tuple(mismatches),
        uncovered_rules=uncovered,
    )

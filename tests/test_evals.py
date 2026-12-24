"""Tests for the golden corpus loader, evaluation runner, and CLI command."""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from anaya.cli.main import app
from anaya.engine.orchestrator import ScanOrchestrator, built_in_pack_paths
from anaya.engine.rule_loader import load_rule_pack
from anaya.evals.corpus import CorpusError, load_golden_corpus
from anaya.evals.report import render_eval_markdown, render_eval_table
from anaya.evals.runner import run_evaluation

SECRETS_PACK = Path("anaya/packs/generic/secrets-detection.yml")
REPO_CORPUS = Path("evals/corpus")


def _write_corpus(tmp_path: Path, manifest_text: str, case_text: str) -> Path:
    root = tmp_path / "corpus"
    (root / "python").mkdir(parents=True)
    (root / "python" / "case.py").write_text(case_text, encoding="utf-8")
    (root / "manifest.yml").write_text(manifest_text, encoding="utf-8")
    return root


def test_corpus_loader_rejects_missing_case_file(tmp_path: Path):
    root = tmp_path / "corpus"
    root.mkdir()
    (root / "manifest.yml").write_text("cases:\n  - file: python/nope.py\n", encoding="utf-8")

    with pytest.raises(CorpusError, match="file not found"):
        load_golden_corpus(root, {"ANAYA-SEC-001"})


def test_corpus_loader_rejects_unknown_rule(tmp_path: Path):
    root = _write_corpus(
        tmp_path,
        "cases:\n  - file: python/case.py\n    expect:\n      NOPE-1: [1]\n",
        "x = 1\n",
    )

    with pytest.raises(CorpusError, match="unknown rule 'NOPE-1'"):
        load_golden_corpus(root, {"ANAYA-SEC-001"})


def test_corpus_loader_rejects_out_of_range_line(tmp_path: Path):
    root = _write_corpus(
        tmp_path,
        "cases:\n  - file: python/case.py\n    expect:\n      ANAYA-SEC-001: [99]\n",
        "x = 1\n",
    )

    with pytest.raises(CorpusError, match="outside the file"):
        load_golden_corpus(root, {"ANAYA-SEC-001"})


def test_corpus_loader_rejects_language_mismatch(tmp_path: Path):
    root = _write_corpus(
        tmp_path,
        "cases:\n  - file: python/case.py\n    language: javascript\n",
        "x = 1\n",
    )

    with pytest.raises(CorpusError, match="does not match extension"):
        load_golden_corpus(root, {"ANAYA-SEC-001"})


def test_runner_scores_perfect_rule(tmp_path: Path):
    root = _write_corpus(
        tmp_path,
        "cases:\n  - file: python/case.py\n    expect:\n      ANAYA-SEC-001: [1]\n",
        'api_key = "anaya_test_secret_1234567890"\n',
    )
    orchestrator = ScanOrchestrator([load_rule_pack(SECRETS_PACK)])
    corpus = load_golden_corpus(root, {rule.id for rule in orchestrator.rules})

    result = run_evaluation(corpus, orchestrator, {rule.id for rule in orchestrator.rules})

    score = next(s for s in result.scores if s.rule_id == "ANAYA-SEC-001")
    assert (score.true_positives, score.false_positives, score.false_negatives) == (1, 0, 0)
    assert score.precision == 1.0
    assert score.recall == 1.0
    assert result.mismatches == ()
    assert result.micro_precision == 1.0
    assert result.micro_recall == 1.0


def test_runner_counts_false_positives_and_false_negatives(tmp_path: Path):
    # Ground truth endorses nothing on line 1 (so the SEC-001 hit is a false
    # positive) and endorses SEC-002 on line 1 (which does not fire: a false
    # negative).
    root = _write_corpus(
        tmp_path,
        "cases:\n  - file: python/case.py\n    expect:\n      ANAYA-SEC-002: [1]\n",
        'api_key = "anaya_test_secret_1234567890"\n',
    )
    orchestrator = ScanOrchestrator([load_rule_pack(SECRETS_PACK)])
    corpus = load_golden_corpus(root, {rule.id for rule in orchestrator.rules})

    result = run_evaluation(corpus, orchestrator, {rule.id for rule in orchestrator.rules})

    sec001 = next(s for s in result.scores if s.rule_id == "ANAYA-SEC-001")
    sec002 = next(s for s in result.scores if s.rule_id == "ANAYA-SEC-002")
    assert (sec001.true_positives, sec001.false_positives, sec001.false_negatives) == (0, 1, 0)
    assert sec001.precision == 0.0
    assert (sec002.true_positives, sec002.false_positives, sec002.false_negatives) == (0, 0, 1)
    assert sec002.recall == 0.0
    kinds = {(m.rule_id, m.kind) for m in result.mismatches}
    assert kinds == {("ANAYA-SEC-001", "false_positive"), ("ANAYA-SEC-002", "false_negative")}


def test_runner_lists_uncovered_rules(tmp_path: Path):
    root = _write_corpus(
        tmp_path,
        "cases:\n  - file: python/case.py\n    expect:\n      ANAYA-SEC-001: [1]\n",
        'api_key = "anaya_test_secret_1234567890"\n',
    )
    orchestrator = ScanOrchestrator([load_rule_pack(SECRETS_PACK)])
    corpus = load_golden_corpus(root, {rule.id for rule in orchestrator.rules})

    result = run_evaluation(corpus, orchestrator, {rule.id for rule in orchestrator.rules})

    assert "ANAYA-SEC-001" not in result.uncovered_rules
    assert "ANAYA-SEC-002" in result.uncovered_rules


def test_renderers_mention_mismatches_and_caveat():
    packs = [load_rule_pack(path) for path in built_in_pack_paths()]
    orchestrator = ScanOrchestrator(packs)
    known = {rule.id for rule in orchestrator.rules}
    corpus = load_golden_corpus(REPO_CORPUS, known)
    result = run_evaluation(corpus, orchestrator, known)

    table = render_eval_table(result, "test")
    markdown = render_eval_markdown(result, "test")
    cli_result = CliRunner().invoke(app, ["eval", str(REPO_CORPUS), "--format", "json"])
    assert cli_result.exit_code == 0
    json_text = json.loads(cli_result.stdout)

    assert "Micro precision" in table
    assert "How to read this" in markdown
    assert "Not covered by this corpus" in markdown
    assert json_text["total_cases"] == len(corpus.cases)
    assert set(json_text["per_rule"]) >= {"ANAYA-SEC-001", "ANAYA-PII-001", "DPDP-DATA-002"}

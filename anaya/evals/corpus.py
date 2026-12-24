"""Golden corpus loading and validation.

A corpus is a directory with a ``manifest.yml`` and hand-labeled case files.
Each manifest entry names one case file and the complete ground truth for it:
every rule that should fire, mapped to the exact line numbers where it should
fire. Expectations must be complete -- a finding on a line that ground truth
does not endorse counts as a false positive for that rule.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

LANGUAGE_SUFFIXES = {
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".jsx": "javascript",
    ".tsx": "typescript",
}


class CorpusError(Exception):
    """Raised when a corpus manifest or one of its case files is invalid."""


@dataclass(frozen=True)
class CorpusCase:
    """One labeled source file and its complete expected findings."""

    path: Path
    language: str
    expectations: dict[str, frozenset[int]]


@dataclass(frozen=True)
class GoldenCorpus:
    """A validated corpus: all cases plus the set of rules it covers."""

    root: Path
    name: str
    cases: tuple[CorpusCase, ...]
    covered_rules: frozenset[str]


def load_golden_corpus(root: Path, known_rule_ids: set[str]) -> GoldenCorpus:
    """Load and strictly validate the corpus rooted at ``root``.

    ``known_rule_ids`` is the set of rule ids in the loaded packs. The
    manifest may only reference those rules; an unknown reference is an error
    so a renamed or deleted rule cannot silently shrink the corpus.
    """

    root = Path(root).resolve()
    manifest_path = root / "manifest.yml"
    if not manifest_path.is_file():
        raise CorpusError(f"corpus manifest not found: {manifest_path}")
    try:
        raw = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise CorpusError(f"invalid YAML in {manifest_path}: {exc}") from exc

    if not isinstance(raw, dict) or not isinstance(raw.get("cases"), list):
        raise CorpusError("manifest must be a mapping with a 'cases' list")

    name = raw.get("name")
    if name is not None and not isinstance(name, str):
        raise CorpusError("manifest 'name' must be a string")
    corpus_name = name or root.name

    errors: list[str] = []
    cases: list[CorpusCase] = []
    covered: set[str] = set()
    seen_paths: set[Path] = set()

    for index, entry in enumerate(raw["cases"]):
        label = f"case #{index + 1}"
        if not isinstance(entry, dict):
            errors.append(f"{label}: entry must be a mapping")
            continue

        file_value = entry.get("file")
        if not isinstance(file_value, str) or not file_value:
            errors.append(f"{label}: 'file' must be a non-empty string")
            continue
        case_path = (root / file_value).resolve()
        label = f"case {file_value}"
        if case_path in seen_paths:
            errors.append(f"{label}: duplicate case file")
            continue
        seen_paths.add(case_path)
        if not case_path.is_file():
            errors.append(f"{label}: file not found under the corpus root")
            continue

        language = entry.get("language")
        suffix_language = LANGUAGE_SUFFIXES.get(case_path.suffix.lower())
        if suffix_language is None:
            errors.append(f"{label}: unsupported extension {case_path.suffix}")
            continue
        if language is None:
            language = suffix_language
        elif language != suffix_language:
            errors.append(
                f"{label}: language '{language}' does not match extension "
                f"'{case_path.suffix}' ({suffix_language})"
            )
            continue

        expect = entry.get("expect", {})
        if expect is None:
            expect = {}
        if not isinstance(expect, dict):
            errors.append(f"{label}: 'expect' must be a mapping of rule id to line list")
            continue

        line_count = len(case_path.read_text(encoding="utf-8").splitlines())
        expectations: dict[str, frozenset[int]] = {}
        for rule_id, lines in expect.items():
            if not isinstance(rule_id, str) or rule_id not in known_rule_ids:
                errors.append(f"{label}: unknown rule '{rule_id}'")
                continue
            if not isinstance(lines, list) or not all(
                isinstance(line, int) and not isinstance(line, bool) for line in lines
            ):
                errors.append(f"{label}: expected lines for '{rule_id}' must be a list of ints")
                continue
            bad_lines = [line for line in lines if line < 1 or line > line_count]
            if bad_lines:
                errors.append(
                    f"{label}: expected lines {bad_lines} for '{rule_id}' are outside "
                    f"the file (1-{line_count} lines)"
                )
                continue
            expectations[rule_id] = frozenset(lines)
            covered.add(rule_id)

        cases.append(CorpusCase(path=case_path, language=language, expectations=expectations))

    if not cases and not errors:
        errors.append("manifest contains no cases")

    if errors:
        raise CorpusError(
            "invalid corpus manifest:\n" + "\n".join(f"  - {error}" for error in errors)
        )

    return GoldenCorpus(
        root=root, name=corpus_name, cases=tuple(cases), covered_rules=frozenset(covered)
    )

# Evals: golden corpus and rule quality

This directory holds Anaya's hand-labeled golden corpus and the published
quality report generated from it.

## Layout

- `corpus/manifest.yml` — the corpus manifest: every case file and its
  complete ground truth (every rule that should fire, per line).
- `corpus/python/<rule-id>/positive.py` — lines a competent reviewer endorses
  as findings for that rule (and any other rule that should also fire there).
- `corpus/python/<rule-id>/negative.py` — clean code that must produce no
  findings. Known false positives are deliberately excluded from expectations
  so they are measured, not hidden.
- `QUALITY_REPORT.md` — the generated baseline report. Regenerate it after
  changing rules or the corpus.

## Run the evaluation

```powershell
.\.venv\Scripts\python -m anaya.cli.main eval evals\corpus --format table
.\.venv\Scripts\python -m anaya.cli.main eval evals\corpus --format markdown --output evals\QUALITY_REPORT.md
```

The command loads the default pack set (or `--pack` selections), scans every
case file, and scores each rule at line level: a finding on an endorsed line
is a true positive, a finding on an unendorsed line is a false positive, and
an endorsed line without a finding is a false negative. Precision and recall
are reported per rule plus micro-averaged, with every mismatch listed.

## Rules for changing the corpus

1. Expectations are complete per file. If a rule fires on a line and a
   reviewer endorses it, add it to `expect` — do not leave silent overlaps.
2. A genuine false positive stays out of `expect` on purpose: it is a
   measured defect, and the fix belongs in the rule (with a corpus case
   proving it), not in the labels.
3. When a rule is renamed or deleted, the loader fails until the manifest is
   updated: the corpus cannot silently shrink.
4. Regenerate `QUALITY_REPORT.md` in the same change that moves the numbers.

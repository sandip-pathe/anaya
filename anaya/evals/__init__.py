"""Golden corpus and rule-quality evaluation.

The golden corpus is hand-labeled ground truth: small source files where a
competent reviewer has endorsed exactly which rules should fire on which
lines. The runner scans each case with the current rules and measures
per-rule precision and recall against that ground truth.
"""

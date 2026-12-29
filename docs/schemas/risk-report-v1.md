# Risk Report v1

The risk layer turns an exact-diff report into bounded, traceable features and
a configurable weighted score.

- schema_version is risk-report-v1.
- method is weighted_rule_score.
- score is 0–100.
- severity is LOW, MEDIUM or HIGH according to configured thresholds.
- features contains the normalized feature vector and two raw counters.
- Each change category saturates at five events by default. The highest
  semantic band contributes 0.2, 0.6 or 1.0 before weighting. Categories
  can overlap, particularly for table cells. Contributions link to change IDs.
- contributions ranks each non-zero weighted feature and its contribution.
- evidence carries change IDs and locations used for review.
- config records every weight and threshold used to calculate the score.

The default features cover content-change density, structural, formatting,
metadata, media and semantic-impact changes. Every feature is bounded before
scoring. The score expresses an anomaly review priority. It does not establish
tampering or a legal conclusion.

Use isolation_forest_score only with a separately prepared feature dataset. It
requires scikit-learn and uses a fixed random seed. The model is an optional
benchmark alongside the transparent rule score and does not replace its evidence.

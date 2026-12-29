import pytest

from docforensics.risk import (
    RiskConfig,
    analyze_report,
    extract_features,
    isolation_forest_score,
    score_risk,
)


def report(events):
    return {
        "original": {"filename": "a.docx"},
        "modified": {"filename": "b.docx"},
        "summary": {
            "total": len(events),
            "by_type": {
                kind: sum(event["type"] == kind for event in events)
                for kind in {event["type"] for event in events}
            },
        },
        "changes": events,
    }


def test_feature_extraction_is_bounded_and_category_based():
    result = report(
        [
            {"id": "1", "type": "text.replacement"},
            {"id": "2", "type": "format.run.modified"},
            {"id": "3", "type": "image.modified"},
            {"id": "4", "type": "metadata.modified"},
            {"id": "5", "type": "package.part.modified"},
        ]
    )
    features = extract_features(result, [{"semantic_impact": "HIGH"}])
    assert features["content_change_density"] == 0.2
    assert features["formatting_change"] == 0.2
    assert features["semantic_impact"] == 1.0
    assert all(
        0 <= value <= 1
        for key, value in features.items()
        if key.endswith(("density", "change", "impact"))
    )


def test_score_is_reproducible_traceable_and_thresholded():
    config = RiskConfig(
        weights={"content_change_density": 1.0, "metadata_change": 1.0},
        low_max=20,
        medium_max=60,
    )
    result = score_risk(
        {"content_change_density": 0.5, "metadata_change": 0.5},
        config=config,
        evidence=[{"change_id": "chg-1", "type": "text.replacement"}],
    )
    assert result["score"] == 50.0
    assert result["severity"] == "MEDIUM"
    assert [item["feature"] for item in result["contributions"]] == [
        "content_change_density",
        "metadata_change",
    ]
    assert result == score_risk(
        {"content_change_density": 0.5, "metadata_change": 0.5},
        config=config,
        evidence=[{"change_id": "chg-1", "type": "text.replacement"}],
    )


def test_analyze_report_contains_top_evidence_and_source():
    result = analyze_report(
        report([{"id": "1", "type": "text.replacement", "location": {}}])
    )
    assert result["schema_version"] == "risk-report-v1"
    assert result["method"] == "weighted_rule_score"
    assert result["source"]["original"]["filename"] == "a.docx"
    assert result["evidence"][0]["change_id"] == "1"


def test_isolation_forest_is_optional_and_reproducible():
    pytest.importorskip("sklearn")
    rows = [
        {"content_change_density": 0.0, "metadata_change": 0.0},
        {"content_change_density": 0.1, "metadata_change": 0.0},
        {"content_change_density": 1.0, "metadata_change": 1.0},
    ]
    scores = isolation_forest_score(rows)
    assert len(scores) == 3
    assert all(0 <= value <= 1 for value in scores)
    assert scores == isolation_forest_score(rows)

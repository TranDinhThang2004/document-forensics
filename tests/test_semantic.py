from docforensics.semantic import (
    HashEmbedding,
    SemanticConfig,
    batch_compare,
    compare_text,
    create_backend,
)


def test_hash_backend_is_deterministic_and_unicode_aware():
    config = SemanticConfig(backend="hash", dimension=128, ngram_size=3)
    backend = create_backend(config)
    assert isinstance(backend, HashEmbedding)
    assert backend.encode(["Đã duyệt"]) == backend.encode(["Đã duyệt"])
    assert len(backend.encode(["Đã duyệt"])[0]) == 128


def test_compare_text_exposes_context_and_transparent_features():
    result = compare_text(
        "Gia hạn hợp đồng 12 tháng",
        "Gia hạn hợp đồng 24 tháng",
        context_original="Điều khoản thời hạn",
        context_modified="Điều khoản thời hạn",
        config=SemanticConfig(backend="hash", dimension=256),
    )
    assert result["schema_version"] == "semantic-features-v1"
    assert result["backend"] == "hash-char-ngram-v1"
    assert result["context_used"] is True
    assert 0 <= result["similarity"] <= 1
    assert result["lexical"]["added_token_count"] == 1
    assert result["lexical"]["removed_token_count"] == 1
    assert result["semantic_impact"] in {"LOW", "MEDIUM", "HIGH"}


def test_batch_is_single_backend_call_shape_and_validates_contexts():
    pairs = [("Giữ nguyên", "Giữ nguyên"), ("Cũ", "Mới")]
    contexts = [("Điều 1", "Điều 1"), ("Điều 2", "Điều 2")]
    results = batch_compare(
        pairs, contexts=contexts, config=SemanticConfig(backend="hash", dimension=128)
    )
    assert len(results) == 2
    assert results[0]["similarity"] == 1.0
    assert all(result["context_used"] for result in results)
    try:
        batch_compare(pairs, contexts=[("", "")])
    except ValueError as error:
        assert "same length" in str(error)
    else:
        raise AssertionError("Expected context length validation")


def test_auto_backend_falls_back_without_optional_model(tmp_path):
    backend = create_backend(
        SemanticConfig(backend="auto", dimension=64, model_cache=str(tmp_path))
    )
    assert backend.name == "hash-char-ngram-v1"
    assert (
        compare_text("Gia hạn 12 tháng", "Gia hạn 24 tháng", backend=backend)[
            "lexical"
        ]["original_token_count"]
        == 4
    )

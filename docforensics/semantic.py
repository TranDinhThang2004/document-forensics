"""Configurable semantic similarity with a deterministic offline fallback."""

from __future__ import annotations

import hashlib
import math
import os
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Protocol

TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)


class EmbeddingBackend(Protocol):
    name: str
    dimension: int

    def encode(self, texts: list[str]) -> list[list[float]]: ...


@dataclass(frozen=True)
class SemanticConfig:
    backend: str = "auto"
    model_name: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    dimension: int = 512
    ngram_size: int = 3
    model_cache: str | None = None
    cpu: bool = True

    @classmethod
    def from_env(cls) -> SemanticConfig:
        return cls(
            backend=os.getenv("DOCFORENSICS_SEMANTIC_BACKEND", "auto"),
            model_name=os.getenv("DOCFORENSICS_SEMANTIC_MODEL", cls.model_name),
            dimension=int(os.getenv("DOCFORENSICS_SEMANTIC_DIMENSION", "512")),
            ngram_size=int(os.getenv("DOCFORENSICS_SEMANTIC_NGRAM", "3")),
            model_cache=os.getenv("DOCFORENSICS_MODEL_CACHE"),
            cpu=os.getenv("DOCFORENSICS_SEMANTIC_DEVICE", "cpu") == "cpu",
        )


class HashEmbedding:
    name = "hash-char-ngram-v1"

    def __init__(self, config: SemanticConfig) -> None:
        if config.dimension < 32 or config.ngram_size < 1:
            raise ValueError(
                "dimension must be at least 32 and ngram_size must be positive"
            )
        self.dimension = config.dimension
        self.ngram_size = config.ngram_size

    def encode(self, texts: list[str]) -> list[list[float]]:
        return [self._encode(text) for text in texts]

    def _encode(self, text: str) -> list[float]:
        normalized = " ".join(text.casefold().split())
        grams = [
            normalized[i : i + self.ngram_size]
            for i in range(max(0, len(normalized) - self.ngram_size + 1))
        ] or [normalized]
        vector = [0.0] * self.dimension
        for gram in grams:
            digest = hashlib.blake2b(gram.encode("utf-8"), digest_size=8).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimension
            vector[index] += -1.0 if digest[4] & 1 else 1.0
        norm = math.sqrt(sum(value * value for value in vector))
        return [value / norm for value in vector] if norm else vector


class SentenceTransformerEmbedding:
    name = "sentence-transformers"

    def __init__(self, config: SemanticConfig) -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as error:
            raise RuntimeError(
                "sentence-transformers is not installed. Use backend='hash' or install the optional dependency."
            ) from error
        kwargs: dict[str, Any] = {"device": "cpu" if config.cpu else None}
        if config.model_cache:
            kwargs["cache_folder"] = config.model_cache
        self.model = SentenceTransformer(config.model_name, **kwargs)
        self.dimension = int(self.model.get_sentence_embedding_dimension())

    def encode(self, texts: list[str]) -> list[list[float]]:
        return self.model.encode(
            texts,
            batch_size=32,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        ).tolist()


class MiniLM:
    name = "multilingual-MiniLM-L12-v2-onnx-int8"
    dimension = 384

    def __init__(self, folder):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=128)
        self.tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        self.model = ort.InferenceSession(
            str(folder / "model_quint8_avx2.onnx"),
            options,
            providers=["CPUExecutionProvider"],
        )

    def encode(self, texts):
        import numpy as np

        vectors = []
        for start in range(0, len(texts), 16):
            tokens = self.tokenizer.encode_batch(texts[start : start + 16])
            inputs = {
                "input_ids": np.asarray([t.ids for t in tokens], dtype=np.int64),
                "attention_mask": np.asarray(
                    [t.attention_mask for t in tokens], dtype=np.int64
                ),
                "token_type_ids": np.asarray(
                    [t.type_ids for t in tokens], dtype=np.int64
                ),
            }
            hidden = self.model.run(
                None, {item.name: inputs[item.name] for item in self.model.get_inputs()}
            )[0]
            pooled = (hidden * inputs["attention_mask"][:, :, None]).sum(axis=1)
            vectors.extend(
                (
                    pooled
                    / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12)
                ).tolist()
            )
        return vectors


@lru_cache(maxsize=2)
def _local_model(folder):
    return MiniLM(folder)


def create_backend(config: SemanticConfig | None = None) -> EmbeddingBackend:
    config = config or SemanticConfig.from_env()
    if config.backend in ("hash", "fallback"):
        return HashEmbedding(config)
    if config.backend in ("sentence-transformers", "transformer"):
        return SentenceTransformerEmbedding(config)
    if config.backend not in ("auto", "onnx"):
        raise ValueError("Unknown semantic backend")
    folder = (
        Path(config.model_cache)
        if config.model_cache
        else Path(__file__).resolve().parents[1] / "outputs/models/minilm"
    )
    if (folder / "model_quint8_avx2.onnx").is_file() and (
        folder / "tokenizer.json"
    ).is_file():
        try:
            return _local_model(folder)
        except ImportError:
            if config.backend == "onnx":
                raise
    if config.backend == "onnx":
        raise ValueError("Run scripts/setup_model.py to prepare MiniLM.")
    return HashEmbedding(config)


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if len(left) != len(right):
        raise ValueError("Embedding dimensions must match.")
    return max(-1.0, min(1.0, sum(a * b for a, b in zip(left, right))))


def _lexical_features(original: str, modified: str) -> dict[str, float]:
    before = TOKEN_RE.findall(original.casefold())
    after = TOKEN_RE.findall(modified.casefold())
    left, right = set(before), set(after)
    union = left | right
    return {
        "original_token_count": len(before),
        "modified_token_count": len(after),
        "added_token_count": len(right - left),
        "removed_token_count": len(left - right),
        "token_jaccard": len(left & right) / len(union) if union else 1.0,
        "length_ratio": len(modified) / len(original)
        if original
        else (1.0 if not modified else 0.0),
    }


def impact_band(similarity: float, lexical: dict[str, float]) -> str:
    """A transparent development heuristic, not a trained impact classifier."""
    if similarity >= 0.88 and lexical["token_jaccard"] >= 0.75:
        return "LOW"
    if similarity >= 0.62 and lexical["token_jaccard"] >= 0.35:
        return "MEDIUM"
    return "HIGH"


def compare_text(
    original: str,
    modified: str,
    *,
    context_original: str = "",
    context_modified: str = "",
    backend: EmbeddingBackend | None = None,
    config: SemanticConfig | None = None,
) -> dict[str, Any]:
    """Return features. Similarity is not a tampering probability."""
    backend = backend or create_backend(config)
    first = f"{context_original}\n{original}".strip()
    second = f"{context_modified}\n{modified}".strip()
    vectors = backend.encode([first, second])
    similarity = cosine_similarity(vectors[0], vectors[1])
    lexical = _lexical_features(original, modified)
    return {
        "schema_version": "semantic-features-v1",
        "backend": backend.name,
        "embedding_dimension": backend.dimension,
        "similarity": round(similarity, 8),
        "semantic_impact": impact_band(similarity, lexical),
        "context_used": bool(context_original or context_modified),
        "lexical": lexical,
    }


def batch_compare(
    pairs: list[tuple[str, str]],
    *,
    contexts: list[tuple[str, str]] | None = None,
    backend: EmbeddingBackend | None = None,
    config: SemanticConfig | None = None,
) -> list[dict[str, Any]]:
    if contexts is not None and len(contexts) != len(pairs):
        raise ValueError("contexts must have the same length as pairs.")
    if not pairs:
        return []
    backend = backend or create_backend(config)
    contexts = contexts or [("", "")] * len(pairs)
    texts = []
    for pair, context in zip(pairs, contexts):
        texts.append(f"{context[0]}\n{pair[0]}".strip())
    for pair, context in zip(pairs, contexts):
        texts.append(f"{context[1]}\n{pair[1]}".strip())
    vectors = backend.encode(texts)
    results = []
    for index, (original, modified) in enumerate(pairs):
        lexical = _lexical_features(original, modified)
        similarity = cosine_similarity(vectors[index], vectors[index + len(pairs)])
        results.append(
            {
                "schema_version": "semantic-features-v1",
                "backend": backend.name,
                "embedding_dimension": backend.dimension,
                "similarity": round(similarity, 8),
                "semantic_impact": impact_band(similarity, lexical),
                "context_used": bool(any(contexts[index])),
                "lexical": lexical,
            }
        )
    return results

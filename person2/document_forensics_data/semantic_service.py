"""Attach optional semantic-impact results to exact change events."""

import logging
from pathlib import Path

from .contract_features import CONTRACT_FEATURES, CONTRACT_VERSION, extra
from .dataset_io import read_json
from .semantic_dataset import LABELS
from .semantic_embeddings import EncoderUnavailable, MiniLMEncoder
from .semantic_features import FEATURES, SemanticInput, extract_features

LOGGER = logging.getLogger(__name__)
METHOD = "context_logistic"
MODEL_VERSION = "1.0.0"
TEXT_EVENTS = {"text_insertion", "text_deletion", "text_replacement"}


def _state(status: str, reason: str) -> dict:
    return {"status": status, "reason": reason}


class SemanticImpactService:
    """Load once per backend process; decline scoring when assets or context are unavailable."""

    def __init__(self, encoder=None, classifier: dict | None = None) -> None:
        self.encoder = encoder
        self.classifier = classifier

    @classmethod
    def load(
        cls,
        config_path: Path,
        model_dir: Path,
        classifier_path: Path,
        device: str = "auto",
    ) -> "SemanticImpactService":
        """Initialize matching encoder/classifier artifacts with an explicit fallback."""
        try:
            import numpy as np

            config = read_json(config_path)
            classifier = read_json(classifier_path)
            version = classifier.get("model_version", MODEL_VERSION)
            feature_names = {
                MODEL_VERSION: FEATURES,
                CONTRACT_VERSION: CONTRACT_FEATURES,
            }[version]
            expected_encoder = {
                "id": config["model_id"],
                "revision": config["revision"],
                "assets": config["sha256"],
            }
            if (
                classifier["schema_version"] != MODEL_VERSION
                or classifier["method"] != METHOD
                or classifier["feature_names"] != list(feature_names)
                or classifier["encoder"] != expected_encoder
                or classifier["max_tokens"] != config["max_tokens"]
                or len(classifier["classes"]) != len(LABELS)
                or set(classifier["classes"]) != set(LABELS)
            ):
                raise ValueError(
                    "Classifier version, tokenizer or encoder configuration is incompatible"
                )
            for key, shape in (
                ("scaler_mean", (len(feature_names),)),
                ("scaler_scale", (len(feature_names),)),
                ("coefficients", (len(LABELS), len(feature_names))),
                ("intercept", (len(LABELS),)),
            ):
                value = np.asarray(classifier[key], dtype=float)
                if (
                    value.shape != shape
                    or not np.isfinite(value).all()
                    or (key == "scaler_scale" and (value <= 0).any())
                ):
                    raise ValueError(f"Invalid classifier parameter: {key}")
                classifier[key] = value
            return cls(MiniLMEncoder(config, model_dir, device), classifier)
        except (
            ModuleNotFoundError,
            OSError,
            EncoderUnavailable,
            ValueError,
            KeyError,
            TypeError,
        ) as exc:
            LOGGER.warning("Semantic impact unavailable: %s", exc)
            return cls()

    def score(
        self, events: list[dict], contexts: dict[str, SemanticInput]
    ) -> list[dict]:
        """Return status/results in event order without modifying any input event."""
        results = []
        ready = []
        for event in events:
            kind = event.get("change_type", event.get("type"))
            context = contexts.get(event.get("event_id", event.get("id")))
            if kind not in TEXT_EVENTS:
                results.append(_state("not_applicable", "non_text_change"))
            elif not context or not all(
                (
                    context.before,
                    context.after,
                    context.before_paragraph,
                    context.after_paragraph,
                )
            ):
                results.append(_state("unavailable", "missing_context"))
            elif self.encoder is None or self.classifier is None:
                results.append(_state("unavailable", "model_unavailable"))
            else:
                ready.append((len(results), context))
                results.append(_state("unavailable", "inference_failed"))
        if not ready:
            return results
        try:
            import numpy as np

            features, _ = extract_features(
                [context for _, context in ready], self.encoder
            )
            model = self.classifier
            version = model.get("model_version", MODEL_VERSION)
            if version == CONTRACT_VERSION:
                for row, (_, context) in zip(features, ready, strict=True):
                    row.extend(extra(context))
            scaled = (np.asarray(features) - model["scaler_mean"]) / model[
                "scaler_scale"
            ]
            winner = np.argmax(
                scaled @ model["coefficients"].T + model["intercept"], axis=1
            )
            for (position, _), row, index in zip(ready, features, winner, strict=True):
                results[position] = {
                    "status": "scored",
                    "label": model["classes"][index],
                    "method": METHOD,
                    "model_version": version,
                    "similarity": row[0],
                    "context_similarity": row[1],
                }
        except (EncoderUnavailable, ValueError) as exc:
            LOGGER.warning("Semantic inference unavailable: %s", exc)
        return results

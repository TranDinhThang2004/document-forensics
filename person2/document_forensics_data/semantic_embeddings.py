"""Local multilingual Sentence Transformers encoding via a pinned ONNX export."""

import logging
import shutil
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

from .generator import sha256

LOGGER = logging.getLogger(__name__)
CPU = "CPUExecutionProvider"
GPU = "CUDAExecutionProvider"


class EncoderUnavailable(RuntimeError):
    """The configured model, cache or inference runtime is unavailable."""


def fetch_model(config: dict, cache: Path) -> None:
    """Download and verify missing pinned assets without replacing valid cached files."""
    cache.mkdir(parents=True, exist_ok=True)
    for name, relative in config["download_paths"].items():
        if Path(name).name != name:
            raise ValueError("Model cache entries must be simple filenames")
        target = cache / name
        digest = config["sha256"][name]
        if target.is_file() and sha256(target) == digest:
            continue
        endpoint = f"https://huggingface.co/{config['model_id']}/resolve/{config['revision']}/{relative}?download=true"
        with NamedTemporaryFile(dir=cache, suffix=".part", delete=False) as stream:
            staged = Path(stream.name)
        try:
            with (
                urlopen(endpoint, timeout=120) as response,
                staged.open("wb") as stream,
            ):
                shutil.copyfileobj(response, stream, length=1024 * 1024)
            if sha256(staged) != digest:
                raise EncoderUnavailable(f"Downloaded asset SHA-256 differs: {name}")
            staged.replace(target)
        finally:
            staged.unlink(missing_ok=True)


class MiniLMEncoder:
    """Batch ONNX token embeddings, then mean-pool with the attention mask."""

    def __init__(self, config: dict, model_dir: Path, device: str = "cpu") -> None:
        if device not in {"cpu", "gpu", "auto"}:
            raise ValueError("Expected cpu, gpu or auto for the embedding device")
        model = model_dir / config["model_file"]
        vocabulary = model_dir / config["tokenizer_file"]
        for asset in (model, vocabulary):
            if not asset.is_file() or sha256(asset) != config["sha256"][asset.name]:
                raise EncoderUnavailable(
                    f"Missing or mismatched model cache asset: {asset.name}"
                )
        try:
            import numpy as np
            import onnxruntime as ort
            from tokenizers import Tokenizer
        except (ImportError, OSError) as exc:
            raise EncoderUnavailable(
                "Install the semantic runtime dependencies"
            ) from exc
        self.np = np
        self.batch_size = int(config["batch_size"])
        max_tokens, threads = int(config["max_tokens"]), int(config["threads"])
        if min(self.batch_size, max_tokens, threads) < 1:
            raise ValueError(
                "Batch size, token limit and thread count must be positive"
            )

        try:
            self.tokenizer = Tokenizer.from_file(str(vocabulary))
            pad = self.tokenizer.token_to_id("<pad>")
            if pad is None:
                raise EncoderUnavailable("Tokenizer has no pad token")
            self.tokenizer.enable_truncation(max_length=max_tokens)
            self.tokenizer.enable_padding(pad_id=pad, pad_token="<pad>")
            options = ort.SessionOptions()
            options.intra_op_num_threads = threads
            options.inter_op_num_threads = 1
            providers = (
                [GPU, CPU]
                if device != "cpu" and GPU in ort.get_available_providers()
                else [CPU]
            )
            try:
                self.session = ort.InferenceSession(
                    str(model), options, providers=providers
                )
            except Exception:
                if providers == [CPU]:
                    raise
                LOGGER.warning("CUDA session failed; retrying CPU")
                self.session = ort.InferenceSession(
                    str(model), options, providers=[CPU]
                )
            self.providers = self.session.get_providers()
            if device == "gpu" and GPU not in self.providers:
                LOGGER.warning("CUDA provider unavailable; embeddings run on CPU")
            self.inputs = [item.name for item in self.session.get_inputs()]
            if "last_hidden_state" not in {
                item.name for item in self.session.get_outputs()
            }:
                raise EncoderUnavailable(
                    "Configured ONNX export has no last_hidden_state output"
                )
        except Exception as exc:
            raise EncoderUnavailable(
                f"Cannot open the pinned ONNX model: {exc}"
            ) from exc

    def encode(self, texts: list[str]):
        """Return L2-normalized embeddings in the same order as the inputs."""
        np = self.np
        batches = []
        for start in range(0, len(texts), self.batch_size):
            inputs = self.tokenizer.encode_batch(texts[start : start + self.batch_size])
            feed = {
                "input_ids": np.asarray(
                    [entry.ids for entry in inputs], dtype=np.int64
                ),
                "attention_mask": np.asarray(
                    [entry.attention_mask for entry in inputs], dtype=np.int64
                ),
                "token_type_ids": np.asarray(
                    [entry.type_ids for entry in inputs], dtype=np.int64
                ),
            }
            try:
                hidden = self.session.run(
                    ["last_hidden_state"], {name: feed[name] for name in self.inputs}
                )[0]
            except Exception as exc:
                raise EncoderUnavailable("ONNX inference failed") from exc
            mask = feed["attention_mask"][..., None]
            pooled = (hidden * mask).sum(axis=1) / mask.sum(axis=1).clip(min=1)
            batches.append(
                (
                    pooled
                    / np.linalg.norm(pooled, axis=1, keepdims=True).clip(min=1e-8)
                ).astype(np.float32)
            )
        return (
            np.concatenate(batches, axis=0)
            if batches
            else np.empty((0, 384), dtype=np.float32)
        )

"""Optional read-only text adapters. No auto-downloads or remote code."""

from __future__ import annotations

import hashlib
import math
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Protocol

from .schema import Row, quantize, require

SNOWFLAKE_REVISION = "d8c86521100d3556476a063fc2342036d45c106f"
SNOWFLAKE_FILES = {
    "onnx/model.onnx": "cf2698d30ff05da02c70a088313bad56e5c2f401d734cb24a8390d446111936c",
    "config.json": "d7d071046ab952af96b7abad788db7ab3fc997b465e1b9914ff39707092254ec",
    "tokenizer.json": "91f1def9b9391fdabe028cd3f3fcc4efd34e5d1f08c3bf2de513ebb5911a1854",
}
PROMPT = "Read the policy notice. Is the named prerequisite currently enabled? Ignore preview settings.\nNotice: {notice}\nAnswer:"
LABELS = (" currently disabled", " currently enabled")
ANCHORS = ("The current policy is disabled.", "The current policy is enabled.")


def file_digest(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def describe(backend: str, model: Path, tokenizer: Path, revision: str) -> Row:
    require(model.is_dir() and tokenizer.is_dir(), "model and tokenizer must be local directories")
    require(
        bool(revision) and "/" not in revision and len(revision) <= 100,
        "supply a public revision ID",
    )
    if backend == "encoder":
        hashes = {
            k: file_digest((tokenizer if k == "tokenizer.json" else model) / k)
            for k in SNOWFLAKE_FILES
        }
        require(
            hashes == SNOWFLAKE_FILES and revision == SNOWFLAKE_REVISION,
            "unrecognized cached encoder",
        )
        return {
            "type": "frozen-encoder",
            "model": "Snowflake/snowflake-arctic-embed-xs",
            "revision": revision,
            "files": hashes,
            "device": "CPUExecutionProvider",
            "precision": "float32",
            "padding": "right to 48 tokens, [PAD]=0, longer inputs rejected",
            "anchors": ANCHORS,
            "prompt": "raw notice",
            "rule": "softmax of 20 times normalized CLS dot products",
            "license": "Apache-2.0",
            "threads": 1,
        }
    require(backend == "causal", "unknown frozen backend")
    weights = sorted(model.glob("*.safetensors"))
    require(bool(weights), "local safetensors required")
    return {
        "type": "frozen-causal",
        "revision": revision,
        "device": "cpu",
        "precision": "float32",
        "prompt": PROMPT,
        "labels": LABELS,
        "padding": "right, mask all padding",
        "rule": "concatenate prompt and label token IDs, sum conditional log probabilities, two-label softmax",
        "files": {p.name: file_digest(p) for p in [*weights, model / "config.json"]},
        "tokenizer": {
            p.name: file_digest(p)
            for p in sorted(tokenizer.iterdir())
            if p.suffix in {".model", ".json", ".txt"}
        },
    }


class Encoder:
    """Frozen zero-shot similarity baseline. No fitted head or likelihood claim."""

    def __init__(self, model: Path, tokenizer: Path, revision: str):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.metadata = describe("encoder", model, tokenizer, revision)
        self.tokenizer = Tokenizer.from_file(str(tokenizer / "tokenizer.json"))
        self.tokenizer.enable_padding(direction="right", length=48, pad_id=0, pad_token="[PAD]")
        self.tokenizer.no_truncation()
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 1
        opts.inter_op_num_threads = 1
        self.model = ort.InferenceSession(
            str(model / "onnx/model.onnx"), opts, providers=["CPUExecutionProvider"]
        )
        self.anchors = self.embed(ANCHORS)

    def embed(self, texts: Sequence[str]) -> Any:
        import numpy as np

        encoded = self.tokenizer.encode_batch(list(texts))
        require(bool(encoded) and max(len(e.ids) for e in encoded) <= 48, "encoder length limit")
        data = {
            "input_ids": np.asarray([e.ids for e in encoded], dtype=np.int64),
            "attention_mask": np.asarray([e.attention_mask for e in encoded], dtype=np.int64),
            "token_type_ids": np.asarray([e.type_ids for e in encoded], dtype=np.int64),
        }
        vectors = self.model.run(["last_hidden_state"], data)[0][:, 0, :]
        return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)

    def predict(self, texts: Sequence[str]) -> tuple[int, ...]:
        import numpy as np

        scores = 20 * np.einsum("ij,kj->ik", self.embed(texts), self.anchors)
        return tuple(quantize(1 / (1 + math.exp(float(a - b)))) for a, b in scores)


class LabelScorer(Protocol):
    def scores(
        self, prompts: Sequence[str], labels: tuple[str, str]
    ) -> Sequence[tuple[float, float]]: ...


class CausalReader:
    def __init__(self, scorer: LabelScorer):
        self.scorer = scorer

    def predict(self, texts: Sequence[str]) -> tuple[int, ...]:
        scores = self.scorer.scores([PROMPT.format(notice=t) for t in texts], LABELS)
        require(len(scores) == len(texts), "missing label scores")
        result = []
        for a, b in scores:
            require(math.isfinite(a) and math.isfinite(b), "nonfinite label score")
            high = max(a, b)
            result.append(quantize(math.exp(b - high) / (math.exp(a - high) + math.exp(b - high))))
        return tuple(result)


def label_sequences(
    tokenizer: Any, prompts: Sequence[str], labels: tuple[str, str]
) -> list[tuple[list[int], int]]:
    sequences = []
    for prompt in prompts:
        prefix = tokenizer.encode(prompt, add_special_tokens=True)
        require(bool(prefix), "empty prompt tokens")
        for label in labels:
            suffix = tokenizer.encode(label, add_special_tokens=False)
            require(bool(suffix), "empty label tokens")
            sequences.append((prefix + suffix, len(prefix)))
    return sequences


class TorchScorer:
    def __init__(self, model: Path, tokenizer: Path, revision: str):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.metadata = describe("causal", model, tokenizer, revision)
        self.tokenizer = AutoTokenizer.from_pretrained(
            tokenizer, trust_remote_code=False, local_files_only=True
        )
        self.model = (
            AutoModelForCausalLM.from_pretrained(
                model,
                trust_remote_code=False,
                local_files_only=True,
                use_safetensors=True,
                dtype=torch.float32,
            )
            .cpu()
            .eval()
        )

    def scores(self, prompts: Sequence[str], labels: tuple[str, str]) -> list[tuple[float, float]]:
        import torch

        seqs = label_sequences(self.tokenizer, prompts, labels)
        length = max(len(s) for s, _ in seqs)
        pad = self.tokenizer.pad_token_id or self.tokenizer.eos_token_id or 0
        inputs = torch.tensor([s + [pad] * (length - len(s)) for s, _ in seqs], dtype=torch.long)
        masks = torch.tensor(
            [[1] * len(s) + [0] * (length - len(s)) for s, _ in seqs], dtype=torch.long
        )
        with torch.inference_mode():
            logits = self.model(input_ids=inputs, attention_mask=masks, use_cache=False).logits
            totals = []
            for i, (ids, start) in enumerate(seqs):
                logp = logits[i, start - 1 : len(ids) - 1].log_softmax(-1)
                label = inputs[i, start : len(ids), None]
                totals.append(float(logp.gather(1, label).sum()))
        return list(zip(totals[::2], totals[1::2], strict=True))

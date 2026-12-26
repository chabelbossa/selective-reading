"""Optional independent feed construction for a sealed encoder run.

Recompute every held-back notice in isolation with the pinned model. Compare
each score and non-padding token count with all recorded batch predictions.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import numpy as np
import onnxruntime
from tokenizers import Tokenizer

from aletheia.evidence import integrity, rows
from aletheia.frozen import describe
from aletheia.schema import dumps, read, require


def check(run, model):
    seal = integrity(run)
    meta = read(run / "manifest.json")
    require(meta["backend"] == "encoder", "requires an encoder bundle")
    recipe = meta["model_recipe"]
    spec = describe("encoder", model, model, recipe["revision"])
    require(dumps(recipe) == dumps(spec | {"cheap": "unigram-nb"}), "model fingerprint mismatch")
    tok = Tokenizer.from_file(str(model / "tokenizer.json"))
    tok.no_padding()
    tok.no_truncation()
    opts = onnxruntime.SessionOptions()
    opts.intra_op_num_threads = opts.inter_op_num_threads = 1
    session = onnxruntime.InferenceSession(
        str(model / "onnx/model.onnx"), opts, providers=["CPUExecutionProvider"]
    )

    def unit(text):
        enc = tok.encode(text)
        n = len(enc.ids)
        require(0 < n <= 48, "invalid input length")
        inputs = {"input_ids": enc.ids, "token_type_ids": enc.type_ids, "attention_mask": [1] * n}
        feed = {
            key: np.array([value + [0] * (48 - n)], dtype=np.int64) for key, value in inputs.items()
        }
        cls = session.run(["last_hidden_state"], feed)[0][:, 0, :]
        return cls / np.linalg.norm(cls, axis=1, keepdims=True), n

    anchors = np.vstack([unit(text)[0] for text in spec["anchors"]])
    selected = defaultdict(dict)
    for row in rows(run / "readings.jsonl"):
        bucket = selected[row["key"]]
        require(row["seed"] not in bucket, "duplicate seed")
        bucket[row["seed"]] = row
    total = groups = compared = 0
    seeds = meta["config"]["model_seeds"]
    for case in rows(run / "cases.jsonl"):
        if case["split"] == "train":
            continue
        groups += 1
        bucket = selected.pop(case["key"])
        require(sorted(bucket) == sorted(seeds), "missing seed")
        for r in bucket.values():
            require(
                len(r["values"]["paid"]) == len(r["lengths"]["paid"]) == len(case["texts"]),
                "batch length",
            )
        for i, sentence in enumerate(case["texts"]):
            u, length = unit(sentence)
            # Reproduce the declared float32 reduction order and half-up grid.
            a, b = 20 * np.einsum("ij,kj->ik", u, anchors)[0]
            p = 1 / (1 + math.exp(float(a - b)))
            estimate = int(
                (Decimal(str(p)) * 1000000).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
            )
            total += 1
            for r in bucket.values():
                require(r["values"]["paid"][i] == estimate, "frozen prediction mismatch")
                require(r["lengths"]["paid"][i] == length, "token count mismatch")
                compared += 1
    require(not selected, "orphaned readings")
    print(
        json.dumps(
            {
                "id": seal["id"],
                "revision": spec["revision"],
                "provider": session.get_providers(),
                "cases": groups,
                "individual_inferences": total,
                "batch_items_checked": compared,
                "seeds": seeds,
                "grid_discrepancies": 0,
                "token_count_discrepancies": 0,
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run", required=True, type=Path)
    p.add_argument("--model", required=True, type=Path)
    args = p.parse_args()
    check(args.run, args.model)

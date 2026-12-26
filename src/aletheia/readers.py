"""Training and evaluation side of the fallible reading boundary.

The policy receives integer predictions for requested items only. Neither
the local classifier nor an optional frozen adapter accepts a Case.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence
from typing import Any, Protocol

from .generator import Case, rng, words
from .learning import dense_fit
from .schema import GRID, Row, quantize, require


class Reader(Protocol):
    def predict(self, texts: Sequence[str]) -> tuple[int, ...]: ...


SIMULATION: Row = {
    "backend": "simulated",
    "cheap_flip": 0.20,
    "paid_flip": 0.08,
    "cheap_confidence": [550000, 950000],
    "paid_confidence": [650000, 990000],
    "correlated_shared_flip": 0.15,
}


def simulate(case: Case, root: int, seed: int) -> dict[str, tuple[int, ...]]:
    """Preassign potential outcomes, never expose this table to an action policy."""
    shared = (
        case.split == "correlated"
        and rng(root, "shared-error", case.group, seed).random()
        < SIMULATION["correlated_shared_flip"]
    )
    result = {}
    # Match the stochastic event by original fact, including for renamed siblings.
    for name in ("cheap", "paid"):
        values = []
        for j, bit in enumerate(case.truth):
            identity = case.graph.facts[j]
            if case.variant == "renamed":
                from .generator import generate_graph

                parent = generate_graph(root, case.split, case.trial)
                names = rng(root, "rename", case.group)
                from .generator import NAMES

                order = names.sample([f for f in NAMES if f not in parent.facts], len(parent.facts))
                identity = parent.facts[order.index(identity)]
            flip = (
                shared
                or rng(root, "flip", case.group, seed, name, identity).random()
                < SIMULATION[name + "_flip"]
            )
            magnitude = rng(root, "magnitude", case.group, seed, name, identity).randint(
                *SIMULATION[name + "_confidence"]
            )
            values.append(magnitude if (bit == "1") != flip else GRID - magnitude)
        result[name] = tuple(values)
    return result


def tokens(text: str, order: int) -> list[str]:
    seq = words(text)
    return [" ".join(seq[i : i + n]) for n in range(1, order + 1) for i in range(len(seq) - n + 1)]


def matrix(texts: Sequence[str], vocabulary: dict[str, int], order: int) -> Any:
    import numpy as np

    x = np.zeros((len(texts), len(vocabulary)))
    for i, text in enumerate(texts):
        for key, count in Counter(tokens(text, order)).items():
            if key in vocabulary:
                x[i, vocabulary[key]] = count
    return x


class LocalReader:
    """A single matrix call predicts all the notices in the supplied batch."""

    def __init__(self, params: Row):
        import numpy as np

        self.vocab = {k: i for i, k in enumerate(params["vocabulary"])}
        self.layers = [np.asarray(a) for a in params["layers"]]
        self.order = int(params["order"])
        self.temperature = float(params["temperature"])

    def logits(self, texts: Sequence[str]) -> Any:
        import numpy as np

        x = matrix(texts, self.vocab, self.order)
        if len(self.layers) == 4:
            x = np.tanh(np.einsum("ij,jk->ik", x, self.layers[0]) + self.layers[1])
        return (np.einsum("ij,jk->ik", x, self.layers[-2]) + self.layers[-1]).ravel()

    def predict(self, texts: Sequence[str]) -> tuple[int, ...]:
        return tuple(
            quantize(1 / (1 + math.exp(-float(v) / self.temperature))) for v in self.logits(texts)
        )


def labeled(cases: Sequence[Case], split: str) -> tuple[list[str], list[int]]:
    require(
        bool(cases) and all(c.split == split and c.variant == "base" for c in cases),
        f"expected only {split} groups",
    )
    return [text for c in cases for text in c.texts], [int(b) for c in cases for b in c.truth]


def train_readers(train: Sequence[Case], validation: Sequence[Case], seed: int) -> Row:
    import numpy as np

    texts, labels = labeled(train, "train")
    vtexts, vlabels = labeled(validation, "validation")
    require(not {c.group for c in train}.intersection(c.group for c in validation), "leaked group")
    y = np.asarray(labels)
    models: Row = {}
    for name, order, width in (("cheap", 1, 0), ("bigram", 2, 0), ("paid", 3, 24)):
        vocabulary = sorted({k for t in texts for k in tokens(t, order)})
        x = matrix(texts, {k: i for i, k in enumerate(vocabulary)}, order)
        if name == "cheap":
            # Laplace-smoothed multinomial naive Bayes on unigrams.
            counts = np.stack([x[y == cls].sum(axis=0) + 1 for cls in [0, 1]])
            logp = np.log(counts / counts.sum(axis=1, keepdims=True))
            bias = math.log((y.sum() + 1) / (len(y) - y.sum() + 1))
            model: Row = {
                "type": "unigram-nb",
                "layers": [(logp[1] - logp[0])[:, None].tolist(), [bias]],
                "parameters": len(vocabulary) + 1,
            }
        else:
            model = dense_fit(x, y, rng(seed, "reader", name).getrandbits(64), width, 300, True)
            model["type"] = "trigram-mlp" if width else "bigram-logistic"
        model.update(
            {
                "vocabulary": vocabulary,
                "order": order,
                "temperature": 1.0,
                "train_items": len(y),
                "validation_items": len(vlabels),
            }
        )
        logits = LocalReader(model).logits(vtexts)
        grid = (0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0)
        losses = [
            float(np.logaddexp(0, (1 - 2 * np.asarray(vlabels)) * logits / temp).mean())
            for temp in grid
        ]
        model["temperature"] = grid[losses.index(min(losses))]
        model["validation_nll"] = min(losses)
        models[name] = model
    return models


def reader_scores(
    labels: Sequence[int], predictions: Sequence[int], baseline: Sequence[int] | None = None
) -> Row:
    """Accuracy, Brier, log loss and ten equal-width reliability bins for bit=1."""
    require(bool(labels) and len(labels) == len(predictions), "reader observations missing")
    n = len(labels)
    errors = fixes = breaks = 0
    brier = loss = 0.0
    bins = [[0, 0, 0] for _ in range(10)]
    for i, (y, v) in enumerate(zip(labels, predictions, strict=True)):
        p = v / GRID
        err = (v >= GRID // 2) != bool(y)
        errors += err
        if baseline is not None:
            previous = (baseline[i] >= GRID // 2) != bool(y)
            fixes += int(previous and not err)
            breaks += int(not previous and err)
        brier += (p - y) ** 2
        loss -= math.log(max(1e-12, p if y else 1 - p))
        row = bins[min(9, v * 10 // GRID)]
        row[0] += 1
        row[1] += y
        row[2] += v
    return {
        "n": n,
        "errors": errors,
        "accuracy": 1 - errors / n,
        "brier": brier / n,
        "log_loss": loss / n,
        "ece": sum(abs(pos - psum / GRID) for _, pos, psum in bins) / n,
        "bins": bins,
        "fixes": fixes if baseline is not None else None,
        "breaks": breaks if baseline is not None else None,
    }

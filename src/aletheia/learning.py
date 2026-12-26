"""Small, inspectable CPU models. Only training and live prediction need NumPy."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from typing import Any

from .generator import Case, rng
from .policies import Features, Scorer, Selector, State
from .schema import Row, require
from .solver import Space


def dense_fit(
    x: Any, target: Any, seed: int, width: int, iterations: int, classification: bool
) -> Row:
    """One hidden tanh layer or logistic regression. Adam with L2 on weights."""
    import numpy as np

    n, d = x.shape
    random = np.random.default_rng(seed)
    dims = [d, width, 1] if width else [d, 1]
    params = []
    for a, b in zip(dims[:-1], dims[1:], strict=True):
        params.extend([random.normal(0, 1 / math.sqrt(a), (a, b)), np.zeros(b)])
    moments = [np.zeros_like(v) for v in params]
    squares = [np.zeros_like(v) for v in params]
    target = np.asarray(target).reshape(-1, 1)
    for t in range(1, iterations + 1):
        ids = random.integers(0, n, size=min(128, n))
        batch = x[ids]
        hidden = np.tanh(batch @ params[0] + params[1]) if width else batch
        output = hidden @ params[-2] + params[-1]
        if classification:
            output = 1 / (1 + np.exp(-np.clip(output, -50, 50)))
        delta = (output - target[ids]) / len(ids)
        grads = [hidden.T @ delta, delta.sum(axis=0)]
        if width:
            back = (delta @ params[-2].T) * (1 - hidden**2)
            grads = [batch.T @ back, back.sum(axis=0), *grads]
        for k, (param, grad) in enumerate(zip(params, grads, strict=True)):
            if k % 2 == 0:
                grad += 0.002 * param
            moments[k] = 0.9 * moments[k] + 0.1 * grad
            squares[k] = 0.999 * squares[k] + 0.001 * grad**2
            param -= (
                0.015 * (moments[k] / (1 - 0.9**t)) / (np.sqrt(squares[k] / (1 - 0.999**t)) + 1e-8)
            )
    require(all(bool(np.all(np.isfinite(p))) for p in params), "nonfinite training parameters")
    return {
        "layers": [p.tolist() for p in params],
        "parameters": sum(p.size for p in params),
        "width": width,
        "steps": iterations,
    }


@dataclass(frozen=True)
class Ranker:
    center: tuple[float, ...]
    scale: tuple[float, ...]
    fit: Row

    def predict(self, features: Features) -> float:
        z = [(x - c) / s for x, c, s in zip(features, self.center, self.scale, strict=True)]
        layers = self.fit["layers"]
        if self.fit["width"]:
            w, b = layers[:2]
            z = [
                math.tanh(b[j] + sum(x * row[j] for x, row in zip(z, w, strict=True)))
                for j in range(len(b))
            ]
        return float(layers[-1][0] + sum(x * row[0] for x, row in zip(z, layers[-2], strict=True)))

    def row(self) -> Row:
        return asdict(self)


def training_states(cases: Sequence[Case]) -> tuple[list[Features], list[float], Row]:
    samples = []
    targets = []
    states = ties = 0
    for c in cases:
        require(c.split == "train" and c.variant == "base", "ranker requires training groups only")
        s = Space(c.graph)
        selector = Selector(s)
        dp = selector.program()
        dp.solve(s.full)
        for mask, costs in dp.costs.items():
            if not costs:
                continue
            states += 1
            ties += int(len(dp.optimal(mask)) > 1)
            st = State(mask, (), tuple(costs), c.graph.budget, s.optimistic(mask))
            for j, x in selector.features(st).items():
                samples.append(x)
                targets.append((costs[j] - dp.totals[mask]) / mask.bit_count())
    require(bool(targets), "no informative training states")
    return (
        samples,
        targets,
        {
            "states": states,
            "optimal_ties": ties,
            "actions": len(samples),
            "groups": len(cases),
            "target": "uniform expected excess action cost",
        },
    )


def fit_rankers(data: tuple[list[Features], list[float], Row], seed: int) -> dict[str, Ranker]:
    import numpy as np

    features, targets, _ = data
    x = np.asarray(features, dtype=float)
    y = np.asarray(targets)
    mu = x.mean(axis=0)
    scale = x.std(axis=0)
    scale[scale < 1e-9] = 1
    z = (x - mu) / scale
    coefs = np.linalg.solve(z.T @ z + np.eye(z.shape[1]), z.T @ (y - y.mean()))
    ridge = {
        "layers": [coefs[:, None].tolist(), [float(y.mean())]],
        "width": 0,
        "parameters": len(mu) + 1,
        "penalty": 1,
    }
    fit = dense_fit(z, y, rng(seed, "mlp").getrandbits(64), 16, 400, False)
    return {
        name: Ranker(tuple(mu.tolist()), tuple(scale.tolist()), model)
        for name, model in [("linear", ridge), ("mlp", fit)]
    }


def restore_rankers(record: Row) -> dict[str, Scorer]:
    return {k: Ranker(tuple(v["center"]), tuple(v["scale"]), v["fit"]) for k, v in record.items()}

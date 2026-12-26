"""Public-state acquisition. No latent assignment, trial ID, seed or reader callback."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Protocol

from .acquisition import ADDITIONAL, Channel, Planner
from .records import Observation
from .schema import GRID, INF, Answer, SolverLimit, require
from .solver import Space, indices

type Features = tuple[float, ...]
EXACT = (
    "read_all",
    "random",
    "entropy",
    "path",
    "regions",
    "lookahead",
    "pair",
    "linear",
    "mlp",
    "optimal",
)
NOISY = ("cheap", "read_all", "random", "entropy", "path", "regions", "pair", "linear", "mlp")


class Scorer(Protocol):
    def predict(self, features: Features) -> float: ...


@dataclass(frozen=True, slots=True)
class State:
    subset: int
    history: tuple[Observation, ...]
    available: tuple[int, ...]
    remaining: int
    candidate: Answer
    estimates: tuple[int, ...] = ()
    scores: tuple[int, ...] = ()


def entropy(p: float) -> float:
    return 0.0 if p in (0, 1) else -(p * math.log2(p) + (1 - p) * math.log2(1 - p))


def split(space: Space, mask: int, j: int) -> tuple[int, int]:
    ones = space.ones[j] & mask
    return mask ^ ones, ones


def available(
    space: Space, subset: int, history: tuple[Observation, ...], informative: bool
) -> tuple[tuple[int, ...], int]:
    g = space.graph
    used = {o.fact for o in history}
    remaining = g.budget - sum(o.price for o in history)
    eligible = tuple(
        j
        for j, f in enumerate(g.facts)
        if f not in used
        and g.prices[j] <= remaining
        and (not informative or all(split(space, subset, j)))
    )
    return eligible, remaining


class DynamicProgram:
    """Store n*V rather than V. Integer costs make optimal ties exact."""

    def __init__(self, space: Space):
        if len(space.graph.facts) > 8:
            raise SolverLimit("DP capped at eight facts")
        self.space = space
        self.totals: dict[int, int] = {}
        self.costs: dict[int, dict[int, int]] = {}

    def solve(self, mask: int) -> int:
        if mask not in self.totals:
            options: dict[int, int] = {}
            if self.space.bounds(mask).solution is None:
                for j, price in enumerate(self.space.graph.prices):
                    left, right = split(self.space, mask, j)
                    if left and right:
                        options[j] = mask.bit_count() * price + self.solve(left) + self.solve(right)
                require(bool(options), "unresolved state without an informative split")
            self.costs[mask] = options
            self.totals[mask] = min(options.values(), default=0)
        return self.totals[mask]

    def value(self, mask: int) -> float:
        return self.solve(mask) / mask.bit_count()

    def optimal(self, mask: int) -> tuple[int, ...]:
        target = self.solve(mask)
        return tuple(j for j, v in self.costs[mask].items() if v == target)


class Selector:
    """Caches consequences of public worlds only. Random choices are supplied by the runtime."""

    def __init__(
        self, space: Space, rankers: dict[str, Scorer] | None = None, channel: Channel | None = None
    ):
        self.space = space
        self.rankers = rankers or {}
        self.channel = channel
        self._planner: Planner | None = None
        self.dp: DynamicProgram | None = None
        self._disjoint: tuple[tuple[int, int], ...] | None = None
        self.occurrences = [
            sum(any(x.removeprefix("-") == f for x in e.guard) for e in space.graph.edges)
            for f in space.graph.facts
        ]

    def program(self) -> DynamicProgram:
        if self.dp is None:
            self.dp = DynamicProgram(self.space)
        return self.dp

    def weights(self, state: State) -> dict[int, float]:
        ids = indices(state.subset)
        if not state.scores:
            return dict.fromkeys(ids, 1 / len(ids))
        weights = {i: math.exp(-4 * state.scores[i] / GRID) for i in ids}
        total = math.fsum(weights.values())
        return {i: p / total for i, p in weights.items()}

    def features(self, state: State) -> dict[int, Features]:
        s = self.space
        g = s.graph
        lo, hi, _ = s.bounds(state.subset)
        finite = hi != INF
        gap = hi - lo if finite else 0
        good = state.subset & s.accepting(state.candidate)
        weights = self.weights(state)
        result: dict[int, Features] = {}
        for j in state.available:
            price = g.prices[j]
            if state.scores:
                mass = [[], [], [], []]  # type: list[list[float]]
                for i, p in weights.items():
                    pos = (2 if good & (1 << i) else 0) + int(s.worlds[i][j])
                    mass[pos].append(p)
                b0, b1, g0, g1 = map(math.fsum, mass)
                pairs = g0 * b1 + g1 * b0
            else:
                bad = state.subset ^ good
                a, b = split(s, good, j)
                c, d = split(s, bad, j)
                pairs = (
                    a.bit_count() * d.bit_count() + b.bit_count() * c.bit_count()
                ) / state.subset.bit_count() ** 2
            h = self.uncertainty(state, j)
            result[j] = (
                h,
                price,
                h / price,
                pairs,
                pairs / price,
                self.occurrences[j],
                gap,
                float(not finite),
                state.subset.bit_count(),
                1 / price,
                float(pairs == 0),
                self.occurrences[j] / price,
            )
        return result

    def uncertainty(self, state: State, j: int) -> float:
        if state.scores:
            p = min(state.estimates[j], GRID - state.estimates[j]) / GRID
        else:
            a, b = split(self.space, state.subset, j)
            p = min(a.bit_count(), b.bit_count()) / state.subset.bit_count()
        return entropy(p)

    def regions(self, state: State) -> dict[int, float]:
        s = self.space
        if self._disjoint is None:
            self._disjoint = tuple(
                (i, k)
                for i in range(len(s.worlds))
                for k in range(i)
                if s.bounds((1 << i) | (1 << k)).solution is None
            )
        weights = self.weights(state)
        pairs = [
            (i, k, weights[i] * weights[k])
            for i, k in self._disjoint
            if i in weights and k in weights
        ]
        return {
            j: math.fsum(w for i, k, w in pairs if s.worlds[i][j] != s.worlds[k][j])
            / s.graph.prices[j]
            for j in state.available
        }

    def choose(self, name: str, state: State, draw: int | None = None) -> int:
        s = self.space
        g = s.graph
        actions = state.available
        require(bool(actions), "no available actions")

        def tie(j: int) -> tuple[int, str]:
            return g.prices[j], g.facts[j]

        def maximum(values: dict[int, float]) -> int:
            return min(actions, key=lambda j: (-values[j], *tie(j)))

        if name == "random":
            if draw is None or not 0 <= draw < len(actions):
                raise ValueError("random policy requires a valid independent draw")
            return actions[draw]
        if name == "read_all":
            return min(actions, key=lambda j: g.facts[j])
        if name == "optimal":
            require(
                not state.scores and g.budget >= sum(g.prices), "optimal requires unrestricted E"
            )
            return min(self.program().optimal(state.subset), key=tie)
        if name in ADDITIONAL:
            if self._planner is None:
                self._planner = Planner(self.space, self.channel)
            ratios = self._planner.scores(name, state)
            if any(ratios.values()):
                return min(actions, key=lambda j: (-ratios[j], *tie(j)))
        elif name == "path":
            # The lexicographically first minimum-cost jointly possible route.
            paths = [
                (s.best[i][0], s.best[i][1]) for i in indices(state.subset) if s.best[i][0] != INF
            ]
            if paths:
                route = min(paths)[1]
                for edge in s.path(route):
                    for literal in sorted(edge.guard, key=lambda x: x.removeprefix("-")):
                        j = g.facts.index(literal.removeprefix("-"))
                        if j in actions and all(split(s, state.subset, j)):
                            return j
        elif name == "lookahead":
            require(not state.scores, "one-step resolution is defined only for E")
            gains = {
                j: sum(
                    mask.bit_count()
                    for mask in split(s, state.subset, j)
                    if mask and s.bounds(mask).solution is not None
                )
                / g.prices[j]
                for j in actions
            }
            if any(gains.values()):
                return maximum(gains)
        elif name == "regions":
            scores = self.regions(state)
            if any(scores.values()):
                return maximum(scores)
        elif name == "pair":
            scores = {j: x[4] for j, x in self.features(state).items()}
            if any(scores.values()):
                return maximum(scores)
        elif name in ("linear", "mlp"):
            require(name in self.rankers, "missing learned ranker")
            return maximum(
                {j: -self.rankers[name].predict(x) for j, x in self.features(state).items()}
            )
        elif name != "entropy":
            raise ValueError(f"unknown selector {name}")
        return maximum({j: self.uncertainty(state, j) / g.prices[j] for j in actions})

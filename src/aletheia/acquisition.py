"""Small-world decision value and lookahead using only current public estimates."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from itertools import product
from typing import TYPE_CHECKING

from .schema import GRID, INF, Row, SolverLimit, integer, require
from .solver import Space, indices

if TYPE_CHECKING:
    from .policies import State

VALUE = ("voi", "voi2")
ADDITIONAL = (*VALUE, "margin")
type Mass = tuple[int, ...]
type Score = dict[int, Fraction]


def stratum(estimate: int) -> int:
    return int(estimate >= GRID // 4) + int(estimate >= 3 * GRID // 4)


@dataclass(frozen=True, slots=True)
class Signal:
    """P(paid positive | bit) as two numerators with a common denominator."""

    numerators: tuple[int, int]
    denominator: int
    estimates: tuple[int, int]

    def __post_init__(self) -> None:
        integer(self.denominator, 1)
        for value in self.numerators:
            integer(value, 0, self.denominator)
        integer(self.estimates[0], 0, GRID // 2 - 1)
        integer(self.estimates[1], GRID // 2, GRID)


IDENTITY = Signal((0, 1), 1, (0, GRID))


@dataclass(frozen=True, slots=True)
class Channel:
    bins: tuple[Signal, ...]

    @classmethod
    def load(cls, row: Row) -> Channel:
        require(len(row["bins"]) == 3, "missing response stratum")
        return cls(tuple(Signal((a, b), d, (lo, hi)) for a, b, d, lo, hi in row["bins"]))


def regions(space: Space) -> tuple[tuple[int, ...], ...]:
    """Inclusion-maximal acceptance sets. Noncanonical tied paths can matter."""
    g = space.graph
    masks = {space.accepting("NO_PLAN")}
    todo: list[tuple[str, tuple[str, ...]]] = [(g.source, ())]
    visited = 0
    while todo:
        node, path = todo.pop()
        visited += 1
        if visited > 8192:
            raise SolverLimit("decision value exceeded 8192 path prefixes")
        if node == g.goal:
            masks.add(space.accepting(path))
        else:
            todo.extend((e.dst, (*path, e.id)) for e in g.edges if e.src == node)
    kept: list[int] = []
    for mask in sorted(masks - {0}, key=lambda x: (-x.bit_count(), x)):
        if not any(mask & other == mask for other in kept):
            kept.append(mask)
    require(bool(kept), "empty acceptance family")
    return tuple(indices(mask) for mask in kept)


def mass(space: Space, state: State) -> Mass:
    if not state.scores:
        return tuple((state.subset >> i) & 1 for i in range(len(space.worlds)))
    # The common GRID**d denominator cancels. Never discard a possible world
    # just because a reader returned probability zero or one.
    weights = [1] * len(space.worlds)
    for j, estimate in enumerate(state.estimates):
        p = max(1000, min(GRID - 1000, estimate))
        for i, w in enumerate(space.worlds):
            weights[i] *= p if w[j] == "1" else GRID - p
    return tuple(weights)


@dataclass(frozen=True, slots=True)
class Test:
    positive: Mass
    denominator: int
    estimates: tuple[int, int]

    def split(self, weights: Mass) -> tuple[Mass, Mass]:
        pos = tuple(p * m for p, m in zip(self.positive, weights, strict=True))
        neg = tuple(self.denominator * m - x for m, x in zip(weights, pos, strict=True))
        return neg, pos


class Planner:
    """Use exact ratios, including ties, over the stated approximate response model."""

    def __init__(self, space: Space, channel: Channel | None):
        self.space = space
        self.channel = channel
        self._regions: tuple[tuple[int, ...], ...] | None = None
        self.cached: dict[tuple[str, int, tuple[int, ...], int], Score] = {}

    def test(self, state: State, j: int) -> Test:
        signal = IDENTITY
        if state.scores:
            if self.channel is None:
                raise ValueError("no validation response model in noisy lookahead")
            signal = self.channel.bins[stratum(state.estimates[j])]
        return Test(
            tuple(signal.numerators[int(w[j])] for w in self.space.worlds),
            signal.denominator,
            signal.estimates,
        )

    def covered(self, weights: Mass) -> int:
        if self._regions is None:
            self._regions = regions(self.space)
        return max(sum(map(weights.__getitem__, ids)) for ids in self._regions)

    def margin(self, weights: Mass, tests: dict[int, Test], state: State) -> Score:
        require(bool(state.scores), "margin lookahead requires estimates")
        current = self.space.propose(state.estimates).margin
        require(current != INF, "decision already resolved")
        scores: Score = {}
        for j, test in tests.items():
            gain = 0
            for replacement, branch in zip(test.estimates, test.split(weights), strict=True):
                values = (*state.estimates[:j], replacement, *state.estimates[j + 1 :])
                gap = self.space.propose(values).margin
                # A finite margin stays finite because the public universe is unchanged.
                gain += sum(branch) * (int(gap) - int(current))
            scores[j] = Fraction(
                max(0, gain), sum(weights) * test.denominator * self.space.graph.prices[j]
            )
        return scores

    def scores(self, name: str, state: State) -> Score:
        require(name in ADDITIONAL, "unknown acquisition rule")
        key = name, state.subset, state.available, state.remaining
        if not state.scores and key in self.cached:
            return self.cached[key]
        weights = mass(self.space, state)
        tests = {j: self.test(state, j) for j in state.available}
        if name == "margin":
            return self.margin(weights, tests, state)
        prices = self.space.graph.prices
        start = self.covered(weights)
        scores: Score = {}
        for j, first in tests.items():
            # Keep mass unnormalized. For a branch of mass B, an optional
            # second action costs B*price, even if that response is unhelpful.
            branches = first.split(weights)
            options: list[list[tuple[Fraction, int]]] = []
            for branch in branches:
                base = self.covered(branch)
                total = sum(branch)
                choices = [(Fraction(base), 0)]
                if name == "voi2" and base < total:
                    for k, second in tests.items():
                        if k == j or prices[j] + prices[k] > state.remaining:
                            continue
                        value = sum(map(self.covered, second.split(branch)))
                        if value > base * second.denominator:
                            choices.append((Fraction(value, second.denominator), total * prices[k]))
                options.append(choices)
            initial = start * first.denominator
            cost = sum(weights) * first.denominator * prices[j]
            scores[j] = max(
                (v0 + v1 - initial) / (cost + c0 + c1)
                for (v0, c0), (v1, c1) in product(options[0], options[1])
            )
        if not state.scores:
            self.cached[key] = scores
        return scores

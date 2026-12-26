"""DAG solver over the exact universe. World sets and edge sets use distinct masks."""

from __future__ import annotations

from dataclasses import dataclass
from typing import NamedTuple

from .schema import GRID, INF, Answer, Edge, Number, Row, Workflow, integer, require

type Path = tuple[str, ...]


def indices(mask: int) -> tuple[int, ...]:
    require(type(mask) is int and mask >= 0, "invalid mask")
    bits = []
    while mask:
        low = mask & -mask
        bits.append(low.bit_length() - 1)
        mask ^= low
    return tuple(bits)


class Bounds(NamedTuple):
    lower: Number
    upper: Number
    solution: Answer | None


@dataclass(frozen=True, slots=True)
class Proposal:
    answer: Answer
    margin: Number
    scores: tuple[int, ...]
    confidence: int
    witness: Row | None


class Space:
    def __init__(self, graph: Workflow):
        self.graph = graph
        self.worlds = graph.worlds()
        require(bool(self.worlds), "empty universe")
        self.full = (1 << len(self.worlds)) - 1
        self.ones = tuple(
            sum(1 << i for i, w in enumerate(self.worlds) if w[j] == "1")
            for j in range(len(graph.facts))
        )
        self.by_id = {e.id: e for e in graph.edges}
        self.in_order = tuple(
            (i, e) for n in graph.topological() for i, e in enumerate(graph.edges) if e.src == n
        )
        self.masks = tuple(
            sum(
                1 << i for i, e in enumerate(graph.edges) if all(graph.holds(w, x) for x in e.guard)
            )
            for w in self.worlds
        )
        self._shortest: dict[int, tuple[Number, Answer]] = {}
        self._bounds: dict[int, Bounds] = {}
        self._accepting: dict[Answer, int] = {}
        self.best = tuple(self.shortest(mask) for mask in self.masks)

    def shortest(self, enabled: int) -> tuple[Number, Answer]:
        if enabled in self._shortest:
            return self._shortest[enabled]
        g = self.graph
        distances: dict[str, tuple[int, Path]] = {g.source: (0, ())}
        for i, edge in self.in_order:
            if enabled & (1 << i) and edge.src in distances:
                cost, prefix = distances[edge.src]
                option = (cost + edge.cost, (*prefix, edge.id))
                if edge.dst not in distances or option < distances[edge.dst]:
                    distances[edge.dst] = option
        result: tuple[Number, Answer] = distances.get(g.goal, (INF, "NO_PLAN"))
        self._shortest[enabled] = result
        return result

    def bounds(self, subset: int) -> Bounds:
        if subset in self._bounds:
            return self._bounds[subset]
        require(subset > 0 and subset & ~self.full == 0, "invalid world set")
        enabled = (1 << len(self.graph.edges)) - 1
        lower = INF
        for i in indices(subset):
            enabled &= self.masks[i]
            lower = min(lower, self.best[i][0])
        upper, path = self.shortest(enabled)
        shared: Answer | None = None
        if lower == INF:
            shared = "NO_PLAN"
        elif upper < INF and upper <= lower + self.graph.epsilon:
            shared = path
        self._bounds[subset] = Bounds(lower, upper, shared)
        return self._bounds[subset]

    def optimistic(self, subset: int) -> Answer:
        return self.best[min(indices(subset), key=lambda i: (self.best[i][0], i))][1]

    def path(self, y: Answer) -> tuple[Edge, ...]:
        require(isinstance(y, tuple) and bool(y), "expected a path")
        cursor = self.graph.source
        edges = []
        for key in y:
            require(key in self.by_id, f"unknown edge {key!r}")
            edge = self.by_id[key]
            require(edge.src == cursor, "discontinuous path")
            edges.append(edge)
            cursor = edge.dst
        require(cursor == self.graph.goal, "incomplete path")
        return tuple(edges)

    def accepting(self, y: Answer) -> int:
        if y not in self._accepting:
            if y == "NO_PLAN":
                mask = sum(1 << i for i, (d, _) in enumerate(self.best) if d == INF)
            else:
                path = self.path(y)
                cost = sum(e.cost for e in path)
                required = sum(1 << self.graph.edges.index(e) for e in path)
                mask = sum(
                    1 << i
                    for i, enabled in enumerate(self.masks)
                    if enabled & required == required
                    and cost <= self.best[i][0] + self.graph.epsilon
                )
            self._accepting[y] = mask
        return self._accepting[y]

    def witness(self, y: Answer, subset: int, scores: tuple[int, ...] = ()) -> Row | None:
        bad = subset & ~self.accepting(y)
        if not bad:
            return None
        i = min(indices(bad), key=lambda k: (scores[k] if scores else 0, k))
        w = self.worlds[i]
        cost, alternative = self.best[i]
        row: Row = {"world": w, "score": scores[i] if scores else None}
        if y == "NO_PLAN":
            return row | {"reason": "FALSE_NO_PLAN", "alternative": list(alternative), "cost": cost}
        edges = self.path(y)
        for e in edges:
            for lit in e.guard:
                if not self.graph.holds(w, lit):
                    return row | {"reason": "UNAVAILABLE", "edge": e.id, "literal": lit}
        return row | {
            "reason": "REGRET",
            "alternative": list(alternative),
            "cost": cost,
            "excess": sum(e.cost for e in edges) - cost - self.graph.epsilon,
        }

    def scores(self, estimates: tuple[int, ...]) -> tuple[int, ...]:
        require(len(estimates) == len(self.ones), "one probability per fact required")
        for p in estimates:
            integer(p, 0, GRID)
        raw = [
            max((GRID - p if b == "1" else p for b, p in zip(w, estimates, strict=True)), default=0)
            for w in self.worlds
        ]
        offset = min(raw)
        return tuple(r - offset for r in raw)

    def propose(self, estimates: tuple[int, ...]) -> Proposal:
        scores = self.scores(estimates)
        groups: dict[int, int] = {}
        for i, score in enumerate(scores):
            groups[score] = groups.get(score, 0) | (1 << i)
        subset = 0
        y: Answer | None = None
        margin = INF
        for score in sorted(groups):
            subset |= groups[score]
            shared = self.bounds(subset).solution
            if shared is None:
                margin = score
                if y is None:
                    y = self.best[indices(subset)[0]][1]
                break
            y = shared
        assert y is not None
        if y == "NO_PLAN":
            active = set(range(len(estimates)))
        else:
            active = {
                self.graph.facts.index(lit.removeprefix("-"))
                for e in self.path(y)
                for lit in e.guard
            }
        confidence = min((max(estimates[j], GRID - estimates[j]) for j in active), default=GRID)
        return Proposal(y, margin, scores, confidence, self.witness(y, self.full, scores))

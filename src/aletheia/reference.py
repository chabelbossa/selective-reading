"""Independent bounded oracle. No import of the planner, policy, reader or calibrator.

Enumerate *syntactic* paths even if a guard seems impossible. Directly test
each one under a dictionary of truth values. Use explicit sets for ties.
"""

from __future__ import annotations

from itertools import product
from typing import NamedTuple

from .schema import GRID, INF, Answer, Edge, Number, Row, SolverLimit, Workflow, integer, require

MAX_WORLDS = 256
MAX_PATHS = 2048
MAX_PREFIXES = 8192


class Result(NamedTuple):
    proposal: Answer
    margin: Number
    scores: dict[str, int]
    confidence: int
    witness: Row | None


class Oracle:
    def __init__(self, g: Workflow):
        self.graph = g
        if 2 ** len(g.facts) > MAX_WORLDS:
            raise SolverLimit("unverified: assignment cap")
        universe: dict[str, dict[str, bool]] = {}
        for bits in product([False, True], repeat=len(g.facts)):
            signs = dict(zip(g.facts, bits, strict=True))
            signs.update({"-" + f: not b for f, b in zip(g.facts, bits, strict=True)})
            if all(any(signs[k] for k in clause) for clause in g.cnf):
                universe["".join(str(int(v)) for v in bits)] = signs
        require(bool(universe), "no assignments")
        self.truth = universe
        self.worlds = tuple(universe)
        self.paths: dict[tuple[str, ...], tuple[Edge, ...]] = {}
        pending: list[tuple[str, tuple[Edge, ...]]] = [(g.source, ())]
        visited = 0
        while pending:
            src, prefix = pending.pop()
            visited += 1
            if visited > MAX_PREFIXES:
                raise SolverLimit("unverified: prefix cap")
            if src == g.goal:
                self.paths[tuple(e.id for e in prefix)] = prefix
                if len(self.paths) > MAX_PATHS:
                    raise SolverLimit("unverified: path cap")
            else:
                pending.extend((e.dst, (*prefix, e)) for e in g.edges if e.src == src)
        self.costs = {k: sum(e.cost for e in path) for k, path in self.paths.items()}
        self.feasible = {
            w: {k for k, path in self.paths.items() if all(vals[x] for e in path for x in e.guard)}
            for w, vals in universe.items()
        }
        self.distance = {
            w: min((self.costs[k] for k in ps), default=INF) for w, ps in self.feasible.items()
        }
        self.valid: dict[str, set[Answer]] = {}
        for w, paths in self.feasible.items():
            self.valid[w] = {p for p in paths if self.costs[p] <= self.distance[w] + g.epsilon}
            if not paths:
                self.valid[w].add("NO_PLAN")

    def bounds(self, ws: tuple[str, ...]) -> tuple[Number, Number, Answer | None]:
        require(bool(ws), "empty reference scope")
        feasible = set.intersection(*(self.feasible[w] for w in ws))
        shared = set.intersection(*(self.valid[w] for w in ws))
        lower = min(self.distance[w] for w in ws)
        upper = min((self.costs[k] for k in feasible), default=INF)
        y: Answer | None = None
        if "NO_PLAN" in shared:
            y = "NO_PLAN"
        elif shared:
            y = min((self.costs[p], p) for p in shared if isinstance(p, tuple))[1]
        return lower, upper, y

    def grade(self, y: Answer, w: str) -> Row:
        require(w in self.truth, "unauthorized world")
        if y == "ABSTAIN":
            return {"error": None, "regret": None}
        if y == "NO_PLAN":
            return {"error": None if y in self.valid[w] else "FALSE_NO_PLAN", "regret": None}
        if y not in self.paths:
            return {"error": "INVALID", "regret": None}
        if y not in self.feasible[w]:
            return {"error": "UNAVAILABLE", "regret": None}
        return {
            "error": None if y in self.valid[w] else "REGRET",
            "regret": self.costs[y] - self.distance[w],
        }

    def witness(
        self, y: Answer, ws: tuple[str, ...], scores: dict[str, int] | None = None
    ) -> Row | None:
        bad = [w for w in ws if y not in self.valid[w]]
        if not bad:
            return None
        w = min(bad, key=lambda z: ((scores or {}).get(z, 0), z))
        why = self.grade(y, w)
        row: Row = {"world": w, "score": (scores or {}).get(w), "reason": why["error"]}
        if why["error"] == "UNAVAILABLE" and isinstance(y, tuple):
            for e in self.paths[y]:
                for x in e.guard:
                    if not self.truth[w][x]:
                        return row | {"edge": e.id, "literal": x}
        cost, path = min((self.costs[p], p) for p in self.feasible[w])
        if why["error"] == "REGRET":
            row["excess"] = why["regret"] - self.graph.epsilon
        return row | {"alternative": list(path), "cost": cost}

    def proposal(self, estimates: tuple[int, ...]) -> Result:
        require(len(estimates) == len(self.graph.facts), "invalid estimates length")
        for p in estimates:
            integer(p, 0, GRID)
        raw = {
            w: max((abs(int(bit) * GRID - estimates[j]) for j, bit in enumerate(w)), default=0)
            for w in self.worlds
        }
        smallest = min(raw.values())
        scores = {w: x - smallest for w, x in raw.items()}
        options: set[Answer] = {"NO_PLAN", *self.paths}
        margins = {
            p: min((scores[w] for w in self.worlds if p not in self.valid[w]), default=INF)
            for p in options
        }
        best = max(margins.values())
        if best == 0:
            first = min(w for w in self.worlds if raw[w] == smallest)
            y = self.bounds((first,))[2]
        else:
            y = self.bounds(tuple(w for w in self.worlds if scores[w] < best))[2]
        assert y is not None and y != "ABSTAIN" and margins[y] == best
        names = (
            set(self.graph.facts)
            if y == "NO_PLAN"
            else {x.strip("-") for edge in self.paths[y] for x in edge.guard}
        )
        confidence = min(
            (
                GRID // 2 + abs(p - GRID // 2)
                for f, p in zip(self.graph.facts, estimates, strict=True)
                if f in names
            ),
            default=GRID,
        )
        return Result(y, best, scores, confidence, self.witness(y, self.worlds, scores))

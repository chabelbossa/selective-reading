"""Threshold-independent proposals and acquisition, with an optional online exit."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from time import perf_counter_ns

from .acquisition import ADDITIONAL
from .policies import NOISY, Selector, State, available
from .records import Observation, Rule
from .schema import GRID, INF, Row, decision, integer, require
from .solver import Proposal

type Batch = Callable[[tuple[str, ...]], tuple[int, ...]]


@dataclass(frozen=True, slots=True)
class Point:
    estimates: tuple[int, ...]
    proposal: Proposal
    added: tuple[Observation, ...]

    def row(self) -> Row:
        p = self.proposal
        return {
            "estimates": self.estimates,
            "candidate": decision(p.answer),
            "margin": p.margin,
            "confidence": p.confidence,
            "witness": p.witness,
            "added": [o.row() for o in self.added],
        }


@dataclass(frozen=True, slots=True)
class Trace:
    policy: str
    points: tuple[Point, ...]

    def prefix(self, t: int) -> tuple[Observation, ...]:
        require(0 <= t < len(self.points), "unknown prefix")
        return tuple(o for point in self.points[: t + 1] for o in point.added)

    def eligible(self, t: int) -> bool:
        return self.policy != "read_all" or t == len(self.points) - 1

    def stop(self, rule: Rule) -> int | None:
        return next(
            (t for t, p in enumerate(self.points) if self.eligible(t) and exits(p, rule)), None
        )


def exits(point: Point, rule: Rule) -> bool:
    p = point.proposal
    value = p.confidence if rule.method == "confidence" else p.margin
    return value > rule.threshold


def walk(
    selector: Selector,
    name: str,
    initial: tuple[int, ...],
    paid: Batch,
    reader_id: str,
    draw: Callable[[int], int] | None = None,
    stop: Rule | None = None,
    timers: dict[str, int] | None = None,
) -> Trace:
    """Full replay if stop is omitted. The selector never receives stop or paid."""
    require(name in NOISY + ADDITIONAL, "unknown noisy policy")
    require(reader_id not in ("", "exact"), "no exact readings in N")
    s = selector.space
    g = s.graph
    if name == "read_all":
        require(g.budget >= sum(g.prices), "insufficient budget for batch-all")
    history: tuple[Observation, ...] = ()
    added: tuple[Observation, ...] = ()
    values = initial
    points = []
    while True:
        start = perf_counter_ns()
        p = s.propose(values)
        point = Point(values, p, added)
        points.append(point)
        if timers is not None:
            timers["proposal_ns"] += perf_counter_ns() - start
        complete = name == "cheap" or (name == "read_all" and len(history) == len(g.facts))
        allowed = name != "read_all" or complete
        if complete or (allowed and ((stop is not None and exits(point, stop)) or p.margin == INF)):
            break
        start = perf_counter_ns()
        actions, remaining = available(s, s.full, history, False)
        if not actions:
            break
        if name == "read_all":
            chosen = actions
        else:
            public = State(s.full, history, actions, remaining, p.answer, values, p.scores)
            j = selector.choose(
                name, public, draw(len(actions)) if name == "random" and draw else None
            )
            require(type(j) is int and j in actions, "invalid or repeated noisy action")
            chosen = (j,)
        facts = tuple(g.facts[j] for j in chosen)
        if timers is not None:
            timers["scheduling_ns"] += perf_counter_ns() - start
        responses = paid(facts)
        require(len(responses) == len(facts), "partial reader response")
        updated = list(values)
        new: list[Observation] = []
        for j, v in zip(chosen, responses, strict=True):
            updated[j] = integer(v, 0, GRID)
            new.append(
                Observation(
                    len(history) + len(new) + 1, g.facts[j], v, g.prices[j], reader_id, "noisy"
                )
            )
        added = tuple(new)
        history += added
        values = tuple(updated)
    return Trace(name, tuple(points))

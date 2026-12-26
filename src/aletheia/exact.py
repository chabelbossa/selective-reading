"""Exact runtime. Only the acquisition callback can observe the hidden world."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from .acquisition import VALUE
from .certificate import issue
from .policies import EXACT, Selector, State, available, split
from .records import Observation
from .schema import Answer, Row, decision, integer, require


@dataclass(frozen=True, slots=True)
class ExactResult:
    answer: Answer
    history: tuple[Observation, ...]
    trace: tuple[Row, ...]
    proof: Row | None

    @property
    def cost(self) -> int:
        return sum(o.price for o in self.history)


def run_exact(
    selector: Selector,
    name: str,
    query: Callable[[str], int],
    draw: Callable[[int], int] | None = None,
) -> ExactResult:
    require(name in EXACT + VALUE, "unknown exact policy")
    space = selector.space
    g = space.graph
    mask = space.full
    history: tuple[Observation, ...] = ()
    rows = []
    while True:
        lo, hi, solution = space.bounds(mask)
        row: Row = {"count": mask.bit_count(), "lower": lo, "upper": hi}
        rows.append(row)
        if solution is not None and (name != "read_all" or len(history) == len(g.facts)):
            row["decision"] = decision(solution)
            return ExactResult(solution, history, tuple(rows), issue(space, solution, history))
        actions, remaining = available(space, mask, history, name != "read_all")
        if not actions:
            row["decision"] = decision("ABSTAIN", "budget")
            return ExactResult("ABSTAIN", history, tuple(rows), None)
        candidate = space.optimistic(mask)
        state = State(mask, history, actions, remaining, candidate)
        j = selector.choose(name, state, draw(len(actions)) if name == "random" and draw else None)
        require(type(j) is int and j in actions, "forbidden action")
        f = g.facts[j]
        row.update(
            {"candidate": decision(candidate), "witness": space.witness(candidate, mask), "next": f}
        )
        bit = integer(query(f), 0, 1)
        mask = split(space, mask, j)[bit]
        require(mask > 0, "inconsistent exact response")
        history += (Observation(len(history) + 1, f, bit, g.prices[j], "exact", "exact"),)

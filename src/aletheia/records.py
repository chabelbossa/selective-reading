"""Public evidence types. The trusted transcript comes from the caller."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Literal

from .schema import GRID, INF, Number, Row, Workflow, integer, require


@dataclass(frozen=True, slots=True)
class Observation:
    step: int
    fact: str
    value: int
    price: int
    reader: str
    mode: Literal["exact", "noisy"]

    def row(self) -> Row:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class Rule:
    method: Literal["decision", "world", "confidence"]
    threshold: Number
    calibration: str

    def __post_init__(self) -> None:
        require(self.method in ("decision", "world", "confidence"), "unknown calibration method")
        if self.threshold != INF:
            integer(self.threshold, 0, GRID)
        require(bool(re.fullmatch("[a-f0-9]{64}", self.calibration)), "invalid calibration digest")

    def row(self) -> Row:
        return asdict(self)


def replay(
    g: Workflow, obs: tuple[Observation, ...], initial: tuple[int, ...] | None = None
) -> tuple[int, ...] | None:
    used = set()
    spent = 0
    values = list(initial or ())
    if initial is not None:
        require(len(values) == len(g.facts), "missing initial scores")
        for p in values:
            integer(p, 0, GRID)
    for step, o in enumerate(obs, 1):
        require(
            integer(o.step) == step and o.fact in g.facts and o.fact not in used,
            "out of sequence, unknown or repeated query",
        )
        j = g.facts.index(o.fact)
        require(
            integer(o.price) == g.prices[j] and isinstance(o.reader, str) and bool(o.reader),
            "invalid price or reader",
        )
        spent += o.price
        require(spent <= g.budget, "budget exceeded")
        if initial is None:
            require(o.mode == "exact" and o.reader == "exact", "exact oracle required")
            integer(o.value, 0, 1)
        else:
            require(o.mode == "noisy" and o.reader != "exact", "fallible reader required")
            values[j] = integer(o.value, 0, GRID)
        used.add(o.fact)
    return None if initial is None else tuple(values)

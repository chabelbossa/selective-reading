"""Public values, strict workflow.v1 input and portable JSON.

Fact order declares the bit order. Edge IDs order tied paths. No evaluation
data, random seeds, model objects or executable guard expressions belong here.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import math
import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any, Literal

type Row = dict[str, Any]
type Answer = tuple[str, ...] | Literal["NO_PLAN", "ABSTAIN"]
type Number = int | float
INF = math.inf
GRID = 1_000_000
MAX_FACTS = 10
MAX_NODES = 32
MAX_EDGES = 96


class InvalidInput(ValueError):
    """Malformed workflow or observation."""


class SolverLimit(RuntimeError):
    """A resource limit precludes a logical answer."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise InvalidInput(message)


def integer(x: Any, low: int = 0, high: int = 2**53 - 1) -> int:
    require(type(x) is int and low <= x <= high, f"expected integer in [{low}, {high}]")
    return int(x)


def quantize(p: Number | Decimal) -> int:
    require(type(p) in (int, float, Decimal), "expected numeric estimate")
    x = Decimal(str(p))
    require(x.is_finite(), "nonfinite probability")
    return int((max(Decimal(0), min(Decimal(1), x)) * GRID).to_integral_value(ROUND_HALF_UP))


def portable(obj: Any) -> Any:
    if isinstance(obj, float) and obj == INF:
        return {"infinity": True}
    if isinstance(obj, dict):
        return {k: portable(v) for k, v in obj.items()}
    if isinstance(obj, (tuple, list)):
        return [portable(v) for v in obj]
    return obj


def dumps(obj: Any) -> str:
    return json.dumps(
        portable(obj), ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False
    )


def digest(obj: Any) -> str:
    return hashlib.sha256(dumps(obj).encode()).hexdigest()


def _pairs(items: list[tuple[str, Any]]) -> Row:
    output: Row = {}
    for k, v in items:
        require(k not in output, f"duplicate field {k!r}")
        output[k] = v
    return output


def _reject(s: str) -> None:
    raise InvalidInput(f"unsupported constant {s}")


def loads(text: str) -> Any:
    return json.loads(text, object_pairs_hook=_pairs, parse_constant=_reject)


def read(path: Path) -> Any:
    return loads(path.read_text(encoding="utf-8"))


def _id(value: Any) -> str:
    require(
        isinstance(value, str) and bool(re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]{0,47}", value)),
        "identifier must match [a-zA-Z][a-zA-Z0-9_]{0,47}",
    )
    return str(value)


def _list(value: Any, cap: int) -> list[Any]:
    require(type(value) is list, "expected a list")
    if len(value) > cap:
        raise SolverLimit(f"list size {len(value)} exceeds cap {cap}")
    return list(value)


@dataclass(frozen=True, slots=True)
class Edge:
    id: str
    src: str
    dst: str
    cost: int
    guard: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Workflow:
    source: str
    goal: str
    nodes: tuple[str, ...]
    facts: tuple[str, ...]
    prices: tuple[int, ...]
    cnf: tuple[tuple[str, ...], ...]
    epsilon: int
    edges: tuple[Edge, ...]
    budget: int

    def public(self) -> Row:
        return {
            "schema": "workflow.v1",
            "source": self.source,
            "goal": self.goal,
            "nodes": list(self.nodes),
            "budget": self.budget,
            "epsilon": self.epsilon,
            "facts": [{"id": f, "price": p} for f, p in zip(self.facts, self.prices, strict=True)],
            "cnf": [list(c) for c in self.cnf],
            "edges": [[e.id, e.src, e.dst, e.cost, list(e.guard)] for e in self.edges],
        }

    def holds(self, w: str, lit: str) -> bool:
        return (w[self.facts.index(lit.removeprefix("-"))] == "1") != lit.startswith("-")

    def worlds(self) -> tuple[str, ...]:
        return tuple(
            w
            for w in map("".join, itertools.product("01", repeat=len(self.facts)))
            if all(any(self.holds(w, lit) for lit in c) for c in self.cnf)
        )

    def topological(self) -> tuple[str, ...]:
        remaining = set(self.nodes)
        result = []
        while remaining:
            ready = remaining - {e.dst for e in self.edges if e.src in remaining}
            require(bool(ready), "cycle in workflow")
            result.extend(sorted(ready))
            remaining -= ready
        return tuple(result)


def parse(value: Any) -> Workflow:
    fields = {"schema", "source", "goal", "nodes", "facts", "cnf", "epsilon", "edges"}
    require(
        type(value) is dict and set(value) in (fields, fields | {"budget"}),
        "missing or unknown workflow fields",
    )
    require(value["schema"] == "workflow.v1", "unsupported schema")
    nodes = tuple(_id(n) for n in _list(value["nodes"], MAX_NODES))
    s, t = _id(value["source"]), _id(value["goal"])
    require(len(set(nodes)) == len(nodes), "duplicate node")
    require(s in nodes and t in nodes and s != t, "invalid source or goal")
    facts: dict[str, int] = {}
    for fact in _list(value["facts"], MAX_FACTS):
        require(type(fact) is dict and set(fact) == {"id", "price"}, "invalid fact record")
        f = _id(fact["id"])
        require(f not in facts, "duplicate fact")
        facts[f] = integer(fact["price"], 1, 10**9)

    def literals(xs: Any) -> tuple[str, ...]:
        result = _list(xs, 2 * MAX_FACTS)
        for x in result:
            require(type(x) is str and x.removeprefix("-") in facts, f"unknown literal {x!r}")
        require(len(result) == len(set(result)), "duplicate literal")
        return tuple(result)

    edges: dict[str, Edge] = {}
    for record in _list(value["edges"], MAX_EDGES):
        require(type(record) is list and len(record) == 5, "expected five edge fields")
        eid, src, dst = map(_id, record[:3])
        require(eid not in edges, "duplicate edge ID")
        require(src in nodes and dst in nodes, "invalid edge endpoint")
        edges[eid] = Edge(eid, src, dst, integer(record[3], 1, 10**9), literals(record[4]))
    cnf = tuple(literals(c) for c in _list(value["cnf"], 128))
    w = Workflow(
        s,
        t,
        nodes,
        tuple(facts),
        tuple(facts.values()),
        cnf,
        integer(value["epsilon"]),
        tuple(edges[k] for k in sorted(edges)),
        integer(value.get("budget", sum(facts.values()))),
    )
    w.topological()
    require(bool(w.worlds()), "empty public universe")
    return w


def decision(y: Answer, reason: str = "") -> Row:
    if isinstance(y, tuple):
        return {"kind": "PATH", "path": list(y)}
    if y == "ABSTAIN":
        return {"kind": y, "reason": reason}
    return {"kind": "NO_PLAN"}


def answer(record: Row) -> Answer:
    require(type(record) is dict, "expected a decision")
    match record.get("kind"):
        case "NO_PLAN" if set(record) == {"kind"}:
            return "NO_PLAN"
        case "ABSTAIN" if (
            set(record) == {"kind", "reason"} and type(record["reason"]) is str and record["reason"]
        ):
            return "ABSTAIN"
        case "PATH" if set(record) == {"kind", "path"}:
            path = tuple(_id(i) for i in _list(record["path"], MAX_NODES))
            require(bool(path), "empty path")
            return path
        case _:
            raise InvalidInput("malformed decision")

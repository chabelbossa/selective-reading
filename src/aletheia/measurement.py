"""Live, one-request-at-a-time execution. No label joins or stored predictions in local calls."""

from __future__ import annotations

from time import perf_counter_ns

from .acquisition import Channel
from .certificate import issue
from .checker import check
from .design import System, charges, modify
from .generator import Case, rng
from .perception import Readers
from .policies import Scorer, Selector
from .records import Observation, Rule
from .schema import Answer, Row, decision, dumps, require
from .solver import Space
from .trajectory import Point, Trace, exits, walk


def potential(selector: Selector, system: System, root: int, c: Case, readings: Row) -> Trace:
    table = readings["values"]
    facts = selector.space.graph.facts

    def paid(names: tuple[str, ...]) -> tuple[int, ...]:
        return tuple(table[system.paid][facts.index(f)] for f in names)

    return walk(
        selector,
        system.policy,
        tuple(table["cheap"]),
        paid,
        system.paid,
        rng(root, "random-policy", c.group, system.seed).randrange,
    )


def result(trace: Trace, rule: Rule) -> tuple[int | None, Answer, tuple[Observation, ...]]:
    stop = trace.stop(rule)
    t = stop if stop is not None else len(trace.points) - 1
    y: Answer = trace.points[t].proposal.answer if stop is not None else "ABSTAIN"
    return stop, y, trace.prefix(t)


def live(
    c: Case,
    system: System,
    root: int,
    rankers: dict[str, Scorer],
    readers: Readers,
    table: Row,
    rule: Rule,
    full: Trace,
    order: int,
    channel: Channel | None = None,
) -> tuple[Row, Row | None]:
    """Only synthetic replay uses table values. Validate the actual prefix after stopping the clock."""
    graph = modify(c.graph, system.scenario)
    texts = dict(zip(graph.facts, c.texts, strict=True))
    draw = rng(root, "random-policy", c.group, system.seed).randrange
    totals = {
        "cheap_ns": 0,
        "paid_ns": 0,
        "graph_ns": 0,
        "proposal_ns": 0,
        "scheduling_ns": 0,
        "proof_ns": 0,
        "check_ns": 0,
        "serialize_ns": 0,
    }
    invocations: list[Row] = []

    def read_batch(name: str, ids: tuple[str, ...]) -> tuple[int, ...]:
        if not ids:
            return ()
        t = perf_counter_ns()
        if readers:
            estimates = readers[name].predict(tuple(texts[f] for f in ids))
        else:
            estimates = tuple(table["values"][name][graph.facts.index(f)] for f in ids)
        elapsed = perf_counter_ns() - t
        totals["cheap_ns" if name == "cheap" else "paid_ns"] += elapsed
        invocations.append({"reader": name, "items": len(ids), "ns": elapsed})
        return estimates

    def paid(ids: tuple[str, ...]) -> tuple[int, ...]:
        return read_batch(system.paid, ids)

    start = perf_counter_ns()
    initial = read_batch("cheap", graph.facts)
    t = perf_counter_ns()
    space = Space(graph)
    selector = Selector(space, rankers, channel)
    totals["graph_ns"] = perf_counter_ns() - t
    if system.policy == "read_all":
        # No intermediate proposal work for an ineligible prefix during batch timing.
        estimates = paid(graph.facts)
        history = tuple(
            Observation(j + 1, f, estimates[j], graph.prices[j], system.paid, "noisy")
            for j, f in enumerate(graph.facts)
        )
        t = perf_counter_ns()
        last = Point(estimates, space.propose(estimates), history)
        totals["proposal_ns"] = perf_counter_ns() - t
        actual: tuple[Point, ...] = (last,)
    else:
        online = walk(selector, system.policy, initial, paid, system.paid, draw, rule, totals)
        actual = online.points
        history = online.prefix(len(actual) - 1)
        last = actual[-1]
    y: Answer = last.proposal.answer if exits(last, rule) else "ABSTAIN"
    proof = None
    if y != "ABSTAIN":
        t = perf_counter_ns()
        proof = issue(space, y, history, initial, rule)
        totals["proof_ns"] = perf_counter_ns() - t
        t = perf_counter_ns()
        verdict = check(graph, proof, history, initial, rule)
        totals["check_ns"] = perf_counter_ns() - t
        require(verdict.status == "VERIFIED", "online proof failure")
    t = perf_counter_ns()
    dumps({"decision": decision(y, "no-strict-exit"), "proof": proof})
    totals["serialize_ns"] = perf_counter_ns() - t
    duration = perf_counter_ns() - start
    stop, expected, observed = result(full, rule)
    prefix = full.points if stop is None else full.points[: stop + 1]
    require(
        y == expected and history == observed and full.points[0].estimates == initial,
        "online decision differs",
    )
    require(
        actual == (prefix[-1:] if system.policy == "read_all" else prefix), "online trace mismatch"
    )
    charged = charges(
        graph, table, [o.fact for o in history], system.paid, system.policy == "read_all"
    )
    require(
        charged["calls"] == len(invocations)
        and sum(i["items"] for i in invocations) == charged["cheap_items"] + charged["reads"],
        "reader call mismatch",
    )
    sample = {
        "key": c.key,
        "system": system.key,
        "split": c.split,
        "method": rule.method,
        "mode": "live" if readers else "simulated-lookup",
        "position": order,
        "elapsed_ns": duration,
        "components": totals,
        "invocations": invocations,
    }
    return sample, proof

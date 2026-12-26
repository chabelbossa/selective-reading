"""Bounded falsification and test-only shortcut probes."""

from __future__ import annotations

import math
from collections import Counter
from functools import cache
from pathlib import Path

from .certificate import issue
from .checker import check
from .exact import run_exact
from .generator import Case, build, generate_graph, rng, words
from .policies import Selector
from .records import Rule
from .reference import Oracle
from .schema import GRID, INF, Row, Workflow, parse, read, require
from .solver import Space, indices


def reference_cost(oracle: Oracle) -> int:
    """Independent recurrence over tuples of assignment strings, returning total price."""

    @cache
    def cost(ws: tuple[str, ...]) -> int:
        if set.intersection(*(oracle.valid[w] for w in ws)):
            return 0
        totals = []
        for j, p in enumerate(oracle.graph.prices):
            groups = [tuple(w for w in ws if w[j] == b) for b in "01"]
            if all(groups):
                totals.append(len(ws) * p + sum(cost(child) for child in groups))
        return min(totals)

    return cost(oracle.worlds)


def small_graph(root: int, i: int) -> Workflow:
    r = rng(root, "audit", i)
    if i % 3 == 0:
        return generate_graph(root, "audit", i)
    d = r.randint(0, 5)
    names = [f"x{k}" for k in range(d)]
    nodes = [f"v{k}" for k in range(r.randint(2, 6))]
    edges = []
    for k in range(r.randint(0, 10)):
        a, b = sorted(r.sample(nodes, 2))
        lits = [r.choice(["", "-"]) + n for n in r.sample(names, r.randint(0, min(d, 2)))]
        edges.append([f"e{k}", a, b, r.choice([1, 1, 2, 3]), lits])
    cnf = []
    if d >= 2:
        x, y = r.sample(names, 2)
        cnf = [["-" + x, y]]
        if r.random() < 0.5:
            cnf.append([x, "-" + y])
    return parse(
        {
            "schema": "workflow.v1",
            "source": nodes[0],
            "goal": nodes[-1],
            "nodes": nodes,
            "facts": [{"id": f, "price": r.randint(1, 3)} for f in names],
            "edges": edges,
            "cnf": cnf,
            "epsilon": r.randint(0, 3),
        }
    )


def overlap() -> Row:
    graph = parse(read(Path("benchmarks/overlap.json")))
    s = Space(graph)
    selector = Selector(s)
    row: Row = {"worlds": s.worlds}
    for name in ("pair", "entropy", "regions", "optimal"):
        results = [
            run_exact(selector, name, dict(zip(graph.facts, map(int, w), strict=True)).__getitem__)
            for w in s.worlds
        ]
        row[name] = [r.cost for r in results]
    require(
        row["pair"] == [1, 2, 2] and row["entropy"] == row["optimal"] == [1, 1, 1],
        "tie example changed",
    )
    return row


def audit(settings: Row) -> Row:
    root = settings["root"]
    total = Counter({"graphs": settings["audit"]})
    for i in range(settings["audit"]):
        g = small_graph(root, i)
        ref = Oracle(g)
        s = Space(g)
        selector = Selector(s)
        require(s.worlds == ref.worlds, "universe mismatch")
        require(selector.program().solve(s.full) == reference_cost(ref), "DP mismatch")
        total["worlds"] += len(s.worlds)
        r = rng(root, "audit-prefix", i)
        subsets = {s.full, *(1 << k for k in range(len(s.worlds)))}
        subsets.update(r.randrange(1, s.full + 1) for _ in range(6))
        for mask in subsets:
            ws = tuple(s.worlds[j] for j in indices(mask))
            require(s.bounds(mask) == ref.bounds(ws), "common-path mismatch")
            total["subsets"] += 1
        for _ in range(3):
            estimates = tuple(r.choice([0, GRID, 500000, r.randint(0, GRID)]) for _ in g.facts)
            p = s.propose(estimates)
            q = ref.proposal(estimates)
            require(
                (p.answer, p.margin, p.scores, p.confidence, p.witness)
                == (q.proposal, q.margin, tuple(q.scores.values()), q.confidence, q.witness),
                f"maximum-margin mismatch in audit {i}",
            )
            total["proposals"] += 1
            if p.margin > 0:
                rule = Rule("decision", 0, "a" * 64)
                proof = issue(s, p.answer, (), estimates, rule)
                require(
                    check(g, proof, (), estimates, rule, ref).status == "VERIFIED", "proof rejected"
                )
                total["proofs"] += 1
                for patch in (
                    {"worlds": proof["worlds"][1:]},
                    {"count": 0},
                    {"score": -1},
                    {"rule": rule.row() | {"threshold": 1}},
                    {"decision": {"kind": "PATH", "path": ["missing"]}},
                    {"credits": -1},
                ):
                    require(
                        check(g, proof | patch, (), estimates, rule, ref).status == "REJECTED",
                        "accepted false evidence",
                    )
                    total["mutations_rejected"] += 1
    return {"reference": dict(total), "overlap": overlap()}


def probe_features(c: Case, j: int) -> dict[str, list[str]]:
    text = c.texts[j]
    g = c.graph
    degree = Counter(v for e in g.edges for v in (e.src, e.dst))
    return {
        "length": [str(len(text)), f"tokens{len(words(text))}"],
        "lines": [str(len(text.splitlines()))],
        "bag": words(text),
        "name": [g.facts[j], g.facts[j][:1], str(len(g.facts[j]))],
        "edges": [str(len(g.edges))],
        "degrees": [f"{k}" for k in degree.values()],
        "positions": [str(j), f"src{g.nodes.index(g.source)}", f"dst{g.nodes.index(g.goal)}"],
        "template": [c.templates[j]],
        "format": ["".join(x for x in text if not x.isalpha())],
        "price": [str(g.prices[j])],
    }


def probes(cases: list[Case]) -> Row:
    """Train-only add-one count classifiers. Graphs, never individual notices, define splits."""
    train = [c for c in cases if c.split == "train"]
    test = [c for c in cases if c.split == "test"]
    require(not {c.group for c in train}.intersection(c.group for c in test), "probe leakage")
    result: Row = {}
    for target in ("bit", "reachable"):

        def items(data: list[Case], task: str = target) -> list[tuple[int, dict[str, list[str]]]]:
            if task == "bit":
                return [(int(b), probe_features(c, j)) for c in data for j, b in enumerate(c.truth)]
            return [
                (
                    int(bool(Oracle(c.graph).feasible[c.truth])),
                    {
                        name: [v for j in range(len(c.truth)) for v in probe_features(c, j)[name]]
                        for name in probe_features(c, 0)
                    },
                )
                for c in data
            ]

        fit = items(train)
        held = items(test)
        n = sum(y for y, _ in held)
        prior = Counter(y for y, _ in fit)
        rates = {}
        for name in fit[0][1]:
            counts = [Counter(t for y, x in fit if y == cls for t in x[name]) for cls in (0, 1)]
            size = len(counts[0] | counts[1]) + 1
            acc = 0
            for y, x in held:
                scores = [
                    math.log(prior[cls] + 1)
                    + sum(
                        math.log((counts[cls][v] + 1) / (counts[cls].total() + size))
                        for v in x[name]
                    )
                    for cls in (0, 1)
                ]
                acc += int((scores[1] > scores[0]) == y)
            rates[name] = acc / len(held)
        result[target] = {
            "train": len(fit),
            "test": len(held),
            "prevalence": n / len(held),
            "train_majority_accuracy": (n if prior[1] > prior[0] else len(held) - n) / len(held),
            "accuracy": rates,
        }
    return result


def structure(cases: list[Case]) -> Row:
    stats: Counter[str] = Counter()
    for c in cases:
        if c.split != "test":
            continue
        s = Space(c.graph)
        ref = Oracle(c.graph)
        stats["graphs"] += 1
        stats["worlds"] += len(s.worlds)
        stats["no_plan_worlds"] += sum(d == INF for d, _ in s.best)
        stats["no_plan_truth"] += int(ref.distance[c.truth] == INF)
        stats["shared_zero"] += int(s.bounds(s.full).solution is not None)
        stats["constrained"] += int(bool(c.graph.cnf))
        stats["mixed"] += int(any(d == INF for d, _ in s.best) and any(d != INF for d, _ in s.best))
        stats["tied_truth"] += int(len(ref.valid[c.truth]) > 1)
        stats["paths"] += len(ref.paths)
        stats["unreachable_paths"] += sum(
            not any(p in ps for ps in ref.feasible.values()) for p in ref.paths
        )
        union = 0
        for mask in s.masks:
            union |= mask
        loose = s.shortest(union)[0]
        joint = s.bounds(s.full).lower
        stats["optimistic_union"] += int(loose < joint)
        stats["false_reachable_union"] += int(loose < joint == INF)
        stats["jointly_impossible_union_paths"] += sum(
            all(any(all(c.graph.holds(w, x) for x in e.guard) for w in s.worlds) for e in path)
            and not any(p in ps for ps in ref.feasible.values())
            for p, path in ref.paths.items()
        )
    return dict(stats)


def suite(settings: Row) -> Row:
    cases, stats = build(settings, "simulated")
    return audit(settings) | {
        "generation": stats,
        "structure": structure(cases),
        "probes": probes(cases),
    }

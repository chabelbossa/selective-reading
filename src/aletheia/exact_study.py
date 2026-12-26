"""E1. Uniform within graph, equal graph weights, no learned truth inputs."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from .audit import reference_cost
from .checker import check
from .design import exact_grid, modify
from .exact import run_exact
from .generator import Case, rng
from .learning import restore_rankers
from .policies import Selector
from .reference import Oracle
from .schema import Row, require
from .solver import Space


def trials(cases: list[Case], cfg: Row, models: Row) -> Iterator[Row]:
    for c in cases:
        if c.split not in ("test", "mesh"):
            continue
        grid = exact_grid(cfg)
        if c.split == "mesh":
            grid = [(grid[0][0], "mesh", grid[0][2])]
        for seed, scenario, policies in grid:
            graph = modify(c.graph, scenario)
            ref = Oracle(graph)
            space = Space(graph)
            rankers = restore_rankers(models[str(seed)]["rankers"])
            selector = Selector(space, rankers)
            dp = selector.program()
            total = dp.solve(space.full)
            require(total == reference_cost(ref), "DP reference disagreement")
            proofs: list[Row] = []
            routes: dict[tuple[tuple[str, int], ...], int] = {}
            by_policy: dict[str, list[int]] = {}
            for name in policies:
                ids = []
                paid = 0
                for w in ref.worlds:
                    query = dict(zip(graph.facts, map(int, w), strict=True)).__getitem__
                    # The same randomized policy tree is evaluated on every assignment.
                    draw = (
                        rng(cfg["root"], "exact-random", c.group, seed).randrange
                        if name == "random"
                        else None
                    )
                    result = run_exact(selector, name, query, draw)
                    require(
                        result.answer in ref.valid[w] and result.proof is not None,
                        "invalid E answer",
                    )
                    assert result.proof is not None
                    key = tuple((o.fact, o.value) for o in result.history)
                    if key not in routes:
                        require(
                            check(graph, result.proof, result.history, oracle=ref).status
                            == "VERIFIED",
                            "invalid E certificate",
                        )
                        routes[key] = len(proofs)
                        proofs.append(
                            {"proof": result.proof, "trace": result.trace, "cost": result.cost}
                        )
                    else:
                        require(
                            result.proof == proofs[routes[key]]["proof"], "noncanonical E proof"
                        )
                    ids.append(routes[key])
                    paid += result.cost
                require(
                    paid >= total and (name != "optimal" or paid == total),
                    "expected acquisition error",
                )
                by_policy[name] = ids
            yield {
                "key": c.key,
                "seed": seed,
                "scenario": scenario,
                "worlds": ref.worlds,
                "optimal_total": total,
                "proofs": proofs,
                "routes": by_policy,
            }


def summarize(row: Row) -> dict[str, Any]:
    n = len(row["worlds"])
    result: Row = {}
    for name, ids in row["routes"].items():
        price = sum(row["proofs"][j]["cost"] for j in ids)
        reads = sum(len(row["proofs"][j]["proof"]["observations"]) for j in ids)
        result[name] = {
            "price": price / n,
            "reads": reads / n,
            "regret": (price - row["optimal_total"]) / n,
            "worlds": n,
        }
    return result

"""Cross-check the shared pilot exact ledger without importing the implementation.

Enumerate paths once per graph and form acceptable answer sets for every world.
Reconstruct the two value policies and their main controls at every paid step.
Only use the actual assignment after choosing a fact.
"""

import argparse
import json
import math
from collections import Counter, defaultdict
from copy import deepcopy
from fractions import Fraction
from functools import cache
from itertools import product
from pathlib import Path

from check_totals import check, file_hash, lines, read

METHODS = ("voi", "voi2", "pair", "entropy", "optimal")


def answers(graph, tolerance):
    names = [f["id"] for f in graph["facts"]]
    check(len(names) <= 8, "exact assignment bound")
    paths = []
    seen = 0
    pending = [(graph["source"], (), set(), 0)]
    while pending:
        seen += 1
        check(seen <= 8192, "exact path bound")
        here, route, required, cost = pending.pop()
        if here == graph["goal"]:
            paths.append((cost, route, required))
            continue
        for name, start, end, price, guard in graph["edges"]:
            if start == here:
                pending.append((end, (*route, name), required.union(guard), cost + price))
    eligible, cheapest = {}, {}
    for bits in product("01", repeat=len(names)):
        literals = {n if b == "1" else "-" + n for b, n in zip(bits, names, strict=True)}
        if not all(literals.intersection(c) for c in graph["cnf"]):
            continue
        w = "".join(bits)
        possible = [(c, path) for c, path, pred in paths if pred <= literals]
        lowest = min(possible, default=(math.inf, None))
        cheapest[w] = lowest
        eligible[w] = {path for c, path in possible if c <= lowest[0] + tolerance} or {None}
    return eligible, cheapest


def inspect(graph, row):
    scenario = row["scenario"]
    eps = {"epsilon1": 1, "epsilon3": 3}.get(scenario, graph["epsilon"])
    valid, lowest = answers(graph, eps)
    check(list(valid) == row["worlds"], "different admissible assignments")
    names = [f["id"] for f in graph["facts"]]
    prices = [1 if scenario == "unit" else f["price"] for f in graph["facts"]]
    universe = frozenset(valid)

    @cache
    def covered(ws):
        return max(Counter(y for w in ws for y in valid[w]).values(), default=0)

    @cache
    def branches(ws, j):
        positive = frozenset(w for w in ws if w[j] == "1")
        return ws - positive, positive

    @cache
    def options(ws):
        return [j for j in range(len(names)) if all(branches(ws, j))]

    def price(ws, j):
        return len(ws) * prices[j] + sum(optimal(group) for group in branches(ws, j))

    @cache
    def optimal(ws):
        if covered(ws) == len(ws):
            return 0
        return min(price(ws, j) for j in options(ws))

    def second(ws, adaptive):
        # All conditional plans, including a zero-cost stop on this branch.
        yield covered(ws), 0
        if adaptive:
            for k in options(ws):
                yield sum(map(covered, branches(ws, k))), len(ws) * prices[k]

    @cache
    def purchase(ws, policy):
        check(covered(ws) < len(ws), "paid after resolution")
        candidates = options(ws)
        if policy == "optimal":
            return min(candidates, key=lambda j: (price(ws, j), prices[j], names[j]))
        gain = {}
        if policy == "pair":
            optimistic = min(ws, key=lambda w: (lowest[w][0], w))
            y = lowest[optimistic][1]
            yes = {w for w in ws if y in valid[w]}
            no = ws - yes
            for j in candidates:
                separated = sum(a[j] != b[j] for a in yes for b in no)
                gain[j] = Fraction(separated, prices[j])
        if policy in ("voi", "voi2"):
            for j in candidates:
                plans = (second(g, policy == "voi2") for g in branches(ws, j))
                gain[j] = max(
                    Fraction(a + b - covered(ws), len(ws) * prices[j] + c + d)
                    for (a, c), (b, d) in product(*plans)
                )
        if not any(gain.values()):
            for j in candidates:
                p = min(map(len, branches(ws, j))) / len(ws)
                gain[j] = -(p * math.log2(p) + (1 - p) * math.log2(1 - p)) / prices[j]
        return min(candidates, key=lambda j: (-gain[j], prices[j], names[j]))

    check(optimal(universe) == row["optimal_total"], "wrong optimal total")
    steps, totals = Counter(), Counter()
    for method in METHODS:
        for w, index in zip(valid, row["routes"][method], strict=True):
            item = row["proofs"][index]
            ws = universe
            spent = 0
            for obs in item["proof"]["observations"]:
                j = purchase(ws, method)
                check(
                    obs["fact"] == names[j]
                    and obs["price"] == prices[j]
                    and obs["value"] == int(w[j]),
                    f"wrong {method} purchase at {row['key']} {scenario} {w}",
                )
                ws = branches(ws, j)[int(w[j])]
                steps[method] += 1
                spent += prices[j]
            decision = item["proof"]["decision"]
            answer = None if decision["kind"] == "NO_PLAN" else tuple(decision["path"])
            check(
                spent == item["cost"] and all(answer in valid[v] for v in ws),
                "wrong paid price or invalid terminal answer",
            )
            totals[method] += spent
    check(totals["optimal"] == optimal(universe), "optimal tree difference")
    return steps, {m: Fraction(totals[m], len(valid)) for m in METHODS}


def challenge(graph, row):
    """Corrupt a private copy for just one method on one world."""
    expected = {
        "different fact": "purchase at",
        "early exit": "invalid terminal answer",
        "wrong invoice": "wrong paid price",
        "wrong optimum": "wrong optimal total",
    }
    rejected = Counter()
    for offset, method in enumerate(METHODS, start=1):
        original = row["proofs"][row["routes"][method][0]]
        first = original["proof"]["observations"][0]["fact"]
        other = next(f["id"] for f in graph["facts"] if f["id"] != first)
        for edit, message in expected.items():
            sample = deepcopy(row)
            item = deepcopy(original)
            sample["routes"][method][0] = len(sample["proofs"])
            sample["proofs"].append(item)
            if edit == "different fact":
                item["proof"]["observations"][0]["fact"] = other
            elif edit == "early exit":
                item["proof"]["observations"] = []
                item["cost"] = 0
            elif edit == "wrong invoice":
                item["cost"] += 1
            else:
                sample["optimal_total"] += offset
            try:
                inspect(graph, sample)
            except ValueError as exc:
                check(message in str(exc), "unexpected reason for refusal")
                rejected[edit] += 1
            else:
                raise ValueError(f"accepted {edit}")
    return rejected


def audit(run):
    stamp = read(run / "COMPLETE.json")
    check(stamp["index_sha256"] == file_hash(run / "index.json"), "seal")
    sources = read(run / "index.json")
    for name in ("cases.jsonl", "exact.jsonl.gz", "metrics.json"):
        check(sources[name] == file_hash(run / name), f"changed {name}")
    graphs = {}
    expected = set()
    for case in lines(run / "cases.jsonl"):
        if case["split"] not in ("test", "mesh"):
            continue
        key = case["key"]
        graphs[key] = case["workflow"]
        scenarios = (
            ("mesh",) if case["split"] == "mesh" else ("base", "unit", "epsilon1", "epsilon3")
        )
        expected.update((key, scenario) for scenario in scenarios)
    check(len(expected) == 1056, "wrong exact grid")
    nodes, decisions, rejected = Counter(), Counter(), Counter()
    prices = defaultdict(list)
    for row in lines(run / "exact.jsonl.gz"):
        if row["seed"] != 11:
            continue
        k, variant = row["key"], row["scenario"]
        check((k, variant) in expected, "unexpected or repeated exact setting")
        expected.remove((k, variant))
        steps, costs = inspect(graphs[k], row)
        if (
            variant == "base"
            and rejected.total() < 80
            and all(row["proofs"][row["routes"][m][0]]["proof"]["observations"] for m in METHODS)
        ):
            rejected.update(challenge(graphs[k], row))
        nodes.update(steps)
        prices[variant].append(costs)
        decisions[variant] += len(row["worlds"]) * len(METHODS)
    check(not expected, "missing exact setting")
    check(rejected.total() == 80, "incomplete tampering audit")
    metrics = read(run / "metrics.json")["exact"]["means"]
    means = {}
    for variant, collected in prices.items():
        means[variant] = {}
        for name in METHODS:
            value = sum(item[name] for item in collected) / len(collected)
            ref = metrics[f"11/{variant}"][name]["price"]
            check(abs(float(value) - ref) < 1e-12, "exact mean mismatch")
            means[variant][name] = float(value)
    return {
        "id": stamp["id"],
        "exact_sha256": sources["exact.jsonl.gz"],
        "seed": 11,
        "settings": sum(map(len, prices.values())),
        "decisions": sum(decisions.values()),
        "prices": means,
        "in_memory_mutations_rejected": rejected,
        "paid_steps_by_method": nodes,
        "paid_steps": sum(nodes.values()),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    print(json.dumps(audit(parser.parse_args().run), indent=2, sort_keys=True))

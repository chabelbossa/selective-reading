"""Reconstruct additional noisy actions independently from raw public states.

Run after the bundle verifier. No imports from the package. The checker uses a
set of viable paths in each world, rational signal probabilities, and direct
maximization over responses. It never uses the next paid value to choose a test.
"""

import argparse
import json
import math
from collections import Counter
from fractions import Fraction
from itertools import product
from pathlib import Path

from check_primary import possible
from check_totals import check, lines, read

GRID = 10**6
ARMS = ("voi", "voi2", "margin")


def group(p):
    return 0 if p < 250000 else 2 if p >= 750000 else 1


def fitted(run, validation, seed):
    signals = []
    batches = [
        r for r in lines(run / "readings.jsonl") if r["seed"] == seed and r["key"] in validation
    ]
    check(len(batches) == len(validation), "missing validation rows")
    for k in range(3):
        counts = Counter({(b, q): 1 for b, q in product("01", repeat=2)})
        scores = {"0": [], "1": []}
        for row in batches:
            estimates = row["values"]
            for b, x, y in zip(
                validation[row["key"]], estimates["cheap"], estimates["paid"], strict=True
            ):
                if group(x) == k:
                    q = "1" if y >= 500000 else "0"
                    counts[b, q] += 1
                    scores[q].append(y)
        probabilities = [Fraction(counts[b, "1"], counts[b, "1"] + counts[b, "0"]) for b in "01"]
        centers = [
            math.floor(Fraction(sum(values), len(values)) + Fraction(1, 2)) if values else default
            for values, default in zip(scores.values(), (250000, 750000), strict=True)
        ]
        signals.append((probabilities, centers))
    stored = read(run / "models.json")[str(seed)]["channel"]
    check(
        stored["groups"] == len(validation)
        and stored["items"] == sum(map(len, validation.values())),
        "response provenance",
    )
    for (a, b, d, lo, hi), (p, m) in zip(stored["bins"], signals, strict=True):
        check(p == [Fraction(a, d), Fraction(b, d)] and [lo, hi] == m, "smoothed response fit")
    return signals


def acceptance(g):
    worlds = possible(g)
    paths = {}
    for w, (enabled, opt) in worlds.items():
        if opt == math.inf:
            paths.setdefault(None, set()).add(w)
            continue
        queue = [(g["source"], (), 0)]
        while queue:
            node, path, cost = queue.pop()
            if node == g["goal"]:
                paths.setdefault(path, set()).add(w)
            else:
                for eid, (u, v, c) in enabled.items():
                    if u == node and cost + c <= opt + g["epsilon"]:
                        queue.append((v, (*path, eid), cost + c))
    return tuple(worlds), list(paths.values())


def margin(worlds, regions, estimates):
    scores = {
        w: max(abs(bit * GRID - prob) for bit, prob in zip(map(int, w), estimates, strict=True))
        for w in worlds
    }
    value = max(
        min((scores[w] for w in worlds if w not in region), default=math.inf) for region in regions
    )
    return value - min(scores.values())


def choose(worlds, regions, prices, estimates, eligible, signals, policy):
    probabilities = [min(max(p, 1000), 999000) for p in estimates]
    weights = {
        w: math.prod(p if b == "1" else GRID - p for p, b in zip(probabilities, w, strict=True))
        for w in worlds
    }

    def best(m):
        return max(sum(m[w] for w in region) for region in regions)

    # Use a least common multiple for the observation likelihoods. Keep each
    # branch in these units to avoid rounding near ties.
    denominators = {}
    tests = {}
    for j in eligible:
        rates, centers = signals[group(estimates[j])]
        d = math.lcm(*(p.denominator for p in rates))
        pos = [int(d * r) for r in rates]
        tests[j] = ([[d - x for x in pos], pos], centers)
        denominators[j] = d

    def outcomes(m, j):
        return [
            {w: mass * likelihood[int(w[j])] for w, mass in m.items()} for likelihood in tests[j][0]
        ]

    worth = {}
    for j in eligible:
        branches = outcomes(weights, j)
        d = denominators[j]
        if policy == "margin":
            gains = []
            for m, v in zip(branches, tests[j][1], strict=True):
                trial = list(estimates)
                trial[j] = v
                delta = margin(worlds, regions, trial) - margin(worlds, regions, estimates)
                gains.append(delta * sum(m.values()))
            worth[j] = Fraction(max(0, sum(gains)), d * prices[j])
            continue
        choices = [None] + ([a for a in eligible if a != j] if policy == "voi2" else [])
        values = []
        for m in branches:
            plans = {None: Fraction(best(m))}
            for a in choices[1:]:
                plans[a] = Fraction(sum(best(child) for child in outcomes(m, a)), denominators[a])
            values.append(plans)
        # Every generated profile grants exactly one paid read per fact.
        base = d * best(weights)
        cost = d * sum(weights.values()) * prices[j]
        worth[j] = max(
            (values[0][i] + values[1][k] - base)
            / (
                cost
                + sum(
                    sum(branches[o].values()) * prices[a]
                    for o, a in enumerate((i, k))
                    if a is not None
                )
            )
            for i, k in product(choices, repeat=2)
        )
    fallback = max(worth.values()) == 0
    if fallback:
        for j in eligible:
            p = min(estimates[j], GRID - estimates[j]) / GRID
            worth[j] = -(p * math.log2(p) + (1 - p) * math.log2(1 - p)) / prices[j] if p else 0
    return min(eligible, key=lambda j: (-worth[j], prices[j], eligible[j])), fallback


def audit(run):
    cfg = read(run / "config.json")
    check(cfg.get("design") == 2, "expected a redesign bundle")
    seed = cfg["model_seeds"][0]
    data = list(lines(run / "cases.jsonl"))
    validation = {r["key"]: r["truth"] for r in data if r["split"] == "validation"}
    signals = fitted(run, validation, seed)
    public = {
        r["key"]: r["workflow"] for r in data if r["split"] in ("calibration", "test", "mesh")
    }
    expected = {(k, f"{seed}/base/{a}") for k in public for a in ARMS}
    results = {a: Counter() for a in ARMS}
    answers = {}
    first = Counter()
    for trace in lines(run / "trajectories.jsonl.gz"):
        key, system = trace["key"], trace["system"]
        if (key, system) not in expected:
            continue
        expected.remove((key, system))
        policy = system.split("/")[-1]
        g = public[key]
        if key not in answers:
            answers[key] = acceptance(g)
        worlds, regions = answers[key]
        prices = [f["price"] for f in g["facts"]]
        check(g.get("budget", sum(prices)) == sum(prices), "restricted budget")
        eligible = {j: f["id"] for j, f in enumerate(g["facts"])}
        prefix = trace["split"]
        stats = results[policy]
        stats[prefix + "_traces"] += 1
        for t, (before, after) in enumerate(
            zip(trace["points"][:-1], trace["points"][1:], strict=True)
        ):
            j, fallback = choose(
                worlds, regions, prices, before["estimates"], eligible, signals, policy
            )
            (obs,) = after["added"]
            check(
                eligible[j] == obs["fact"] and prices[j] == obs["price"],
                f"{system} acquisition mismatch at {key} step {t + 1}",
            )
            del eligible[j]
            stats[prefix + "_actions"] += 1
            stats[prefix + "_fallback"] += int(fallback)
            if not t and prefix == "test":
                first[key, policy] = j + 1
                stats["test_first_fallback"] += int(fallback)
        check(
            not eligible or trace["points"][-1]["margin"] == {"infinity": True},
            "incomplete trajectory",
        )
    check(not expected, "missing audit traces")
    keys = {k for k, _ in first}
    return {
        "id": read(run / "manifest.json")["id"],
        "seed": seed,
        "response_fit_groups": len(validation),
        "all_actions_checked": sum(
            v[split + "_actions"]
            for v in results.values()
            for split in ("calibration", "test", "mesh")
        ),
        "by_policy": results,
        "test_first_actions": len(keys),
        "different_first_voi_vs_voi2": sum(first[k, "voi"] != first[k, "voi2"] for k in keys),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    print(json.dumps(audit(parser.parse_args().run), indent=2, sort_keys=True))

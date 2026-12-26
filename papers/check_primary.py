"""Reconstruct the primary arms and added acquisition contrasts from the ledgers, without importing the package.

For already verified pilot bundles only. Independent direct interpretation of
stored proposals, world rejection, first stopping times and bootstrap arithmetic.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
from collections import defaultdict
from itertools import product
from pathlib import Path

from check_totals import check, lines, read

GRID = 10**6


def possible(g):
    """Apply clauses to sets of signed strings, then relax available edges."""
    names = [f["id"] for f in g["facts"]]
    result = {}
    for bits in product("01", repeat=len(names)):
        facts = {f if b == "1" else "-" + f for f, b in zip(names, bits, strict=True)}
        if any(not facts.intersection(clause) for clause in g["cnf"]):
            continue
        allowed = {eid: (u, v, c) for eid, u, v, c, guard in g["edges"] if facts.issuperset(guard)}
        distances = {g["source"]: 0}
        for _ in g["nodes"]:
            for a, b, cost in allowed.values():
                if distances.get(b, math.inf) > distances.get(a, math.inf) + cost:
                    distances[b] = distances[a] + cost
        result["".join(bits)] = (allowed, distances.get(g["goal"], math.inf))
    return result


def accepts(g, world, proposal):
    allowed, opt = world
    if proposal["kind"] == "NO_PLAN":
        return opt == math.inf
    check(proposal["kind"] == "PATH", "only substantive proposals")
    cursor = g["source"]
    spent = 0
    for item in proposal["path"]:
        if item not in allowed:
            return False
        a, cursor_next, cost = allowed[item]
        if cursor != a:
            return False
        spent += cost
        cursor = cursor_next
    return cursor == g["goal"] and spent <= opt + g["epsilon"]


def evaluate(case, worlds, point):
    g = case["workflow"]
    p = point["estimates"]
    proposal = point["candidate"]
    absolute = {w: max(abs(x - int(b) * GRID) for x, b in zip(p, w, strict=True)) for w in worlds}
    low = min(absolute.values())
    reject = {w for w, world in worlds.items() if not accepts(g, world, proposal)}
    margin = min((absolute[w] - low for w in reject), default=math.inf)
    check(point["margin"] == ({"infinity": True} if margin == math.inf else margin), "margin")
    truth = case["truth"]
    return margin, truth in reject, absolute[truth] - low


def arm(run, system, cases, worlds):
    cal = read(run / "calibration.json")[system]
    values = {}
    outputs = {
        r["key"]: r
        for r in lines(run / "episodes.jsonl.gz")
        if r["system"] == system and r["split"] == "test" and r["method"] == "decision"
    }
    tests = {}
    for trace in lines(run / "trajectories.jsonl.gz"):
        if trace["system"] != system or trace["split"] not in ("calibration", "test"):
            continue
        key = trace["key"]
        study = cases[key]
        checked = [evaluate(study, worlds[key], pt) for pt in trace["points"]]
        maximum = max([0, *[m for m, bad, _ in checked if bad]])
        truth_max = max(t for _, _, t in checked)
        check(maximum <= truth_max, "bad margin exceeds truth score")
        if trace["split"] == "calibration":
            values[key] = (maximum, truth_max)
        else:
            tests[key] = (checked, maximum)
    check(len(values) == 199 and len(tests) == len(outputs) == 256, "pilot groups")
    check(values == {r["key"]: (r["decision"], r["world"]) for r in cal["scores"]}, "scores")
    rank = 190
    margins = sorted(m for m, _ in values.values())
    q = margins[rank - 1]
    alternative = sorted(t for _, t in values.values())[rank - 1]
    check(
        q == cal["thresholds"]["decision"] and alternative == cal["thresholds"]["world"], "cutoffs"
    )
    wrong = exceed = ties = 0
    heldout_counts = []
    for key, (checked, maximum) in tests.items():
        r = outputs[key]
        t = next((i for i, point in enumerate(checked) if point[0] > q), None)
        check(t == r["stop"], "first strict exit")
        failed = t is not None and checked[t][1]
        check(failed == bool(r["error"]) and (not failed or maximum > q), "implication")
        wrong += int(failed)
        exceed += int(maximum > q)
        ties += int(maximum == q)
        # Among 200 possible held-out positions, at most ten can strictly
        # beat rank 190 of the other 199. Count each position including ties.
        augmented = sorted([*margins, maximum])
        count = sum(
            value > augmented[rank if i < rank else rank - 1] for i, value in enumerate(augmented)
        )
        check(count <= 10, "finite rank count")
        heldout_counts.append(count)
    return {
        "decision_q": q,
        "world_q": alternative,
        "bad_returns": wrong,
        "test_maxima_exceeding_q": exceed,
        "test_maxima_equal_to_q": ties,
        "min_max_strict_leave_one_out_count_of_200": [min(heldout_counts), max(heldout_counts)],
        "calibration_maxima_equal_to_q": margins.count(q),
        "test_prefixes": sum(len(v[0]) for v in tests.values()),
    }, outputs


def resample(a, b, root):
    keys = list(a)
    check(keys == list(b) and len(keys) == 256, "pairing or order")
    n = len(keys)

    def vector(k):
        x, y = a[k], b[k]
        return (
            x["price"],
            y["price"],
            x["reads"],
            y["reads"],
            int(x["stop"] is not None) - int(y["stop"] is not None),
            int(bool(x["error"])) - int(bool(y["error"])),
        )

    pairs = list(map(vector, keys))

    def estimates(sample):
        x, y, i, j, c, f = map(sum, zip(*sample, strict=True))
        return {
            "saving": (y - x) / y,
            "absolute": (y - x) / n,
            "read_saving": (j - i) / j,
            "read_absolute": (j - i) / n,
            "coverage_diff": c / n,
            "bad_diff": f / n,
        }

    seed = hashlib.sha256(f'[{root},"paired-bootstrap",256]'.encode()).digest()
    rand = random.Random(int.from_bytes(seed, "big"))
    draws = defaultdict(list)
    for _ in range(2000):
        sample = [pairs[int(n * rand.random())] for _ in range(n)]
        for name, value in estimates(sample).items():
            draws[name].append(value)
    intervals = {k: [sorted(z)[49], sorted(z)[1949]] for k, z in draws.items()}
    return estimates(pairs), intervals


def main(run):
    cfg = read(run / "config.json")
    check(
        (cfg["profile"], cfg["root"])
        in {
            ("pilot", 1729),
            ("hard-pilot", 724631),
            ("bridge-pilot", 724631),
            ("familiar-pilot", 724631),
        }
        and (cfg["bootstrap"], cfg["alpha"], cfg["model_seeds"][0]) == (2000, "0.05", 11),
        "requires a supported full pilot design",
    )
    cases = {
        r["key"]: r for r in lines(run / "cases.jsonl") if r["split"] in ("test", "calibration")
    }
    check(len(cases) == len({r["parent"] for r in cases.values()}) == 455, "group counts")
    worlds = {k: possible(c["workflow"]) for k, c in cases.items()}
    pair, a = arm(run, "11/base/pair", cases, worlds)
    entropy, b = arm(run, "11/base/entropy", cases, worlds)
    values, intervals = resample(a, b, cfg["root"])
    comparison = read(run / "metrics.json")["comparisons"]["11/base"]
    check(
        intervals == comparison["intervals"] and all(v == comparison[k] for k, v in values.items()),
        "paired result",
    )
    extra = {}
    if cfg.get("design") == 2:
        extra["alternatives"] = {}
        for policy in ("voi", "voi2", "margin"):
            system = "11/base/" + policy
            details, outputs = arm(run, system, cases, worlds)
            points, limits = resample(a, outputs, cfg["root"])
            comparison = read(run / "metrics.json")["alternatives"][system]
            check(
                limits == comparison["intervals"]
                and all(v == comparison[k] for k, v in points.items()),
                "alternative paired results",
            )
            extra["alternatives"][policy] = {
                "reconstruction": details,
                "points": points,
                "paired_percentiles": limits,
            }
    return {
        **extra,
        "id": read(run / "manifest.json")["id"],
        "pair": pair,
        "entropy": entropy,
        "points": values,
        "paired_percentiles": intervals,
        "replicates": 2000,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    print(json.dumps(main(parser.parse_args().run), indent=2, sort_keys=True))

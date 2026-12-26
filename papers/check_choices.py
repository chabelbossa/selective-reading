"""Post-pilot descriptive audit of actual purchases. See CHOICE_DIAGNOSTIC.md.

Only inspect saved test prefixes that incurred a charge. Compute same-state
alternatives without the rest of the trace. Do not import or fit a new policy.
"""

import argparse
import json
import math
from collections import Counter
from pathlib import Path

from check_acquisition import ARMS, GRID, acceptance, choose, fitted
from check_totals import check, file_hash, lines, read

PILOTS = (
    "hard-pilot-local",
    "bridge-pilot-local",
    "familiar-pilot-local",
    "hard-pilot-sim",
    "hard-pilot-encoder",
)
POLICIES = {f"11/base/{a}": a for a in (*ARMS, "entropy")}


def entropy_choice(estimates, prices, eligible):
    def rank(j):
        p = min(estimates[j], GRID - estimates[j]) / GRID
        h = -(p * math.log2(p) + (1 - p) * math.log2(1 - p)) if p else 0.0
        return -h / prices[j], prices[j], eligible[j]

    return min(eligible, key=rank)


def audit(run):
    seal = read(run / "COMPLETE.json")
    check(seal["index_sha256"] == file_hash(run / "index.json"), "invalid seal")
    index = read(run / "index.json")
    for name in ("cases.jsonl", "readings.jsonl", "episodes.jsonl.gz", "trajectories.jsonl.gz"):
        check(index[name] == file_hash(run / name), f"changed {name}")
    data = list(lines(run / "cases.jsonl"))
    graphs = {c["key"]: c["workflow"] for c in data if c["split"] == "test"}
    validation = {c["key"]: c["truth"] for c in data if c["split"] == "validation"}
    check(len(graphs) == 256 and len(validation) == 64, "not a full pilot")
    signals = fitted(run, validation, 11)
    wanted = {(key, arm) for key in graphs for arm in POLICIES.values()}
    episodes, schedules, cache = {}, {}, {}
    counts = {
        a: Counter(
            purchases=0,
            multiple_available=0,
            fallback=0,
            fallback_multiple=0,
            differs_from_entropy=0,
        )
        for a in ARMS
    }
    counts["voi2"]["differs_from_one_step"] = 0
    for row in lines(run / "episodes.jsonl.gz"):
        if row["split"] != "test" or row["method"] != "decision" or row["system"] not in POLICIES:
            continue
        key = row["key"], POLICIES[row["system"]]
        check(key in wanted and key not in episodes, "unmatched episode")
        episodes[key] = row
    check(episodes.keys() == wanted, "missing episode")
    for trace in lines(run / "trajectories.jsonl.gz"):
        if trace["split"] != "test" or trace["system"] not in POLICIES:
            continue
        key = trace["key"]
        arm = POLICIES[trace["system"]]
        record = episodes[key, arm]
        check((key, arm) not in schedules, "duplicate trace")
        graph = graphs[key]
        if key not in cache:
            cache[key] = acceptance(graph)
        worlds, regions = cache[key]
        eligible = {j: f["id"] for j, f in enumerate(graph["facts"])}
        prices = [f["price"] for f in graph["facts"]]
        check(sum(prices) == graph.get("budget", sum(prices)), "unsupported budget")
        spent = 0
        purchased = []
        points = trace["points"]
        n = record["reads"]
        check(n == (len(points) - 1 if record["stop"] is None else record["stop"]), "wrong exit")
        for t in range(n):
            estimates = points[t]["estimates"]
            top = entropy_choice(estimates, prices, eligible)
            if arm == "entropy":
                j = top
            else:
                j, fallback = choose(worlds, regions, prices, estimates, eligible, signals, arm)
                check(not fallback or top == j, "fallback is not entropy")
                stats = counts[arm]
                stats["purchases"] += 1
                stats["fallback"] += fallback
                if len(eligible) > 1:
                    stats["multiple_available"] += 1
                    stats["fallback_multiple"] += fallback
                    stats["differs_from_entropy"] += j != top
                    if arm == "voi2":
                        alt, _ = choose(
                            worlds, regions, prices, estimates, eligible, signals, "voi"
                        )
                        stats["differs_from_one_step"] += j != alt
            (obs,) = points[t + 1]["added"]
            check(eligible[j] == obs["fact"] and prices[j] == obs["price"], "wrong action")
            purchased.append(eligible.pop(j))
            spent += prices[j]
        check(spent == record["price"], "wrong price")
        schedules[key, arm] = tuple(purchased)
    check(schedules.keys() == wanted, "missing trajectory")
    horizons = Counter(
        different_order_or_contents=0,
        different_set=0,
        two_costs_less=0,
        two_costs_more=0,
        same_price=0,
        different_return=0,
        different_mistake_flag=0,
        extra_price_for_two=0,
    )
    for key in graphs:
        a, b = schedules[key, "voi"], schedules[key, "voi2"]
        x, y = episodes[key, "voi"], episodes[key, "voi2"]
        horizons["different_order_or_contents"] += a != b
        horizons["different_set"] += set(a) != set(b)
        horizons["two_costs_less"] += y["price"] < x["price"]
        horizons["two_costs_more"] += y["price"] > x["price"]
        horizons["same_price"] += y["price"] == x["price"]
        horizons["different_return"] += x["decision"] != y["decision"]
        horizons["different_mistake_flag"] += bool(x["error"]) != bool(y["error"])
        horizons["extra_price_for_two"] += y["price"] - x["price"]
    return {
        "id": seal["id"],
        "test_workflows": len(graphs),
        "by_policy": counts,
        "two_vs_one": horizons,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("runs"))
    args = parser.parse_args()
    print(json.dumps({k: audit(args.root / k) for k in PILOTS}, indent=2, sort_keys=True))

"""Independent descriptive arithmetic over the ledgers. No project imports.

Written after the pilot started. This checks reported counts and diagnoses
shortcuts. It cannot establish calibration validity or external generality.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import re
from collections import Counter
from pathlib import Path


def file_hash(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    with path.open() as f:
        return json.load(f)


def lines(path):
    with gzip.open(path, "rt") if path.suffix == ".gz" else path.open() as f:
        for line in f:
            yield json.loads(line)


def check(condition, reason):
    if not condition:
        raise ValueError(reason)


def feature_collision(text, vocab):
    def features(document):
        seq = re.findall("[a-z]+", document.lower())
        return Counter(
            s
            for n in (1, 2, 3)
            for j in range(len(seq) - n + 1)
            if (s := " ".join(seq[j : j + n])) in vocab
        )

    opposite = re.sub(r"\b(in)?operative\b", lambda m: "operative" if m[1] else "inoperative", text)
    if opposite == text:
        flip = {
            "denied": "granted",
            "forbidden": "permitted",
            "granted": "denied",
            "permitted": "forbidden",
        }
        opposite = re.sub(r"\b(denied|granted|forbidden|permitted)\b", lambda m: flip[m[0]], text)
    check(opposite != text, "unknown wording")
    return features(text) == features(opposite)


def inspect(run):
    stamp = read(run / "COMPLETE.json")
    check(stamp["index_sha256"] == file_hash(run / "index.json"), "seal")
    for name, h in read(run / "index.json").items():
        check(Path(name).name == name and file_hash(run / name) == h, "digest mismatch")
    data = {c["key"]: c for c in lines(run / "cases.jsonl")}
    cfg = read(run / "config.json")
    seed = cfg["model_seeds"][0]
    backend = read(run / "manifest.json")["backend"]
    models = read(run / "models.json")[str(seed)]["readers"]
    test = {k for k, c in data.items() if c["split"] == "test"}
    check(len(test) == len({data[k]["parent"] for k in test}) == cfg["test"], "test groups")
    tables = {r["key"]: r["values"] for r in lines(run / "readings.jsonl") if r["seed"] == seed}
    summary = {}
    for split in (
        "calibration",
        "test",
        "novel",
        "large",
        "concentrated",
        "dense",
        "correlated",
        "mesh",
    ):
        subset = {k for k in tables if data[k]["split"] == split}
        if not subset:
            continue
        stats = Counter()
        for k in sorted(subset):
            for j, bit in enumerate(data[k]["truth"]):
                stats["items"] += 1
                for model, values in tables[k].items():
                    stats[f"{model}_wrong"] += int((values[j] >= 500000) != (bit == "1"))
                    stats[f"{model}_at_endpoint"] += int(values[j] in (0, 1000000))
                if split == "novel" and backend == "local":
                    stats["opposite_status_same_features"] += int(
                        feature_collision(data[k]["texts"][j], set(models["paid"]["vocabulary"]))
                    )
        summary[split] = dict(stats)
    policies = {}
    prefix = f"{seed}/base/"
    for row in lines(run / "episodes.jsonl.gz"):
        if not row["system"].startswith(prefix) or row["key"] not in test:
            continue
        policy = row["system"].split("/")[-1] + "/" + row["method"]
        bucket = policies.setdefault(policy, {})
        check(row["key"] not in bucket, "duplicate")
        bucket[row["key"]] = row
    recorded = read(run / "metrics.json")
    totals = {}
    for name, items in policies.items():
        check(set(items) == test, "incomplete pairing")
        counts = Counter()
        for k, item in items.items():
            claimed = item["decision"]["kind"] != "ABSTAIN"
            counts["requests"] += 1
            counts["answers"] += int(claimed)
            counts["bad"] += int(bool(item["error"]))
            counts["price"] += item["price"]
            counts["reads"] += item["reads"]
            counts["paid_calls"] += item["paid_calls"]
            counts["bad_at_prefix_zero"] += int(bool(item["error"]) and item["reads"] == 0)
            if claimed:
                prices = {f["id"]: f["price"] for f in data[k]["workflow"]["facts"]}
                proof = item["proof"]
                obs = proof["observations"]
                counts["truth_excluded"] += int(data[k]["truth"] not in proof["worlds"])
                check(not item["error"] or data[k]["truth"] not in proof["worlds"], "false proof")
                check(sum(prices[o["fact"]] for o in obs) == item["price"], "invoice")
                check(len(obs) == len({o["fact"] for o in obs}) == item["reads"], "repeat charge")
        expected = recorded["operating"]["test"][prefix + name]
        for key in ("answers", "bad"):
            check(counts[key] == expected[key], "decision count")
        for key in ("price", "reads", "paid_calls"):
            check(counts[key] == expected["total"][key], "total")
        totals[name] = dict(counts)
    pair = policies["pair/decision"]
    whole = policies["pair/world"]
    changed = [k for k in test if pair[k]["reads"] < whole[k]["reads"]]
    check(all(pair[k]["reads"] <= whole[k]["reads"] for k in test), "unexpected delay")
    comp = {
        key: 1 - totals["pair/decision"][key] / totals["entropy/decision"][key]
        if totals["entropy/decision"][key]
        else None
        for key in ("price", "reads")
    }
    estimate = recorded["comparisons"][prefix[:-1]]["saving"]
    check(
        (estimate is None and comp["price"] is None)
        or math.isclose(estimate, comp["price"], abs_tol=1e-12),
        "saving",
    )
    timing = {}
    for t in lines(run / "latency.jsonl"):
        if t["system"].startswith(prefix) and t["method"] == "decision" and t["key"] in test:
            timing.setdefault(t["system"].split("/")[-1], {})[t["key"]] = t["elapsed_ns"]
    x, y = timing["pair"], timing["read_all"]
    check(set(x) == set(y) == test, "unpaired timing")
    diff = sum(x.values()) - sum(y.values())
    fewer = totals["read_all/decision"]["reads"] - totals["pair/decision"]["reads"]
    exact = {}
    for row in lines(run / "exact.jsonl.gz"):
        if row["scenario"] != "base" or row["seed"] != seed:
            continue
        check(row["key"] not in exact, "repeated exact row")
        n = len(row["worlds"])
        costs = {}
        for name, indices in row["routes"].items():
            check(len(indices) == n, "incomplete exact policy")
            costs[name] = (
                sum(
                    sum(obs["price"] for obs in row["proofs"][i]["proof"]["observations"])
                    for i in indices
                )
                / n
            )
        check(costs["optimal"] == row["optimal_total"] / n == min(costs.values()), "DP")
        exact[row["key"]] = costs
    check(set(exact) == test, "missing graph")
    names = next(iter(exact.values()))
    means = {name: math.fsum(v[name] for v in exact.values()) / len(test) for name in names}
    for name, cost in means.items():
        check(math.isclose(cost, recorded["exact"]["means"][prefix[:-1]][name]["price"]), "E mean")
    return {
        "id": stamp["id"],
        "backend": backend,
        "seed": seed,
        "bit_diagnostics": summary,
        "paired_saving": comp,
        "request_totals": totals,
        "pair_vs_world": {
            "earlier": len(changed),
            "bad_at_earlier": sum(bool(pair[k]["error"]) for k in changed),
            "whole_correct_at_earlier": sum(
                not whole[k]["error"] and whole[k]["decision"]["kind"] != "ABSTAIN" for k in changed
            ),
        },
        "exact_price": means,
        "pair_more_expensive_E": sum(a["pair"] > a["entropy"] for a in exact.values()),
        "pair_vs_batch": {
            "faster": sum(x[k] < y[k] for k in test),
            "fewer_items": fewer,
            "extra_ms": diff / 1e6 / len(test),
            "hypothetical_extra_us_per_item_to_tie": diff / 1e3 / fewer
            if fewer and backend != "simulated"
            else None,
        },
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    print(json.dumps(inspect(parser.parse_args().run), indent=2, sort_keys=True))

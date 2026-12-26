"""Descriptive, matched language contrasts from the three fresh local arms.

Recompute reader errors, invoices on abstention, paired decision changes and
price from the raw ledgers. Resample whole test workflows, never individual
notices. Keep the historical sample out of the matched contrasts.
"""

import argparse
import hashlib
import json
import random
from collections import defaultdict
from pathlib import Path

from check_totals import check, lines, read


def load(run):
    cfg = read(run / "config.json")
    check(
        cfg["root"] == 724631 and cfg["test"] == 256 and cfg["model_seeds"] == [11, 23, 47],
        "pilot specification",
    )
    cases = {r["key"]: r for r in lines(run / "cases.jsonl") if r["split"] == "test"}
    check(len(cases) == 256, "test size")
    tables = {
        r["key"]: r["values"]
        for r in lines(run / "readings.jsonl")
        if r["key"] in cases and r["seed"] == 11
    }
    outputs = defaultdict(dict)
    for row in lines(run / "episodes.jsonl.gz"):
        if (
            row["split"] == "test"
            and row["system"].startswith("11/base/")
            and row["method"] == "decision"
        ):
            outputs[row["system"][8:]][row["key"]] = row
    check(all(cases.keys() == rows.keys() for rows in outputs.values()), "unpaired test rows")
    return cases, tables, outputs


def mistake_count(truth, values):
    return sum((p >= 500000) != (b == "1") for b, p in zip(truth, values, strict=True))


def contrast(a, b):
    cases, estimated, results = a
    paired, other, controls = b
    check(list(cases) == list(paired), "parent order")
    attributes = ("parent", "workflow", "truth", "variant", "lineage")
    for k in cases:
        check(all(cases[k][x] == paired[k][x] for x in attributes), "changed latent assignment")
    counts = {}
    intervals = {}
    columns = {}
    for reader in ("cheap", "paid", "bigram"):
        diffs = []
        for key, c in cases.items():
            truth = c["truth"]
            diffs.append(
                mistake_count(truth, estimated[key][reader])
                - mistake_count(truth, other[key][reader])
            )
        columns[reader + "_errors"] = diffs
    for policy in ("pair", "entropy", "voi", "voi2", "margin", "read_all"):
        p = results[policy]
        q = controls[policy]
        columns[policy + "_price"] = [p[k]["price"] - q[k]["price"] for k in cases]
        columns[policy + "_coverage"] = [
            int(p[k]["stop"] is not None) - int(q[k]["stop"] is not None) for k in cases
        ]
        columns[policy + "_error"] = [
            int(bool(p[k]["error"])) - int(bool(q[k]["error"])) for k in cases
        ]
    n = len(cases)
    sizes = [len(row["truth"]) for row in cases.values()]
    seed = hashlib.sha256(b'[724631,"paired-bootstrap",256]').digest()
    rng = random.Random(int.from_bytes(seed, "big"))
    draws = defaultdict(list)
    for _ in range(2000):
        indices = rng.choices(range(n), k=n)
        items = sum(map(sizes.__getitem__, indices))
        for key, diffs in columns.items():
            denom = items if key.endswith("_errors") else n
            draws[key].append(sum(map(diffs.__getitem__, indices)) / denom)
    for key, diffs in columns.items():
        sorted_draws = sorted(draws[key])
        intervals[key] = [sorted_draws[49], sorted_draws[1949]]
        counts[key] = {
            "hard_more": sum(d > 0 for d in diffs),
            "hard_less": sum(d < 0 for d in diffs),
            "difference": sum(diffs) / (sum(sizes) if key.endswith("_errors") else n),
        }
    return {
        "workflows": n,
        "notices": sum(sizes),
        "rates_and_mean_prices": counts,
        "paired_intervals": intervals,
    }


def invoices(run, results):
    metrics = read(run / "metrics.json")["operating"]["test"]
    by_policy = {}
    for name, rows in results.items():
        recorded = metrics["11/base/" + name + "/decision"]
        answered = [v for v in rows.values() if v["stop"] is not None]
        abstentions = [v for v in rows.values() if v["stop"] is None]
        cost = sum(v["price"] for v in rows.values())
        on_abstention = sum(v["price"] for v in abstentions)
        bad = sum(bool(v["error"]) for v in answered)
        check(
            recorded["answers"] == len(answered)
            and recorded["bad"] == bad
            and recorded["total"]["price"] == cost,
            "invoices do not reconcile",
        )
        by_policy[name] = {
            "answered": len(answered),
            "bad": bad,
            "abstained": len(abstentions),
            "cost": cost,
            "cost_on_abstention": on_abstention,
            "cost_on_answers": cost - on_abstention,
        }
    return by_policy


def compare(root):
    paths = {name: root / f"{name}-pilot-local" for name in ("hard", "bridge", "familiar")}
    data = {name: load(path) for name, path in paths.items()}
    check(
        read(paths["hard"] / "index.json")["models.json"]
        == read(paths["familiar"] / "index.json")["models.json"],
        "changed model",
    )
    return {
        "convention": "Hard minus named control. Reader errors per notice. Decision rates and prices per workflow. Positive means higher on hard.",
        "bootstrap": "2,000 paired draws of 256 workflows. Fixed models and thresholds. Descriptive only.",
        "runs": {name: read(path / "manifest.json")["id"] for name, path in paths.items()},
        "invoices": {name: invoices(path, data[name][2]) for name, path in paths.items()},
        "matched": {name: contrast(data["hard"], data[name]) for name in ("familiar", "bridge")},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("runs"))
    print(json.dumps(compare(parser.parse_args().root), indent=2, sort_keys=True))

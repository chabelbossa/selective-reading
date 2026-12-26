"""Descriptive and paired statistics. No model dependencies or pooled stochastic seeds."""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from collections.abc import Sequence
from pathlib import Path
from statistics import fmean

from .acquisition import ADDITIONAL, VALUE
from .evidence import rows
from .exact_study import summarize
from .generator import Case, rng
from .readers import reader_scores
from .schema import Row, answer, read, require

FIELDS = ("price", "reads", "calls", "paid_calls", "cheap_calls", "cheap_items", "tokens")


def ratio(n: float, d: float) -> float | None:
    return n / d if d else None


def wilson(x: int, n: int) -> list[float] | None:
    require(0 <= x <= n, "invalid Bernoulli counts")
    if not n:
        return None
    z = 1.959963984540054
    center = (x + z * z / 2) / (n + z * z)
    radius = z * math.sqrt(x * (n - x) / n + z * z / 4) / (n + z * z)
    return [0.0 if x == 0 else center - radius, 1.0 if x == n else center + radius]


def quantile(v: Sequence[float], p: float) -> float:
    require(bool(v) and 0 <= p <= 1, "invalid empirical quantile")
    return sorted(v)[max(0, math.ceil(len(v) * p) - 1)]


def interval(v: Sequence[float]) -> list[float] | None:
    return [quantile(v, 0.025), quantile(v, 0.975)] if v else None


def accounting(items: Sequence[Row]) -> Row:
    return {
        k: sum(r[k] for r in items) if items and items[0][k] is not None else None for k in FIELDS
    }


def answered(row: Row) -> bool:
    return row["decision"]["kind"] != "ABSTAIN"


def method(row: Row) -> str:
    return row["system"] + "/" + row["method"]


def operating(items: Sequence[Row]) -> Row:
    n = len(items)
    a = sum(answered(r) for r in items)
    errors = Counter(r["error"] for r in items if r["error"])
    f = errors.total()
    total = accounting(items)
    regrets = Counter(str(r["regret"]) for r in items if r["regret"] is not None)
    forced = sum(bool(r["forced"]["error"]) for r in items) if "forced" in items[0] else None
    return {
        "n": n,
        "answers": a,
        "bad": f,
        "abstain": n - a,
        "coverage": a / n,
        "marginal": f / n,
        "conditional": ratio(f, a),
        "correct": (a - f) / n,
        "coverage_ci": wilson(a, n),
        "marginal_ci": wilson(f, n),
        "conditional_ci": wilson(f, a),
        "correct_ci": wilson(a - f, n),
        "errors": dict(errors),
        "feasible_regret": dict(regrets),
        "excess_rate": errors["REGRET"] / n,
        "forced_bad": forced,
        "forced_rate": ratio(forced, n) if forced is not None else None,
        "total": total,
        **{k: v / n if v is not None else None for k, v in total.items()},
    }


def paired(
    a: Sequence[Row], b: Sequence[Row], root: int, reps: int, comparator: str = "entropy"
) -> Row:
    """Arm A vs comparator B. Price advantage is B minus A. Risks use A minus B."""
    require(
        len(a) == len(b)
        and bool(a)
        and all(i["key"] == j["key"] for i, j in zip(a, b, strict=True))
        and len({i["key"] for i in a}) == len(a),
        "unpaired or repeated episode",
    )
    n = len(a)
    vectors = [[r[field] for r in items] for field in ("price", "reads") for items in (a, b)]
    vectors.extend(
        [
            [int(answered(x)) - int(answered(y)) for x, y in zip(a, b, strict=True)],
            [int(bool(x["error"])) - int(bool(y["error"])) for x, y in zip(a, b, strict=True)],
        ]
    )

    def stats(sums: list[float]) -> Row:
        pa, pb, ra, rb, coverage, error = sums
        return {
            "absolute": (pb - pa) / n,
            "saving": ratio(pb - pa, pb),
            "read_absolute": (rb - ra) / n,
            "read_saving": ratio(rb - ra, rb),
            "coverage_diff": coverage / n,
            "bad_diff": error / n,
        }

    point = stats([sum(v) for v in vectors])
    samples: dict[str, list[float]] = defaultdict(list)
    random = rng(root, "paired-bootstrap", n)
    for _ in range(reps):
        draw = random.choices(range(n), k=n)
        values = stats([sum(map(v.__getitem__, draw)) for v in vectors])
        for k, x in values.items():
            if x is not None:
                samples[k].append(x)
    both = [(x, y) for x, y in zip(a, b, strict=True) if answered(x) and answered(y)]
    joint: Row = {"n": len(both)}
    if both:
        joint.update(
            {"pair": operating([x for x, _ in both]), comparator: operating([y for _, y in both])}
        )
    return {
        "n": n,
        "replicates": reps,
        **point,
        "intervals": {k: interval(samples[k]) for k in point},
        "undefined": {k: reps - len(samples[k]) for k in point},
        "joint_selection_biased": joint,
        "cheaper": sum(x["price"] < y["price"] for x, y in zip(a, b, strict=True)),
        "dearer": sum(x["price"] > y["price"] for x, y in zip(a, b, strict=True)),
    }


def paired_challenges(items: Sequence[Row], cases: dict[str, Case]) -> Row:
    groups: dict[str, list[Row]] = defaultdict(list)
    for r in items:
        groups[cases[r["key"]].group].append(r)
    both = success = changed = one_sided = different_schedule = 0
    for group in groups.values():
        require(len(group) == 2, "challenge requires both siblings")
        first, second = sorted(group, key=lambda r: cases[r["key"]].variant != "base")
        a, b = answer(first["decision"]), answer(second["decision"])
        mapping = dict(cases[second["key"]].edge_map)
        if mapping and isinstance(a, tuple):
            a = tuple(mapping[k] for k in a)
        different_schedule += int(first["price"] != second["price"])
        one_sided += int(answered(first) != answered(second))
        if answered(first) and answered(second):
            both += 1
            changed += int(a != b)
            success += int(not first["error"] and not second["error"])
    n = len(groups)
    kind = items[0]["split"]
    wrong = both - changed if kind == "change" else changed
    return {
        "groups": n,
        "both": both,
        "both_rate": both / n,
        "both_ci": wilson(both, n),
        "strict_success": success,
        "success_rate": success / n,
        "success_ci": wilson(success, n),
        "one_sided": one_sided,
        "changed_when_both": changed,
        "different_price": different_schedule,
        "wrong_invariance" if kind == "change" else "spurious_sensitivity": wrong,
        "wrong_relation_given_both": ratio(wrong, both),
        "wrong_ci": wilson(wrong, both),
        "pricing": accounting(items),
    }


def reader_metrics(out: Path, cases: dict[str, Case]) -> Row:
    data: dict[int, list[Row]] = defaultdict(list)
    for row in rows(out / "readings.jsonl"):
        if cases[row["key"]].split == "test":
            data[row["seed"]].append(row)
    result: Row = {}
    for seed, items in data.items():
        labels = [int(b) for row in items for b in cases[row["key"]].truth]
        cheap = [v for r in items for v in r["values"]["cheap"]]
        result[str(seed)] = {
            name: reader_scores(
                labels,
                [p for r in items for p in r["values"][name]],
                cheap if name != "cheap" else None,
            )
            for name in items[0]["values"]
        }
    return result


def language_metrics(out: Path, cases: dict[str, Case], seed: int) -> Row:
    groups: dict[str, list[tuple[int, Row]]] = defaultdict(list)
    for row in rows(out / "readings.jsonl"):
        c = cases[row["key"]]
        if c.split not in ("test", "novel") or row["seed"] != seed:
            continue
        for i, kind in enumerate(c.templates):
            groups[c.split + "/" + kind].append(
                (int(c.truth[i]), {k: v[i] for k, v in row["values"].items()})
            )
    return {
        group: {
            name: reader_scores(
                [b for b, _ in entries],
                [v[name] for _, v in entries],
                [v["cheap"] for _, v in entries] if name != "cheap" else None,
            )
            for name in entries[0][1]
        }
        for group, entries in groups.items()
    }


def exact_metrics(out: Path, cases: dict[str, Case], cfg: Row) -> Row:
    groups: dict[str, list[Row]] = defaultdict(list)
    counts: Counter[str] = Counter()
    for row in rows(out / "exact.jsonl.gz"):
        key = f"{row['seed']}/{row['scenario']}"
        groups[key].append({"key": row["key"], **summarize(row)})
        counts["graph_settings"] += 1
        counts["assignments"] += len(row["worlds"])
        counts["decisions"] += len(row["worlds"]) * len(row["routes"])
        counts["unique_proofs_within_graph"] += len(row["proofs"])
    summary: Row = {}
    for key, values in groups.items():
        summary[key] = {
            name: {k: fmean(row[name][k] for row in values) for k in ("price", "reads", "regret")}
            for name in values[0]
            if name != "key"
        }
    first = groups[f"{cfg['model_seeds'][0]}/base"]

    def transform(name: str) -> list[Row]:
        return [
            {
                "key": entry["key"],
                "decision": {"kind": "PATH"},
                "error": None,
                "regret": None,
                **dict.fromkeys(FIELDS, None),
                **entry[name],
            }
            for entry in first
        ]

    # Exact prices can be fractions. Do not treat averaged worlds as Bernoulli outcomes.
    comparison = paired(transform("pair"), transform("entropy"), cfg["root"], cfg["bootstrap"])
    del comparison["joint_selection_biased"]
    losses = [r for r in first if r["pair"]["price"] > r["entropy"]["price"]]
    smallest = min(losses, key=lambda r: size(cases[r["key"]]), default=None)
    extra: Row = {}
    if cfg.get("design") == 2:
        extra["alternatives"] = {}
        for name in VALUE:
            contrast = paired(
                transform("pair"), transform(name), cfg["root"], cfg["bootstrap"], name
            )
            del contrast["joint_selection_biased"]
            extra["alternatives"][name] = contrast
    return {
        **extra,
        "counts": dict(counts),
        "means": summary,
        "paired": comparison,
        "smallest_loss": smallest,
    }


def size(c: Case) -> tuple[int, int, int, int, str]:
    return (
        len(c.graph.facts),
        len(c.graph.worlds()),
        len(c.graph.nodes),
        len(c.graph.edges),
        c.key,
    )


def aggregate(out: Path, data: list[Case], cfg: Row) -> Row:
    cases = {c.key: c for c in data}
    groups: dict[tuple[str, str], list[Row]] = defaultdict(list)
    for row in rows(out / "episodes.jsonl.gz"):
        row.pop("proof")
        groups[row["split"], method(row)].append(row)
    results: Row = {}
    comparisons: Row = {}
    challenges: Row = {}
    for (split, name), items in groups.items():
        if split in ("change", "invariant"):
            challenges.setdefault(split, {})[name] = paired_challenges(items, cases)
        else:
            results.setdefault(split, {})[name] = operating(items)
        if split == "test" and name.endswith("/pair/decision"):
            comparison = groups[split, name.replace("/pair/", "/entropy/")]
            comparisons[name.removesuffix("/pair/decision")] = paired(
                items, comparison, cfg["root"], cfg["bootstrap"]
            )
    primary = f"{cfg['model_seeds'][0]}/base/"
    a = groups["test", primary + "pair/decision"]
    b = groups["test", primary + "entropy/decision"]
    losses = [x["key"] for x, y in zip(a, b, strict=True) if x["price"] > y["price"]]
    mistakes = [r["key"] for r in a if r["error"]]
    successes = [r["key"] for r in a if answered(r) and r["reads"] and not r["error"]]
    examples = {
        name: min(keys, key=lambda k: size(cases[k]), default=None)
        for name, keys in (("loss", losses), ("bad", mistakes), ("paid_success", successes))
    }
    controls: Row = {}
    for (split, name), items in groups.items():
        if split == "test" and name.endswith("/world"):
            base = groups[split, name.removesuffix("world") + "decision"]
            controls[name.removesuffix("/world")] = {
                "earlier": sum(x["reads"] < y["reads"] for x, y in zip(base, items, strict=True)),
                "extra_answers": sum(
                    answered(x) and not answered(y) for x, y in zip(base, items, strict=True)
                ),
                "later": sum(x["reads"] > y["reads"] for x, y in zip(base, items, strict=True)),
            }
    extra: Row = {}
    if cfg.get("design") == 2:
        extra["language"] = language_metrics(out, cases, cfg["model_seeds"][0])
        extra["alternatives"] = {
            f"{seed}/base/{name}": paired(
                groups["test", f"{seed}/base/pair/decision"],
                groups["test", f"{seed}/base/{name}/decision"],
                cfg["root"],
                cfg["bootstrap"],
                name,
            )
            for seed in cfg["model_seeds"]
            for name in ADDITIONAL
        }
    return {
        **extra,
        "exact": exact_metrics(out, cases, cfg),
        "operating": results,
        "comparisons": comparisons,
        "controls": controls,
        "challenges": challenges,
        "readers": reader_metrics(out, cases),
        "examples": examples,
        "calibration_cost": {
            k: accounting([i["cost"] for i in rec["scores"]])
            for k, rec in read(out / "calibration.json").items()
        },
    }


def timings(out: Path, data: list[Case]) -> Row:
    by_method: dict[str, list[Row]] = defaultdict(list)
    for r in rows(out / "latency.jsonl"):
        if r["split"] == "test":
            by_method[method(r)].append(r)
    summary: Row = {}
    for key, items in by_method.items():
        ns = [r["elapsed_ns"] for r in items]
        summary[key] = {
            "mode": items[0]["mode"],
            "n": len(ns),
            "mean_ms": fmean(ns) / 1e6,
            "p50_ms": quantile(ns, 0.5) / 1e6,
            "p95_ms": quantile(ns, 0.95) / 1e6 if len(ns) >= 100 else None,
            "p99_ms": quantile(ns, 0.99) / 1e6 if len(ns) >= 1000 else None,
            "per_second": 1e9 / fmean(ns),
            "component_ms": {
                c: fmean(r["components"][c] for r in items) / 1e6 for c in items[0]["components"]
            },
        }
    by_reader: dict[str, list[Row]] = defaultdict(list)
    tests = {c.key for c in data if c.split == "test"}
    for r in rows(out / "perception.jsonl"):
        if r["key"] in tests:
            by_reader[f"{r['seed']}/{r['reader']}"].append(r)
    costs = {
        k: {
            "calls": len(v),
            "items": sum(i["items"] for i in v),
            "ms_per_call": fmean(i["ns"] for i in v) / 1e6,
            "ms_per_item": sum(i["ns"] for i in v) / sum(i["items"] for i in v) / 1e6,
        }
        for k, v in by_reader.items()
    }
    sizes: dict[int, list[int]] = defaultdict(list)
    for k, items in by_method.items():
        if k.startswith("11/base/") and k.endswith("/decision"):
            for item in items:
                for invocation in item["invocations"]:
                    if invocation["reader"] == "paid":
                        sizes[invocation["items"]].append(invocation["ns"])
    return {
        "test": summary,
        "paired": timing_pairs(by_method, read(out / "config.json")),
        "readers": costs,
        "paid_batch_sizes": {
            str(n): {"calls": len(v), "mean_ms": fmean(v) / 1e6} for n, v in sizes.items()
        },
    }


def timing_pairs(records: dict[str, list[Row]], cfg: Row) -> Row:
    """Randomized within-request blocks. Preserve pairing in each resample."""
    base = f"{cfg['model_seeds'][0]}/base/"
    treatment = records[base + "pair/decision"]
    comparisons: Row = {}
    extra = ADDITIONAL if cfg.get("design") == 2 else ()
    for name in (
        "entropy",
        "read_all",
        "cheap",
        "path",
        "regions",
        "mlp",
        "linear",
        "random",
        *extra,
    ):
        baseline = records[base + name + "/decision"]
        require([x["key"] for x in treatment] == [y["key"] for y in baseline], "timing pairs")
        a = [r["elapsed_ns"] for r in treatment]
        b = [r["elapsed_ns"] for r in baseline]
        saved = []
        differences = []
        n = len(a)
        random = rng(cfg["root"], "timing-bootstrap", n)
        for _ in range(cfg["bootstrap"]):
            draw = random.choices(range(n), k=n)
            x = sum(map(a.__getitem__, draw))
            y = sum(map(b.__getitem__, draw))
            saved.append(1 - x / y)
            differences.append((y - x) / n / 1e6)
        comparisons[name] = {
            "saving": 1 - sum(a) / sum(b),
            "ci": interval(saved),
            "saved_ms": (sum(b) - sum(a)) / n / 1e6,
            "saved_ms_ci": interval(differences),
            "faster": sum(x < y for x, y in zip(a, b, strict=True)),
        }
    return comparisons

"""Offline adjudication. Uses the enumerator for truth, proofs and all noisy maxima.

Schedule replay additionally uses the public policy implementation. It never
substitutes for the independent reference checks. No NumPy, Torch, ONNX or
tokenizer import is needed to verify a stored bundle.
"""

from __future__ import annotations

import math
from collections import Counter
from fractions import Fraction
from itertools import zip_longest
from pathlib import Path
from typing import Any

from .audit import audit, probes, structure
from .calibration import Method, bind
from .checker import Verdict, check
from .design import System, charges, modify, systems
from .evidence import integrity, partitions, rows, source
from .exact_study import trials
from .generator import Case, build, rng, words
from .learning import restore_rankers
from .measurement import potential
from .perception import channels, fit_channel
from .policies import Selector
from .readers import simulate, tokens
from .records import Rule
from .reference import Oracle, Result
from .schema import GRID, INF, Row, decision, digest, dumps, integer, quantize, read, require
from .solver import Space
from .statistics import aggregate, timings
from .trajectory import Trace


def same(a: Any, b: Any, what: str) -> None:
    if dumps(a) != dumps(b):
        raise ValueError(f"evidence mismatch: {what}")


def local_reference(text: str, model: Row, vocabulary: dict[str, int]) -> int:
    """Scalar re-evaluation of saved compact parameters, with no inference library."""
    counts = Counter(tokens(text, model["order"]))
    active = [(vocabulary[k], v) for k, v in counts.items() if k in vocabulary]
    layers = model["layers"]
    if len(layers) == 4:
        weights, bias = layers[:2]
        hidden = [
            math.tanh(math.fsum(weights[i][j] * v for i, v in active) + b)
            for j, b in enumerate(bias)
        ]
        z = math.fsum(v * w[0] for v, w in zip(hidden, layers[2], strict=True)) + layers[3][0]
    else:
        z = math.fsum(layers[0][i][0] * v for i, v in active) + layers[1][0]
    return quantize(1 / (1 + math.exp(-z / model["temperature"])))


def check_readings(
    out: Path, cases: list[Case], models: Row, meta: Row
) -> dict[tuple[int, str], Row]:
    cfg = meta["config"]
    expected = {
        (seed, c.key): c for seed in cfg["model_seeds"] for c in cases if c.split != "train"
    }
    saved = {}
    vocabs: dict[tuple[int, str], dict[str, int]] = {}
    for table in rows(out / "readings.jsonl"):
        seed, key = table["seed"], table["key"]
        c = expected.pop((seed, key))
        if meta["backend"] == "simulated":
            same(table["values"], simulate(c, cfg["root"], seed), "simulated potential outcomes")
            require(table["lengths"] is None, "simulated tokens claimed")
        else:
            parameters = models[str(seed)]["readers"]
            require(
                set(parameters) == set(table["values"]) == set(table["lengths"]),
                "reader list changed",
            )
            for name, p in parameters.items():
                vals = table["values"][name]
                require(
                    len(c.texts) == len(vals) and len(vals) == len(table["lengths"][name]),
                    "batch length",
                )
                for v in vals:
                    integer(v, 0, GRID)
                if "vocabulary" in p:
                    if (seed, name) not in vocabs:
                        vocabs[seed, name] = {k: i for i, k in enumerate(p["vocabulary"])}
                    same(
                        [local_reference(t, p, vocabs[seed, name]) for t in c.texts],
                        vals,
                        "scalar reader",
                    )
                    same([len(words(t)) for t in c.texts], table["lengths"][name], "word count")
                else:
                    same(p, meta["model_recipe"], "frozen revision")
        saved[seed, key] = table
    require(not expected, "missing readings")
    return saved


def check_exact(out: Path, cases: list[Case], cfg: Row, models: Row) -> Row:
    graphs = proofs = decisions = 0
    for row, expected in zip_longest(rows(out / "exact.jsonl.gz"), trials(cases, cfg, models)):
        require(row is not None and expected is not None, "exact grid size")
        assert row is not None and expected is not None
        same(row, expected, "exact trial and policy replay")
        graphs += 1
        proofs += len(row["proofs"])
        decisions += len(row["worlds"]) * len(row["routes"])
    return {"graph_settings": graphs, "proofs": proofs, "decisions": decisions}


def reference_points(trace: Trace, ref: Oracle) -> list[Result]:
    results = []
    for point in trace.points:
        p = point.proposal
        r = ref.proposal(point.estimates)
        same(
            (p.answer, p.margin, p.confidence, p.scores, p.witness),
            (r.proposal, r.margin, r.confidence, tuple(r.scores.values()), r.witness),
            "oracle proposal",
        )
        results.append(r)
    return results


def check_fit(
    system: System, entries: list[Row], record: Row, meta: Row, models: Row
) -> dict[Method, Rule]:
    cfg = meta["config"]
    same(entries, record["scores"], "calibration trace labels")
    require(
        len(entries) == cfg["calibration"] == record["n"] and record["alpha"] == cfg["alpha"],
        "calibration count or risk",
    )
    risk = Fraction(cfg["alpha"])
    numerator = (len(entries) + 1) * (risk.denominator - risk.numerator)
    k = (numerator + risk.denominator - 1) // risk.denominator
    require(record["rank"] == k, "calibration rank")
    for m in ("decision", "world", "confidence"):
        values = sorted(r[m] for r in entries)
        q = INF if len(values) < k else values[k - 1]
        same(q, record["thresholds"][m], "order statistic")
    return {m: bind(record, system.fingerprint(meta, models), m) for m in system.methods}


def check_episode(
    r: Row,
    system: System,
    c: Case,
    ref: Oracle,
    points: list[Result],
    trace: Trace,
    rule: Rule,
    table: Row,
) -> Verdict | None:
    """Bind the entire stored episode to the adjudicated decision and charged prefix."""
    eligible = [len(points) - 1] if system.policy == "read_all" else list(range(len(points)))
    hit = next(
        (
            i
            for i in eligible
            if (points[i].confidence if rule.method == "confidence" else points[i].margin)
            > rule.threshold
        ),
        None,
    )
    t = hit if hit is not None else len(points) - 1
    y = points[t].proposal if hit is not None else "ABSTAIN"
    history = trace.prefix(t)
    verdict = None
    if hit is not None:
        verdict = check(ref.graph, r["proof"], history, trace.points[0].estimates, rule, ref)
        require(verdict.status == "VERIFIED", f"offline proof: {verdict.reason}")
    else:
        require(r["proof"] is None, "proof for abstention")
    cost = charges(
        ref.graph, table, [o.fact for o in history], system.paid, system.policy == "read_all"
    )
    expected: Row = {
        "key": c.key,
        "system": system.key,
        "method": rule.method,
        "split": c.split,
        "stop": hit,
        "decision": decision(y, "no-strict-exit"),
        "proof": r["proof"],
        **ref.grade(y, c.truth),
        **cost,
    }
    if system.policy in ("cheap", "read_all"):
        expected["forced"] = ref.grade(points[-1].proposal, c.truth)
    same(r, expected, "stopping, price, answer or error")
    return verdict


def check_noisy(
    out: Path, cases: list[Case], meta: Row, models: Row, tables: dict[tuple[int, str], Row]
) -> Row:
    cfg = meta["config"]
    selected = systems(meta)
    response = channels(models)
    ranks = {s: restore_rankers(models[str(s.seed)]["rankers"]) for s in selected}
    fitted = read(out / "calibration.json")
    require(set(fitted) == {s.key for s in selected}, "calibration systems")
    entries: dict[System, list[Row]] = {s: [] for s in selected}
    traces = rows(out / "trajectories.jsonl.gz")
    episodes = rows(out / "episodes.jsonl.gz")
    failures = rows(out / "failures.jsonl")
    timing = rows(out / "latency.jsonl")
    counts: Counter[str] = Counter()
    rules: dict[System, dict[Method, Rule]] = {}
    for c in cases:
        if c.split in ("train", "validation"):
            continue
        if c.split != "calibration" and not rules:
            rules = {s: check_fit(s, entries[s], fitted[s.key], meta, models) for s in selected}
        pending = []
        for s in selected:
            if not s.includes(c):
                continue
            graph = modify(c.graph, s.scenario)
            table = tables[s.seed, c.key]
            ref = Oracle(graph)
            trace = potential(
                Selector(Space(graph), ranks[s], response[s.seed]), s, cfg["root"], c, table
            )
            same(
                next(traces, None),
                {
                    "key": c.key,
                    "split": c.split,
                    "system": s.key,
                    "points": [p.row() for p in trace.points],
                },
                "potential trajectory",
            )
            counts["traces"] += 1
            verified = reference_points(trace, ref)
            counts["prefixes"] += len(verified)
            if c.split == "calibration":
                eligible = verified[-1:] if s.policy == "read_all" else verified
                bad = [v for v in eligible if v.proposal not in ref.valid[c.truth]]
                obs = trace.prefix(len(verified) - 1)
                entries[s].append(
                    {
                        "key": c.key,
                        "group": c.group,
                        "cost": charges(
                            graph, table, [o.fact for o in obs], s.paid, s.policy == "read_all"
                        ),
                        "decision": max([0, *[v.margin for v in bad]]),
                        "confidence": max([0, *[v.confidence for v in bad]]),
                        "world": max(v.scores[c.truth] for v in eligible),
                    }
                )
                counts["calibration"] += 1
            else:
                for m in s.methods:
                    row = next(episodes, {})
                    check_episode(row, s, c, ref, verified, trace, rules[s][m], table)
                    pending.append((s, m, row))
                    counts["online"] += 1
                    counts["proofs"] += int(row["proof"] is not None)
                    counts["abstain"] += int(row["proof"] is None)
                    if row["error"]:
                        same(row, next(failures, None), "failure ledger")
                        counts["bad"] += 1
        rng(cfg["root"], "timing-block", c.key).shuffle(pending)
        for position, (s, m, row) in enumerate(pending):
            sample = next(timing, {})
            same(
                (
                    sample["key"],
                    sample["position"],
                    sample["system"],
                    sample["method"],
                    sample["split"],
                ),
                (c.key, position, s.key, m, c.split),
                "timing schedule",
            )
            require(
                sample["mode"]
                == ("simulated-lookup" if meta["backend"] == "simulated" else "live"),
                "incorrect timing mode",
            )
            invocations = sample["invocations"]
            sizes = [len(c.truth)] + (
                [row["reads"]] if s.policy == "read_all" else [1] * row["reads"]
            )
            same(
                [(i["reader"], i["items"]) for i in invocations],
                [("cheap" if j == 0 else s.paid, n) for j, n in enumerate(sizes)],
                "actual batch sizes",
            )
            require(len(invocations) == row["calls"], "invocation count")
            components = sample["components"]
            require(
                components["cheap_ns"] == invocations[0]["ns"]
                and components["paid_ns"] == sum(i["ns"] for i in invocations[1:]),
                "reader time",
            )
            require(
                sum(integer(v) for v in components.values()) <= integer(sample["elapsed_ns"], 1),
                "component accounting",
            )
    for stream in (episodes, traces, failures, timing):
        require(next(stream, None) is None, "trailing records")
    return dict(counts)


def verify(out: Path) -> Row:
    seal = integrity(out)
    meta = read(out / "manifest.json")
    cfg = read(out / "config.json")
    same(cfg, meta["config"], "manifest config")
    cases, stats = build(cfg, meta["backend"])
    same(stats, meta["generation"], "generator counters")
    same(partitions(cases), meta["partition_hashes"], "regenerated split hashes")
    same(read(out / "partition_hashes.json"), meta["partition_hashes"], "split record")
    for c, stored in zip_longest(cases, rows(out / "cases.jsonl")):
        require(c is not None and stored is not None, "case count")
        assert c is not None
        same(c.row(), stored, "case regeneration")
    models = read(out / "models.json")
    checks = read(out / "checks.json")
    same(audit(cfg), checks["audit"], "bounded audit")
    same(probes(cases), checks["probes"], "probes")
    same(structure(cases), checks["structure"], "structure")
    tables = check_readings(out, cases, models, meta)
    if cfg.get("design") == 2:
        validation = [c for c in cases if c.split == "validation"]
        for seed in cfg["model_seeds"]:
            same(
                models[str(seed)]["channel"],
                fit_channel(validation, tables, seed),
                "validation response model",
            )
    exact = check_exact(out, cases, cfg, models)
    noisy = check_noisy(out, cases, meta, models, tables)
    for k, v in noisy.items():
        if k != "prefixes":
            same(v, checks["noisy"][k], "online counters")
    metrics = aggregate(out, cases, cfg)
    same(metrics, read(out / "metrics.json"), "regenerated statistics")
    same(timings(out, cases), read(out / "timings.json"), "timing table")
    # Separate primary calculation from the raw all-request ledger.
    first = cfg["model_seeds"][0]
    sums: Counter[str] = Counter()
    checked: Counter[str] = Counter()
    for r in rows(out / "episodes.jsonl.gz"):
        if r["split"] == "test" and r["method"] == "decision":
            sums[r["system"]] += r["price"]
            checked[r["system"]] += 1
    a, b = f"{first}/base/pair", f"{first}/base/entropy"
    require(checked[a] == checked[b] == cfg["test"], "primary denominator")
    saving = 1 - sums[a] / sums[b] if sums[b] else None
    reported = metrics["comparisons"][f"{first}/base"]["saving"]
    require(
        (saving is None and reported is None)
        or (saving is not None and math.isclose(saving, reported, abs_tol=1e-12)),
        "primary estimate",
    )
    return {
        "verified": True,
        "id": seal["id"],
        "semantic": seal["semantic"],
        "source_matches_checkout": meta["source_digest"] == digest(source()),
        "exact": exact,
        "noisy": noisy,
        "primary_totals": [sums[a], sums[b]],
        "n": checked[a],
    }

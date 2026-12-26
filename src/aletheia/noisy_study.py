"""N1-N3, L1, S1. Calibrate separately, hold proposal traces fixed across score controls."""

from __future__ import annotations

from pathlib import Path
from time import perf_counter_ns

from .calibration import Method, bind, calibrate, label
from .design import System, charges, modify, systems
from .evidence import Lines, save, writer
from .generator import Case, rng
from .learning import restore_rankers
from .measurement import live, potential, result
from .perception import Readers, channels
from .policies import Selector
from .records import Rule
from .reference import Oracle
from .schema import Row, decision, require
from .solver import Space
from .trajectory import Trace

type Tables = dict[tuple[int, str], Row]


def record_trace(out: Lines, system: System, c: Case, trace: Trace) -> None:
    out.add(
        {
            "key": c.key,
            "split": c.split,
            "system": system.key,
            "points": [p.row() for p in trace.points],
        }
    )


def study(
    out: Path,
    meta: Row,
    cases: list[Case],
    models: Row,
    readers: dict[int, Readers],
    readings: Tables,
    clock: Row,
) -> Row:
    selected = systems(meta)
    cfg = meta["config"]
    root = cfg["root"]
    ranks = {seed: restore_rankers(models[str(seed)]["rankers"]) for seed in readers}
    response = channels(models)
    fingerprints = {s: s.fingerprint(meta, models) for s in selected}
    scores: dict[System, list[Row]] = {s: [] for s in selected}
    counts = {"online": 0, "proofs": 0, "bad": 0, "abstain": 0, "calibration": 0, "warmups": 0}
    with (
        writer(out / "trajectories.jsonl.gz") as traces,
        writer(out / "episodes.jsonl.gz") as episodes,
        writer(out / "failures.jsonl") as failures,
        writer(out / "latency.jsonl") as timing,
    ):
        start = perf_counter_ns()
        for c in cases:
            if c.split != "calibration":
                continue
            for s in selected:
                graph = modify(c.graph, s.scenario)
                selector = Selector(Space(graph), ranks[s.seed], response[s.seed])
                table = readings[s.seed, c.key]
                trace = potential(selector, s, root, c, table)
                record_trace(traces, s, c, trace)
                ref = Oracle(graph)
                stats = label(trace, ref, c.truth)
                history = trace.prefix(len(trace.points) - 1)
                cost = charges(
                    graph, table, [o.fact for o in history], s.paid, s.policy == "read_all"
                )
                scores[s].append({"key": c.key, "group": c.group, "cost": cost, **stats})
                counts["calibration"] += 1
        calibration = {s.key: calibrate(fingerprints[s], scores[s], cfg["alpha"]) for s in selected}
        save(out / "calibration.json", calibration)
        rules: dict[tuple[System, Method], Rule] = {
            (s, m): bind(calibration[s.key], fingerprints[s], m)
            for s in selected
            for m in s.methods
        }
        clock["calibration_ns"] = perf_counter_ns() - start
        first = cfg["model_seeds"][0]
        warm = [c for c in cases if c.split == "validation"][: cfg["warmup"]]
        for c in warm:
            for s in selected:
                if s.seed == first and s.scenario == "base":
                    table = readings[s.seed, c.key]
                    tr = potential(
                        Selector(Space(c.graph), ranks[s.seed], response[s.seed]), s, root, c, table
                    )
                    live(
                        c,
                        s,
                        root,
                        ranks[s.seed],
                        readers[s.seed],
                        table,
                        rules[s, "decision"],
                        tr,
                        -1,
                        response[s.seed],
                    )
                    counts["warmups"] += 1
        start = perf_counter_ns()
        for c in cases:
            if c.split in ("train", "validation", "calibration"):
                continue
            pending: list[tuple[System, Method]] = []
            cache: dict[System, Trace] = {}
            for s in selected:
                if not s.includes(c):
                    continue
                table = readings[s.seed, c.key]
                graph = modify(c.graph, s.scenario)
                tr = potential(
                    Selector(Space(graph), ranks[s.seed], response[s.seed]), s, root, c, table
                )
                cache[s] = tr
                record_trace(traces, s, c, tr)
                pending.extend((s, m) for m in s.methods)
                if "world" in s.methods:
                    dt = tr.stop(rules[s, "decision"])
                    wt = tr.stop(rules[s, "world"])
                    require(wt is None or dt is not None and dt <= wt, "stop ordering violation")
            rng(root, "timing-block", c.key).shuffle(pending)
            block: dict[tuple[System, Method], Row] = {}
            for pos, (s, m) in enumerate(pending):
                table = readings[s.seed, c.key]
                rule = rules[s, m]
                sample, proof = live(
                    c,
                    s,
                    root,
                    ranks[s.seed],
                    readers[s.seed],
                    table,
                    rule,
                    cache[s],
                    pos,
                    response[s.seed],
                )
                timing.add(sample)
                counts["online"] += 1
                counts["proofs"] += int(proof is not None)
                counts["abstain"] += int(proof is None)
                stop, y, obs = result(cache[s], rule)
                graph = modify(c.graph, s.scenario)
                # Only here does the evaluator compare this decision against the hidden world.
                ref = Oracle(graph)
                grade = ref.grade(y, c.truth)
                cost = charges(graph, table, [o.fact for o in obs], s.paid, s.policy == "read_all")
                row = {
                    "key": c.key,
                    "system": s.key,
                    "method": m,
                    "split": c.split,
                    "stop": stop,
                    "decision": decision(y, "no-strict-exit"),
                    "proof": proof,
                    **grade,
                    **cost,
                }
                if s.policy in ("cheap", "read_all"):
                    row["forced"] = ref.grade(cache[s].points[-1].proposal.answer, c.truth)
                block[s, m] = row
            # Use a canonical order in the semantic ledger, independent of timing order.
            for s in cache:
                for method in s.methods:
                    entry = block[s, method]
                    episodes.add(entry)
                    if entry["error"]:
                        failures.add(entry)
                        counts["bad"] += 1
        clock["test_replay_and_live_ns"] = perf_counter_ns() - start
        counts["traces"] = traces.count
    return counts

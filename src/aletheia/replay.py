"""Reconstruct one stored decision and validate it before showing its certificate."""

from __future__ import annotations

from pathlib import Path

from .calibration import bind
from .design import modify, systems
from .evidence import integrity, rows
from .generator import build
from .learning import restore_rankers
from .measurement import potential
from .perception import channels
from .policies import Selector
from .reference import Oracle
from .schema import INF, Row, decision, read, require
from .solver import Space
from .verification import check_episode, reference_points, same


def _one(path: Path, **fields: str | int) -> Row:
    """A duplicate cannot be resolved by taking the first matching row."""
    matches = (row for row in rows(path) if all(row[k] == v for k, v in fields.items()))
    found = next(matches, None)
    if found is None:
        raise ValueError(f"missing row in {path.name}")
    require(next(matches, None) is None, f"duplicate row in {path.name}")
    return found


def replay_case(out: Path, key: str, system: str, method: str) -> Row:
    seal = integrity(out)
    meta = read(out / "manifest.json")
    aliases = read(out / "metrics.json")["examples"]
    key = aliases.get(key, key)
    require(isinstance(key, str), "no such example in this run")
    match = next((s for s in systems(meta) if s.key == system), None)
    if match is None:
        raise ValueError("unknown system")
    kind = next((m for m in match.methods if m == method), None)
    if kind is None:
        raise ValueError("method unavailable for this policy")
    record = read(out / "calibration.json")[system]
    models = read(out / "models.json")
    rule = bind(record, match.fingerprint(meta, models), kind)

    # Reconstruct the chosen case and schedule from the experiment settings and
    # recorded reader outputs. The full verify command also audits all other
    # cases, calibration scores, models, timings and aggregate statistics.
    cfg = read(out / "config.json")
    same(cfg, meta["config"], "manifest config")
    cases, _ = build(cfg, meta["backend"])
    case = next((c for c in cases if c.key == key), None)
    if case is None:
        raise ValueError("unknown case")
    require(match.includes(case) and case.split != "calibration", "not an evaluation episode")
    same(case.row(), _one(out / "cases.jsonl", key=key), "case regeneration")
    graph = modify(case.graph, match.scenario)
    table = _one(out / "readings.jsonl", key=key, seed=match.seed)
    ranks = restore_rankers(models[str(match.seed)]["rankers"])
    selector = Selector(Space(graph), ranks, channels(models)[match.seed])
    trace = potential(selector, match, cfg["root"], case, table)
    stored = _one(out / "trajectories.jsonl.gz", key=key, system=system)
    same(
        stored,
        {
            "key": key,
            "split": case.split,
            "system": system,
            "points": [point.row() for point in trace.points],
        },
        "potential trajectory",
    )
    ref = Oracle(graph)
    proposals = reference_points(trace, ref)
    result = _one(out / "episodes.jsonl.gz", key=key, system=system, method=kind)
    verdict = check_episode(result, match, case, ref, proposals, trace, rule, table)
    stop = result["stop"]
    steps = []
    for i, (point, p) in enumerate(zip(trace.points, proposals, strict=True)):
        score = p.confidence if kind == "confidence" else p.margin
        steps.append(
            {
                "prefix": i,
                "executed": stop is None or i <= stop,
                "observations": [o.row() for o in point.added],
                "estimates": list(point.estimates),
                "answer": decision(p.proposal),
                "margin": p.margin,
                "confidence": p.confidence,
                "truth_score": p.scores[case.truth],
                "witness": p.witness,
                "truth_error": ref.grade(p.proposal, case.truth)["error"],
                "eligible": trace.eligible(i),
                "above_cut": score > rule.threshold,
            }
        )
    return {
        "id": seal["id"],
        "key": key,
        "system": system,
        "method": method,
        "workflow": graph.public(),
        "notices": list(case.texts),
        "evaluator_truth": case.truth,
        "truth_optimum": ref.distance[case.truth],
        "calibration_n": record["n"],
        "rank": record["rank"],
        "q": rule.threshold,
        "prefixes": steps,
        "certificate": verdict,
        "result": result,
    }


def show(record: Row) -> str:
    from .schema import dumps

    display = [
        f"{record['id']}  {record['key']}  {record['system']}  {record['method']}",
        f"Facts in order  {', '.join(f['id'] for f in record['workflow']['facts'])}",
        f"Calibration  {record['rank']} of {record['calibration_n']}   q = {record['q']} millionths",
        f"Evaluator only  truth {record['evaluator_truth']}   optimum {record['truth_optimum']}",
    ]
    for p in record["prefixes"]:
        label = "live" if p["executed"] else "potential only"
        action = (
            ", ".join(f"{o['fact']}={o['value']} (+{o['price']})" for o in p["observations"])
            or "initial"
        )
        margin = "infinite" if p["margin"] == INF else str(p["margin"])
        display.extend(
            [
                f"  t={p['prefix']}  {label}  {action}  {p['estimates']}",
                f"    {dumps(p['answer'])}  margin {margin}  confidence {p['confidence']}  true-world score {p['truth_score']}",
                f"    witness {dumps(p['witness'])}  error {p['truth_error'] or 'none'}",
            ]
        )
    r = record["result"]
    display.append(
        f"Return {dumps(r['decision'])}  price {r['price']}  reads {r['reads']}  calls {r['calls']}"
    )
    display.append(
        f"Proof {record['certificate'] or 'no claim'}   bad return {r['error'] or 'none'}"
    )
    return "\n".join(display)

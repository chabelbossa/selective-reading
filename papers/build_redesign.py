"""Build an offline review page from verified, local pilot ledgers."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from check_binding import edits, predict
from check_language import decode

from aletheia.evidence import integrity, rows
from aletheia.plot import DISPLAY
from aletheia.reference import Oracle
from aletheia.schema import parse, read, require

HARD = "hard-pilot-local"
FAMILIAR = "familiar-pilot-local"
BRIDGE = "bridge-pilot-local"
LABELS = {
    HARD: "Unseen wording",
    FAMILIAR: "Reused layouts",
    BRIDGE: "Original generator",
    "pilot-local": "Original pilot",
    "hard-pilot-sim": "Simulated readings",
    "hard-pilot-encoder": "Frozen encoder",
}
ARMS = ("pair", "entropy", "voi", "voi2", "margin", "read_all")


def panel(run):
    stamp = integrity(run)
    metrics = read(run / "metrics.json")
    times = read(run / "timings.json")
    cfg = read(run / "config.json")
    op = metrics["operating"]["test"]

    def system(key):
        v = op[key]
        return {
            **{
                k: v[k]
                for k in (
                    "answers",
                    "bad",
                    "coverage",
                    "marginal",
                    "conditional",
                    "price",
                    "reads",
                    "paid_calls",
                )
            },
            "price_sum": v["total"]["price"],
            "time": times["test"][key]["mean_ms"],
        }

    def contrast(v):
        return {
            "saving": v["saving"],
            "interval": v["intervals"]["saving"],
            "coverage": v["coverage_diff"],
            "error": v["bad_diff"],
        }

    def by_seed(seed):
        base = f"{seed}/base"
        return {
            "policies": {
                name: system(f"{base}/{name}/decision")
                for name in DISPLAY
                if f"{base}/{name}/decision" in op
            },
            "comparisons": {
                "entropy": contrast(metrics["comparisons"][base]),
                **{
                    name: contrast(metrics["alternatives"][f"{base}/{name}"])
                    for name in ("voi", "voi2", "margin")
                    if "alternatives" in metrics
                },
            },
            "reader_errors": metrics["readers"][str(seed)]["paid"]["errors"],
            "reader": {k: v["accuracy"] for k, v in metrics["readers"][str(seed)].items()},
        }

    return {
        "id": stamp["id"],
        "name": LABELS[run.name],
        "n": cfg["test"],
        "root": cfg["root"],
        "seeds": {str(s): by_seed(s) for s in cfg["model_seeds"]},
    }


def outcomes(run):
    result = {}
    for row in rows(run / "episodes.jsonl.gz"):
        if row["split"] != "test" or row["method"] != "decision":
            continue
        seed, scenario, p = row["system"].split("/")
        if seed == "11" and scenario == "base" and p in ARMS:
            result.setdefault(row["key"], {})[p] = {
                k: row[k] for k in ("stop", "price", "error", "decision", "reads")
            }
    return result


def pick(root, decisions):
    aliases = read(root / HARD / "metrics.json")["examples"]
    out = {
        aliases[k]: label
        for k, label in (
            ("bad", "A wrong return"),
            ("paid_success", "A useful read"),
            ("loss", "Entropy costs less"),
        )
    }

    def ok(row):
        return row["stop"] is not None and not row["error"]

    candidates = decisions[HARD]
    wins = [
        k
        for k, d in candidates.items()
        if k not in out
        and ok(d["pair"])
        and ok(d["voi2"])
        and d["pair"]["price"] > d["voi2"]["price"]
    ]
    if wins:
        k = min(
            wins, key=lambda i: (candidates[i]["voi2"]["price"] - candidates[i]["pair"]["price"], i)
        )
        out[k] = "Two-step value costs less"
    changes = [
        k
        for k, d in candidates.items()
        if k not in out and ok(decisions[FAMILIAR][k]["pair"]) and not ok(d["pair"])
    ]
    if changes:
        k = min(
            changes,
            key=lambda i: (
                candidates[i]["pair"]["stop"] is None,
                candidates[i]["pair"]["price"],
                i,
            ),
        )
        out[k] = "Same graph, different wording"
    return out


def examples(root):
    arms = (HARD, FAMILIAR, BRIDGE)
    decisions = {run: outcomes(root / run) for run in arms}
    keys = pick(root, decisions)
    examples = {}
    for run in arms:
        folder = root / run
        calibration = read(folder / "calibration.json")
        for c in rows(folder / "cases.jsonl"):
            key = c["key"]
            if key not in keys:
                continue
            if run == HARD:
                g = parse(c["workflow"])
                ref = Oracle(g)
                truth = c["truth"]
                examples[key] = {
                    "name": keys[key],
                    "truth": truth,
                    "facts": g.facts,
                    "prices": g.prices,
                    "arms": {},
                    "cnf": g.cnf,
                    "paths": [
                        {
                            "name": path,
                            "cost": ref.costs[path],
                            "guards": [x for e in edges for x in e.guard],
                            "valid": path in ref.valid[truth],
                            "feasible": path in ref.feasible[truth],
                        }
                        for path, edges in sorted(
                            ref.paths.items(), key=lambda t: (ref.costs[t[0]], t[0])
                        )
                    ],
                }
            sample = examples[key]
            require(
                tuple(f["id"] for f in c["workflow"]["facts"]) == sample["facts"]
                and c["truth"] == sample["truth"],
                "case mismatch",
            )
            sample["arms"][run] = {"text": c["texts"], "policies": decisions[run][key]}
        for t in rows(folder / "trajectories.jsonl.gz"):
            key = t["key"]
            if key not in keys:
                continue
            seed, scenario, p = t["system"].split("/")
            if seed != "11" or scenario != "base" or p not in ARMS:
                continue
            outcome = examples[key]["arms"][run]["policies"][p]
            cutoff = calibration[t["system"]]["thresholds"]["decision"]
            points = [
                {
                    "p": u["estimates"],
                    "add": [[v["fact"], v["price"]] for v in u["added"]],
                    "candidate": u["candidate"],
                    "margin": u["margin"],
                    "witness": u["witness"]["world"] if u["witness"] else None,
                }
                for u in t["points"]
            ]
            outcome.update(cutoff=cutoff, points=points)
            end = outcome["stop"] if outcome["stop"] is not None else len(points) - 1
            require(
                sum(a for u in points[: end + 1] for _, a in u["add"]) == outcome["price"],
                "trace cost",
            )
    return {k: examples[k] for k in keys}


def probe(root):
    """Illustrate the separately declared priority edit on the seed-11 failure."""
    folder = root / HARD
    key = read(folder / "metrics.json")["examples"]["bad"]
    c = next(c for c in rows(folder / "cases.jsonl") if c["key"] == key)
    j = next(i for i, f in enumerate(c["workflow"]["facts"]) if f["id"] == "snow")
    name = "snow"
    models = read(folder / "models.json")["11"]["readers"]
    texts, _ = edits(c["texts"][j], name, c["truth"][j])
    stored = next(r for r in rows(folder / "readings.jsonl") if r["key"] == key and r["seed"] == 11)
    results = []
    for text in texts:
        label, _, details = decode(text, name)
        values = {}
        for reader, params in models.items():
            vocab = {word: i for i, word in enumerate(params["vocabulary"])}
            values[reader] = predict(params, vocab, text)[0]
            if not results:
                require(values[reader] == stored["values"][reader][j], "bad example reading")
        results.append(
            {"text": text, "authority": details[2], "label": int(label), "values": values}
        )
    return results


def build(root, out):
    payload = {
        "panels": {run: panel(root / run) for run in LABELS},
        "display": DISPLAY,
        "probe": probe(root),
        "cases": examples(root),
    }
    page = Path(__file__).with_name("redesign.template.html").read_text()
    script = Path(__file__).with_name("redesign.js").read_text()
    safe = json.dumps(payload, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    with out.open("x", encoding="utf-8") as f:
        f.write(page.replace("SCRIPT_SLOT", script).replace("DATA_SLOT", safe))
    print(
        f"{out} contains {len(payload['panels'])} results and {len(payload['cases'])} matched examples"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("runs"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    build(args.root, args.out)

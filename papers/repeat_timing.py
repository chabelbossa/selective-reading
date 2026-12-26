"""One prespecified post hoc timing repeat. See TIMING_CHECK.md.

Run with a fresh --out and cached --model. Omit --model and use --verify
to reconstruct both statistical tables offline without rerunning inference.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from aletheia.calibration import bind
from aletheia.design import System
from aletheia.evidence import integrity, rows, save, sha, source, utc, writer
from aletheia.frozen import Encoder
from aletheia.generator import build, rng
from aletheia.learning import restore_rankers
from aletheia.measurement import live, potential, result
from aletheia.perception import channels
from aletheia.policies import Selector
from aletheia.readers import LocalReader
from aletheia.schema import decision, digest, dumps, read, require
from aletheia.solver import Space
from aletheia.statistics import interval, quantile

ARMS = ("pair", "entropy", "voi", "voi2", "margin", "read_all")
SYSTEMS = [System(11, "base", p) for p in ARMS]
NAMES = {s.key: s.policy for s in SYSTEMS}


def order_for(cfg, key):
    order = list(SYSTEMS)
    rng(cfg["root"], "encoder-timing-repeat", key).shuffle(order)
    return order


def sample_again(run, out, model, meta):
    cfg = meta["config"]
    recipe = meta["model_recipe"]
    encoder = Encoder(model, model, recipe["revision"])
    require(
        dumps(encoder.metadata | {"cheap": "unigram-nb"}) == dumps(recipe),
        "model fingerprint drift",
    )
    models = read(run / "models.json")
    readers = {"cheap": LocalReader(models["11"]["readers"]["cheap"]), "paid": encoder}
    rankers = restore_rankers(models["11"]["rankers"])
    channel = channels(models)[11]
    cases, _ = build(cfg, "encoder")
    tables = {r["key"]: r for r in rows(run / "readings.jsonl") if r["seed"] == 11}
    rules_raw = read(run / "calibration.json")
    rules = {s: bind(rules_raw[s.key], s.fingerprint(meta, models), "decision") for s in SYSTEMS}
    saved = {
        (r["key"], r["system"]): r
        for r in rows(run / "episodes.jsonl.gz")
        if r["split"] == "test" and r["system"] in NAMES and r["method"] == "decision"
    }
    warm = [c for c in cases if c.split == "validation"][:5]
    test = [c for c in cases if c.split == "test"]
    require(len(warm) == 5 and len(test) == 256 and len(saved) == 1536, "wrong study size")
    out.mkdir(parents=True)
    save(out / "start.json", {"id": meta["id"], "utc": utc(), "script": sha(Path(__file__))})
    with writer(out / "latency.jsonl") as timing:
        for c in warm + test:
            table = tables[c.key]
            traces = {
                s: potential(Selector(Space(c.graph), rankers, channel), s, cfg["root"], c, table)
                for s in SYSTEMS
            }
            for pos, s in enumerate(order_for(cfg, c.key)):
                sample, proof = live(
                    c, s, cfg["root"], rankers, readers, table, rules[s], traces[s], pos, channel
                )
                if c.split == "test":
                    record = saved.pop((c.key, s.key))
                    stop, y, obs = result(traces[s], rules[s])
                    require(
                        dumps(proof) == dumps(record["proof"])
                        and dumps(decision(y, "no-strict-exit")) == dumps(record["decision"])
                        and stop == record["stop"]
                        and len(obs) == record["reads"],
                        "repeat differs from saved episode",
                    )
                    timing.add(sample)
        require(not saved and timing.count == 1536, "incomplete timing repeat")


def summarize(path, cfg, keys, repeat):
    times = {name: {} for name in ARMS}
    for row in rows(path):
        if row["split"] != "test" or row["system"] not in NAMES or row["method"] != "decision":
            require(not repeat, "unexpected repeat arm")
            continue
        key = row["key"]
        target = times[NAMES[row["system"]]]
        ns = row["elapsed_ns"]
        require(
            row["mode"] == "live"
            and key not in target
            and ns >= sum(row["components"].values()) > 0,
            "invalid measurement",
        )
        if repeat:
            require(
                0 <= row["position"] < len(ARMS)
                and order_for(cfg, key)[row["position"]].key == row["system"],
                "order mismatch",
            )
        target[key] = ns
    result_table = {}
    batch = [times["read_all"][k] for k in keys]
    n = len(keys)
    for name, items in times.items():
        require(list(items) == keys, "missing, extra or misordered timing")
        values = list(items.values())
        random = rng(cfg["root"], "timing-bootstrap", n)
        differences, savings = [], []
        for _ in range(cfg["bootstrap"]):
            draw = random.choices(range(n), k=n)
            a = sum(map(values.__getitem__, draw))
            b = sum(map(batch.__getitem__, draw))
            differences.append((b - a) / n / 1e6)
            savings.append(1 - a / b)
        result_table[name] = {
            "n": n,
            "mean_ms": sum(values) / n / 1e6,
            "p50_ms": quantile(values, 0.5) / 1e6,
            "p95_ms": quantile(values, 0.95) / 1e6,
            "max_ms": max(values) / 1e6,
            "max_key": max(items, key=items.__getitem__),
            "saved_ms": (sum(batch) - sum(values)) / n / 1e6,
            "saved_ms_ci": interval(differences),
            "saving": 1 - sum(values) / sum(batch),
            "ci": interval(savings),
            "faster": sum(a < b for a, b in zip(values, batch, strict=True)),
        }
    return result_table


def process(run, out, model, verify):
    seal = integrity(run)
    meta = read(run / "manifest.json")
    cfg = meta["config"]
    require(
        meta["backend"] == "encoder"
        and cfg["profile"] == "hard-pilot"
        and meta["source_digest"] == digest(source())
        and cfg["bootstrap"] == 2000,
        "wrong study or checkout",
    )
    keys = [r["key"] for r in rows(run / "cases.jsonl") if r["split"] == "test"]
    require(len(set(keys)) == len(keys) == 256, "wrong test sample")
    if not verify:
        require(model is not None, "provide the local model directory")
        sample_again(run, out, model, meta)
    start = read(out / "start.json")
    require(start["id"] == seal["id"] and start["script"] == sha(Path(__file__)), "wrong repeat")
    original = summarize(run / "latency.jsonl", cfg, keys, False)
    reference = read(run / "timings.json")["paired"]["read_all"]
    require(all(original["pair"][k] == v for k, v in reference.items()), "wrong original pairing")
    repeat = summarize(out / "latency.jsonl", cfg, keys, True)
    record = {
        "id": seal["id"],
        "scope": "Post hoc CPU timing sensitivity only. Same 256 requests, reduced method set.",
        "started": start,
        "protocol": sha(Path(__file__).with_name("TIMING_CHECK.md")),
        "warmups": 30,
        "test_samples": 1536,
        "bootstrap": cfg["bootstrap"],
        "positive_means": "batch-all took longer",
        "raw_sha256": sha(out / "latency.jsonl"),
        "original": original,
        "repeat": repeat,
    }
    if verify:
        require(record == read(out / "summary.json"), "repeat summary drift")
    else:
        save(out / "summary.json", record)
    print(json.dumps(record, indent=2, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True, type=Path)
    parser.add_argument("--model", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    process(args.run, args.out, args.model, args.verify)

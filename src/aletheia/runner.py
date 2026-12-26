"""Single-process CPU experiments. Keep attempts, never overwrite a run directory."""

from __future__ import annotations

import sys
from pathlib import Path
from time import perf_counter_ns

from .audit import audit, probes, structure
from .evidence import begin, manifest, save, seal, utc, writer
from .exact_study import trials
from .generator import Case, build, config
from .noisy_study import Tables, study
from .perception import fit_channel, model_recipe, reading, train
from .schema import Row, require
from .statistics import aggregate, timings


def peak() -> int | None:
    if sys.platform not in ("linux", "darwin"):
        return None
    import resource

    return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) * (
        1024 if sys.platform == "linux" else 1
    )


def run(
    profile: str,
    backend: str,
    out: Path,
    model: Path | None = None,
    tokenizer: Path | None = None,
    revision: str | None = None,
) -> Row:
    cfg = config(profile)
    require(backend in ("simulated", "local", "encoder", "causal"), "unknown backend")
    require(cfg["lambda"] == 4, "lambda requires a new calibrated implementation")
    run_id = begin(out, cfg, backend)
    try:
        recipe = model_recipe(backend, model, tokenizer, revision)
        cases, stats = build(cfg, backend)
        meta = manifest(out, run_id, cfg, backend, recipe, cases, stats)
        start = perf_counter_ns()
        clock: Row = {}
        print(f"{run_id} | {stats['groups']} groups | fitting", file=sys.stderr, flush=True)
        models, readers = train(cases, meta, model, tokenizer, clock)
        t = perf_counter_ns()
        tables: Tables = {}
        with writer(out / "readings.jsonl") as raw, writer(out / "perception.jsonl") as costs:

            def record(c: Case) -> None:
                for seed, rs in readers.items():
                    row = reading(c, cfg["root"], seed, rs, costs.add)
                    raw.add(row)
                    tables[seed, c.key] = row

            validation = [c for c in cases if c.split == "validation"]
            for c in validation:
                record(c)
            if cfg.get("design") == 2:
                t_fit = perf_counter_ns()
                for seed in readers:
                    models[str(seed)]["channel"] = fit_channel(validation, tables, seed)
                clock["fit_channel_ns"] = perf_counter_ns() - t_fit
            save(out / "models.json", models)
            for c in cases:
                if c.split not in ("train", "validation"):
                    record(c)
        clock["potential_readings_ns"] = perf_counter_ns() - t
        t = perf_counter_ns()
        print(f"{run_id} | E1 all worlds and independent DP", file=sys.stderr, flush=True)
        with writer(out / "exact.jsonl.gz") as ex:
            for trial in trials(cases, cfg, models):
                ex.add(trial)
        clock["exact_ns"] = perf_counter_ns() - t
        print(
            f"{run_id} | calibrating and measuring matched N policies", file=sys.stderr, flush=True
        )
        counts = study(out, meta, cases, models, readers, tables, clock)
        print(
            f"{run_id} | {counts['online']} prefix matches | checking and summarizing",
            file=sys.stderr,
            flush=True,
        )
        checks = {
            "audit": audit(cfg),
            "structure": structure(cases),
            "probes": probes(cases),
            "noisy": counts,
        }
        save(out / "checks.json", checks)
        save(out / "metrics.json", aggregate(out, cases, cfg))
        save(out / "timings.json", timings(out, cases))
        clock.update(
            {
                "measured_run_ns": perf_counter_ns() - start,
                "peak_process_rss_bytes": peak(),
                "energy": None,
                "timeouts": 0,
                "concurrency": 1,
            }
        )
        save(out / "resources.json", clock)
        return seal(out, run_id)
    except BaseException as exc:
        save(
            out / "ERROR.json",
            {
                "id": run_id,
                "status": "incomplete",
                "utc": utc(),
                "error": type(exc).__name__,
                "message": str(exc).replace(str(Path.home()), "~")[:400],
            },
        )
        raise

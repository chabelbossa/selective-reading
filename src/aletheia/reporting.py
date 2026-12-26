"""Offline reports built from sealed, local evidence. No model calls."""

from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Any

from .evidence import integrity, save, write
from .plot import DISPLAY, cost_plot
from .schema import GRID, Row, dumps, read


def fmt(x: Any, percent: bool = False) -> str:
    if x is None:
        return "n/a"
    if isinstance(x, dict):
        return "inf"
    return f"{x:.2%}" if percent else f"{x:.3f}"


def pct(x: Any) -> str:
    return fmt(x, True)


def ci(bounds: list[float] | None, percent: bool = True) -> str:
    return "n/a" if bounds is None else f"[{fmt(bounds[0], percent)}, {fmt(bounds[1], percent)}]"


def cutoff(q: Any) -> str:
    return "inf" if isinstance(q, dict) else f"{q / GRID:.6f}"


def table(headers: list[str], body: list[list[Any]]) -> list[str]:
    def line(row: list[Any]) -> str:
        return "| " + " | ".join(map(str, row)) + " |"

    return [line(headers), line(["---"] + ["---:"] * (len(headers) - 1)), *map(line, body), ""]


def csv_table(path: Path, rows: list[Row]) -> None:
    buf = io.StringIO()
    keys = sorted({k for row in rows for k in row})
    writer = csv.DictWriter(buf, fieldnames=keys, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: dumps(v) if isinstance(v, (dict, list)) else v for k, v in row.items()})
    write(path, buf.getvalue())


def report(run: Path, out: Path) -> Row:
    stamp = integrity(run)
    meta = read(run / "manifest.json")
    cfg = meta["config"]
    checks = read(run / "checks.json")
    metrics = read(run / "metrics.json")
    latency = read(run / "timings.json")
    resources = read(run / "resources.json")
    calibration = read(run / "calibration.json")
    models = read(run / "models.json")
    out.mkdir(parents=True, exist_ok=False)
    seed = cfg["model_seeds"][0]
    base = f"{seed}/base"
    primary = base + "/pair"
    treatment = primary + "/decision"
    other = base + "/entropy/decision"
    batch = base + "/read_all/decision"
    backend = meta["backend"]
    tests = metrics["operating"]["test"]
    a, b = tests[treatment], tests[other]
    compare = metrics["comparisons"][base]
    exact = metrics["exact"]
    times = latency["test"]
    n = cfg["test"]
    write(out / "cost-coverage.svg", cost_plot(tests, backend, seed))
    lines = [
        f"# Selective reading | {backend} | {cfg['profile']}",
        "",
        f"Exploratory local evidence. Run @@{stamp['id']}@@, {meta['created_utc'][:10]} UTC. "
        f"The primary comparison uses seed {seed} and {n} held-out groups. Each request counts, including abstentions.",
        "",
        f"Pair separation spent **{a['total']['price']}** acquisition units and entropy spent **{b['total']['price']}**. "
        f"The estimated saving was **{pct(compare['saving'])}** with a paired 95% interval of {ci(compare['intervals']['saving'])}. "
        f"Pair answered {a['answers']} requests and got {a['bad']} wrong. Entropy answered {b['answers']} and got {b['bad']} wrong.",
        "",
        "![Paid price versus coverage for each policy](cost-coverage.svg)",
        "",
        "## Paired primary comparison",
        "",
        f"Graph-level percentile bootstrap with {cfg['bootstrap']:,} resamples. "
        "All intervals condition on the fitted readers, selector and calibration set. "
        "Positive savings favor pair. Differences in coverage and bad returns subtract entropy from pair.",
        "",
    ]
    lines += table(
        ["Measure", "Estimate", "95% interval", "Undefined draws"],
        [
            [
                title,
                fmt(compare[k], prop),
                ci(compare["intervals"][k], prop),
                compare["undefined"][k],
            ]
            for k, title, prop in (
                ("absolute", "Price saved per request", False),
                ("saving", "Price saved", True),
                ("read_absolute", "Reads saved per request", False),
                ("read_saving", "Reads saved", True),
                ("coverage_diff", "Coverage difference", True),
                ("bad_diff", "Marginal error difference", True),
            )
        ],
    )
    joint = compare["joint_selection_biased"]
    lines += [
        f"Pair cost less on {compare['cheaper']} and more on {compare['dearer']} of {n} requests. "
        f"Both methods answered {joint['n']}. "
        + (
            f"On that selection-biased subset the mean prices were {fmt(joint['pair']['price'])} and "
            f"{fmt(joint['entropy']['price'])}, respectively."
            if joint["n"]
            else "Joint costs are undefined."
        ),
        "",
        "## Operating points",
        "",
        "Wilson intervals describe individual rates. The rank argument concerns marginal bad returns across calibration and future episodes. "
        "It gives no guarantee for errors among answers, shifted groups or one fitted threshold.",
        "",
    ]
    primary_keys = [f"{base}/{p}/decision" for p in DISPLAY if f"{base}/{p}/decision" in tests]
    lines += table(
        [
            "Policy",
            "A / N",
            "F",
            "Coverage",
            "F / N",
            "F / A",
            "Correct / N",
            "Price",
            "Reads",
            "Paid calls",
        ],
        [
            [
                DISPLAY[k.split("/")[2]],
                f"{tests[k]['answers']}/{n}",
                tests[k]["bad"],
                *[
                    pct(tests[k][name])
                    for name in ("coverage", "marginal", "conditional", "correct")
                ],
                *[fmt(tests[k][name]) for name in ("price", "reads", "paid_calls")],
            ]
            for k in primary_keys
        ],
    )
    lines += table(
        [
            "Policy",
            "Coverage 95%",
            "Marginal 95%",
            "Conditional 95%",
            "Unavailable",
            "False no-plan",
            "Excess",
        ],
        [
            [
                DISPLAY[k.split("/")[2]],
                *[ci(tests[k][name + "_ci"]) for name in ("coverage", "marginal", "conditional")],
                *[
                    tests[k]["errors"].get(name, 0)
                    for name in ("UNAVAILABLE", "FALSE_NO_PLAN", "REGRET")
                ],
            ]
            for k in (treatment, other, batch, base + "/cheap/decision")
        ],
    )
    lines += [
        f"Forced-answer error at the cheap prefix was {pct(tests[base + '/cheap/decision']['forced_rate'])}. "
        f"After all paid readings it was {pct(tests[batch]['forced_rate'])}. "
        "The forced controls do not use a calibrated exit. The CSV retains regret histograms, invalid counts and full accounting.",
        "",
        "## Calibration and score controls",
        "",
        f"The primary cutoff is rank {calibration[primary]['rank']} of {cfg['calibration']} at nominal risk {cfg['alpha']}. "
        "Scores below are fractions of the integer grid. Strict exceedance is required. Each selector has its own trajectory maximum. "
        "The world and decision rules both compare the proposal margin to their respective cutoff. The confidence rule checks only a representative world.",
        "",
    ]
    lines += table(
        ["Selector", "Rule", "Cutoff", "Price", "Coverage", "F / N", "F / A"],
        [
            [
                p,
                m,
                cutoff(calibration[f"{base}/{p}"]["thresholds"][m]),
                fmt(r["price"]),
                pct(r["coverage"]),
                pct(r["marginal"]),
                pct(r["conditional"]),
            ]
            for p in ("pair", "entropy")
            for m in ("decision", "world", "confidence")
            for r in [tests[f"{base}/{p}/{m}"]]
        ],
    )
    ctrl = metrics["controls"][primary]
    cal_cost = metrics["calibration_cost"][primary]
    lines += [
        f"Against its own world rule, pair used fewer reads on {ctrl['earlier']} cases, more on {ctrl['later']} and returned {ctrl['extra_answers']} additional answers. "
        f"The full calibration trajectories for pair represent {cal_cost['reads']} paid items and {cal_cost['price']} acquisition units. "
        "Offline replay shares predictions. Deployment totals exclude training and calibration. Add the fixed calibration price divided by the intended deployment volume for amortized cost.",
        "",
        "## Exact experiment",
        "",
        f"Each graph receives equal weight after averaging over its valid worlds. The {n} test graphs contain {checks['structure']['worlds']} valid worlds. "
        f"The full E grid replayed {exact['counts']['decisions']:,} decisions across all settings. "
        f"Pair saved {pct(exact['paired']['saving'])} relative to entropy, with interval {ci(exact['paired']['intervals']['saving'])}.",
        "",
    ]
    lines += table(
        ["Selector", "Mean price", "Mean reads", "Excess price over DP"],
        [
            [DISPLAY[p], fmt(r["price"]), fmt(r["reads"]), fmt(r["regret"])]
            for p, r in exact["means"][base].items()
        ],
    )
    st = checks["structure"]
    lines += [
        f"The cheapest path in the union graph underestimated the joint minimum on {st['optimistic_union']} graphs. "
        f"{st['jointly_impossible_union_paths']} paths used individually possible edges that could never coexist. "
        f"{st['no_plan_truth']} sampled assignments had no plan, {st['mixed']} graphs had mixed reachability and "
        f"{st['tied_truth']} sampled assignments had ties. The pairwise region baseline omits higher-order overlaps.",
        "",
        "## Training and perception",
        "",
    ]
    if backend == "simulated":
        lines += [
            "Artificial errors only. Cheap and paid flip probabilities are 0.20 and 0.08. "
            "The correlated stratum adds a shared 0.15 flip event. Timing here measures retrieval and planner work only.",
            "",
        ]
    elif backend == "local":
        lines += [
            "Local CPU models trained on synthetic notices. Cheap uses unigram naive Bayes. "
            "The paid model is a 24-unit tanh network on counts through trigrams. Bigram logistic regression is a separate paid control. "
            + (
                "Temperature and the response model use validation labels. "
                if cfg.get("design") == 2
                else "Only temperature uses validation labels. "
            )
            + "There is no generative LLM in this measurement.",
            "",
        ]
    elif backend == "encoder":
        lines += [
            f"Frozen Snowflake Arctic Embed XS, revision @@{meta['model_recipe']['revision']}@@. "
            "The paid estimate compares normalized CLS embeddings to two fixed status sentences. "
            "The cheap classifier is locally trained. Repeated seeds share the same frozen weights. This is an embedding experiment.",
            "",
        ]
    else:
        lines += [
            "Frozen local CPU causal model. Scores sum all conditional label-token log probabilities. Check the manifest for the exact revision and padding.",
            "",
        ]
    lines += table(
        ["Seed", "Reader", "Items", "Accuracy", "Brier", "ECE", "Fixes", "Breaks", "ms / batch"],
        [
            [
                s,
                name,
                v["n"],
                pct(v["accuracy"]),
                fmt(v["brier"]),
                fmt(v["ece"]),
                v["fixes"] if v["fixes"] is not None else "n/a",
                v["breaks"] if v["breaks"] is not None else "n/a",
                fmt(latency["readers"].get(f"{s}/{name}", {}).get("ms_per_call")),
            ]
            for s, data in metrics["readers"].items()
            for name, v in data.items()
        ],
    )
    model = models[str(seed)]
    lines += [
        f"Acquisition training used {model['examples']['states']:,} E states and {model['examples']['actions']:,} actions. "
        f"{model['examples']['optimal_ties']:,} states had multiple optimal actions. The linear scorer has "
        f"{model['rankers']['linear']['fit']['parameters']} parameters and the MLP has {model['rankers']['mlp']['fit']['parameters']}. "
        "Applying these rankers to N is a transfer test. Reader calibration uses ten equal-width probability bins. "
        "Fixes and breaks compare every potential paid label to the cheap label, with a positive prediction at 0.5.",
        "",
        "## Seed and sensitivity checks",
        "",
        "The same groups recur across seeds and variants. Each changed pipeline gets a fresh calibration. Epsilon is in execution credits.",
        "",
    ]
    lines += table(
        [
            "Seed / variant",
            "Saving",
            "95% interval",
            "Reads saved",
            "Pair coverage",
            "Pair F / N",
            "Entropy coverage",
            "Entropy F / N",
        ],
        [
            [
                k,
                pct(v["saving"]),
                ci(v["intervals"]["saving"]),
                pct(v["read_saving"]),
                *[
                    pct(tests[f"{k}/{p}/decision"][f])
                    for p in ("pair", "entropy")
                    for f in ("coverage", "marginal")
                ],
            ]
            for k, v in metrics["comparisons"].items()
        ],
    )
    if cfg.get("design") == 2:
        lines += additional_lines(meta, metrics, calibration, base)
    lines += runtime_lines(backend, primary_keys, times, resources, latency)
    lines += [
        "## Planning targets",
        "",
        "These descriptive checks do not establish noninferiority. Eligibility here uses observed coverage at least 90% and marginal error at most 5%. Timing comparisons use the base decision controls.",
        "",
    ]
    results = [
        ["At least 30% fewer paid items", pct(compare["read_saving"])],
        ["At least 90% coverage", pct(a["coverage"])],
        ["Coverage difference at least -2 points", pct(compare["coverage_diff"])],
        ["At most 5% marginal error", pct(a["marginal"])],
        ["Marginal difference at most +1 point", pct(compare["bad_diff"])],
    ]
    eligible = [
        k
        for k in primary_keys
        if k != treatment and tests[k]["coverage"] >= 0.9 and tests[k]["marginal"] <= 0.05
    ]
    if eligible and backend != "simulated":
        fastest = min(eligible, key=lambda k: times[k]["mean_ms"])
        results.append(
            [
                f"At least 20% faster than {DISPLAY[fastest.split('/')[2]]}",
                pct(1 - times[treatment]["mean_ms"] / times[fastest]["mean_ms"]),
            ]
        )
    else:
        results.append(["At least 20% faster", "No eligible live baseline"])
    lines += table(["Target", "Observed"], results)
    lines += ["## Cases for inspection", ""]
    short_backend = "sim" if backend == "simulated" else backend
    for reason, key in metrics["examples"].items():
        if key:
            lines += [
                f"- Replay {reason.replace('_', ' ')} with @@python -m aletheia replay --run runs/{cfg['profile']}-{short_backend} --case {key}@@."
            ]
    lines += [
        "",
        "Replace the example run directory with the actual directory used. Examples minimize fact count, then world, vertex and edge counts within the primary test cases. Missing example categories had no match. The separate two-fact tied example is available through @@demo --fixture overlap@@.",
        "",
    ]
    lines += stress_lines(metrics, checks, base)
    lines += [
        "## Provenance and limits",
        "",
        f"Generated groups total {meta['generation']['groups']}. Counts by split are @@{dumps(meta['generation']['counts'])}@@. "
        f"Generator rejections are @@{dumps(meta['generation']['rejections'])}@@. "
        f"Training, validation, calibration and test use {cfg['train']}, {cfg['validation']}, {cfg['calibration']} and {cfg['test']} groups respectively.",
        "",
        f"The bounded audit compared {checks['audit']['reference']['graphs']} additional graphs and rejected "
        f"{checks['audit']['reference']['mutations_rejected']:,} altered proofs. "
        f"Across mixed settings, {checks['noisy']['online']:,} online prefixes matched replay. "
        "An internally valid proof can omit the real world. The stopping guarantee assumes exchangeability and a frozen pipeline. "
        "The generator and short notices limit external validity. No energy counter, GPU benchmark or external replication is available.",
        "",
        "The pilots use overlapping decision regions, established in [Javdani et al.](https://proceedings.mlr.press/v33/javdani14.html), "
        "and an episode maximum related to [selection-safe early exits](https://arxiv.org/abs/2610.20773). "
        "The pair-cut and path-first selectors are simplified controls. No priority or approximation claim is made.",
        "",
        f"Source @@{meta['source_digest']}@@. Semantic digest @@{stamp['semantic']}@@. "
        f"Bundle index @@{stamp['index_sha256']}@@. Use the separate verify command for a full semantic replay. "
        "The report checks file integrity before reading stored summaries.",
        "",
        "[All operating points](operating.csv) · [Exact settings](exact.csv) · [Challenges](challenges.csv) · "
        "[Timing components](latency.csv) · [Thresholds](thresholds.csv) · [Summary](summary.json)",
        "",
    ]
    write(out / "index.md", "\n".join(lines).replace("@@", chr(96)))
    csv_table(
        out / "operating.csv",
        [
            {"split": k, "system": name, **row}
            for k, items in metrics["operating"].items()
            for name, row in items.items()
        ],
    )
    csv_table(
        out / "exact.csv",
        [
            {"setting": k, "policy": name, **row}
            for k, items in exact["means"].items()
            for name, row in items.items()
        ],
    )
    csv_table(
        out / "challenges.csv",
        [
            {"stratum": k, "system": name, **row}
            for k, items in metrics["challenges"].items()
            for name, row in items.items()
        ],
    )
    csv_table(
        out / "latency.csv",
        [{"system": k, **row, **row["component_ms"]} for k, row in times.items()],
    )
    csv_table(
        out / "thresholds.csv",
        [
            {
                "system": k,
                "rank": v["rank"],
                "n": v["n"],
                **v["thresholds"],
                **metrics["calibration_cost"][k],
            }
            for k, v in calibration.items()
        ],
    )
    save(
        out / "summary.json",
        {
            **(
                {
                    "alternatives": metrics["alternatives"],
                    "exact_alternatives": exact["alternatives"],
                    "language": metrics["language"],
                    "generation": meta["generation"],
                }
                if cfg.get("design") == 2
                else {}
            ),
            "stamp": stamp,
            "checks": checks,
            "comparison": metrics["comparisons"],
            "control": metrics["controls"],
            "examples": metrics["examples"],
            "readers": metrics["readers"],
            "resources": resources,
            "reader_times": latency["readers"],
            "paired_timings": latency["paired"],
            "paid_batch_sizes": latency["paid_batch_sizes"],
            "device": meta["environment"],
        },
    )
    return {"id": stamp["id"], "report": str(out / "index.md")}


def runtime_lines(
    backend: str, keys: list[str], times: Row, resources: Row, latency: Row
) -> list[str]:
    lines = [
        "## Single-request timing",
        "",
        "Randomized blocks use warmed readers, a fresh solver and no prediction cache in live runs. "
        "Means include initial perception, paid batches, scheduling, graph work, proof production and checking for answers, and output encoding. "
        "P95 is withheld below 100 samples, P99 below 1,000. Component columns show mean milliseconds. "
        "Simulated lookup has no model latency interpretation.",
        "",
    ]
    lines += table(
        [
            "Policy",
            "Mean ms",
            "P50",
            "P95",
            "Cheap",
            "Paid",
            "Propose",
            "Schedule",
            "Check",
            "Requests/s",
        ],
        [
            [
                DISPLAY[k.split("/")[2]],
                fmt(t["mean_ms"]),
                fmt(t["p50_ms"]),
                fmt(t["p95_ms"]),
                *[
                    fmt(t["component_ms"][a + "_ns"])
                    for a in ("cheap", "paid", "proposal", "scheduling", "check")
                ],
                fmt(t["per_second"]),
            ]
            for k in keys
            for t in [times[k]]
        ],
    )
    if backend != "simulated":
        ratio = (
            times[keys[0]]["mean_ms"]
            / times[next(k for k in keys if k.endswith("read_all/decision"))]["mean_ms"]
        )
        lines += [
            f"Pair took {ratio:.2f} times the mean full-batch latency. "
            "Different coverage and reliability can make a timing comparison unsuitable for deployment.",
            "",
        ]
        lines += table(
            ["Pair versus", "Mean time saved", "Paired 95% interval", "Faster blocks"],
            [
                [DISPLAY[k], pct(v["saving"]), ci(v["ci"]), v["faster"]]
                for k, v in latency["paired"].items()
            ],
        )
        lines += [
            "Intervals resample randomized blocks. They exclude changes in device, workload and training. The measured per-invocation means below group real paid calls by batch size in the primary base decision runs.",
            "",
        ]
        lines += table(
            ["Paid items per call", "Invocations", "Mean ms"],
            [[k, v["calls"], fmt(v["mean_ms"])] for k, v in latency["paid_batch_sizes"].items()],
        )
    mem = resources["peak_process_rss_bytes"]
    lines += [
        f"Peak process RSS for the whole run was {fmt(mem / 2**20 if mem else None)} MiB. "
        "This includes training and analysis. Energy is unavailable. "
        "Setup and training times are separate in the summary. Timing covers one CPU process at concurrency one.",
        "",
    ]
    return lines


def stress_lines(metrics: Row, checks: Row, base: str) -> list[str]:
    policies = (
        ("pair", "entropy", "voi", "voi2", "margin")
        if "alternatives" in metrics
        else ("pair", "entropy")
    )
    lines = [
        "## Challenge and leakage audit",
        "",
        "These out-of-distribution rows carry no transferred risk guarantee. Paired success requires two correct answers. "
        "A wrong relation means no decision change when required or an unexpected change under renaming, among jointly answered pairs.",
        "",
    ]
    lines += table(
        ["Stratum", "Policy", "N", "Price", "Coverage", "F / N", "F / A"],
        [
            [
                split,
                p,
                v["n"],
                fmt(v["price"]),
                pct(v["coverage"]),
                pct(v["marginal"]),
                pct(v["conditional"]),
            ]
            for split, items in metrics["operating"].items()
            if split != "test"
            for p in policies
            for v in [items[f"{base}/{p}/decision"]]
        ],
    )
    lines += table(
        ["Pairs", "Policy", "Groups", "Both answered", "Both correct", "Wrong relation / both"],
        [
            [
                split,
                p,
                v["groups"],
                pct(v["both_rate"]),
                pct(v["success_rate"]),
                pct(v["wrong_relation_given_both"]),
            ]
            for split, items in metrics["challenges"].items()
            for p in policies
            for v in [items[f"{base}/{p}/decision"]]
        ],
    )
    lines += [
        "The following add-one count probes train on training groups only. Each cell is test accuracy. "
        "Word counts may convey genuine label information. A low score does not rule out other shortcuts.",
        "",
    ]
    probes = checks["probes"]
    lines += table(
        ["Probe", "Fact bit", "Reachable"],
        [
            [name, *[pct(probes[task]["accuracy"][name]) for task in ("bit", "reachable")]]
            for name in probes["bit"]["accuracy"]
        ]
        + [
            [title, *[pct(probes[task][k]) for task in ("bit", "reachable")]]
            for title, k in (
                ("Prevalence", "prevalence"),
                ("Train majority", "train_majority_accuracy"),
            )
        ],
    )
    return lines


def additional_lines(meta: Row, metrics: Row, calibration: Row, base: str) -> list[str]:
    lines = [
        "## Additional acquisition comparisons",
        "",
        "All methods see the same current estimates. Value uses the largest posterior mass covered "
        "by one valid decision. Two-step value prices an optional second query in each outcome. "
        "Expected margin simulates replacement of an estimate. Each uses a paid response model fitted "
        "on validation groups alone. Thresholds affect only stopping.",
        "",
        "Savings are relative to the named alternative. Coverage and error differences subtract that "
        "alternative from pair. These comparisons are exploratory, with no multiplicity adjustment.",
        "",
    ]
    lines += table(
        [
            "Seed / selector",
            "Its cutoff",
            "Pair saving",
            "95% interval",
            "Coverage Δ",
            "Bad / N Δ",
            "Pair dearer",
        ],
        [
            [
                k,
                cutoff(calibration[k]["thresholds"]["decision"]),
                pct(v["saving"]),
                ci(v["intervals"]["saving"]),
                pct(v["coverage_diff"]),
                pct(v["bad_diff"]),
                v["dearer"],
            ]
            for k, v in metrics["alternatives"].items()
        ],
    )
    lines += ["## Language checks", ""]
    lang = meta["config"]["language"]
    if lang == "bridge":
        lines += ["This control uses the original notice generator on the fresh sample.", ""]
    else:
        info = meta["generation"]["wording"]
        overlap = info["pairwise"]
        explanation = (
            "Training layouts recur by design in the familiar control."
            if lang == "familiar"
            else "The training, validation and pooled evaluation sentence banks are disjoint after masking. "
            "Calibration and test share a sentence inventory and use distinct combinations."
        )
        lines += [
            explanation + " The lexical challenge has separate status words and sentence frames. "
            "The checks mask sources, names, nouns, polarity and local time labels.",
            "",
        ]
        lines += table(
            ["Splits", "Shared notices", "Shared layouts"],
            [
                [key, vals["verbatim"], vals["masked"]]
                for key, vals in overlap.items()
                if set(key.split("/")) <= {"train", "validation", "calibration", "test"}
            ],
        )
    lines += [
        f"Accuracy is per notice for seed {base.split('/')[0]}. Fixes and breaks compare the paid estimate with the initial one.",
        "",
    ]
    lines += table(
        ["Stratum", "Items", "Cheap accuracy", "Paid accuracy", "Fixes", "Breaks"],
        [
            [
                k,
                v["paid"]["n"],
                pct(v["cheap"]["accuracy"]),
                pct(v["paid"]["accuracy"]),
                v["paid"]["fixes"],
                v["paid"]["breaks"],
            ]
            for k, v in metrics["language"].items()
        ],
    )
    lines += [
        "## Exact price on the separate mesh challenge",
        "",
        "These six-fact graphs have 27 candidate routes each before guards. Their averages are separate from the primary test.",
        "",
    ]
    means = metrics["exact"]["means"]
    lines += table(
        ["Selector", "Primary price", "Mesh price", "Mesh excess over DP"],
        [
            [DISPLAY[k], fmt(means[base][k]["price"]), fmt(v["price"]), fmt(v["regret"])]
            for k, v in means[base.replace("/base", "/mesh")].items()
        ],
    )
    return lines

"""Cross-check the public tables and examples without downloading any models."""

import argparse
import csv
import json
from pathlib import Path

from build_example import CHECKS, DOCS, MAIN, explorer, render

from aletheia.evidence import integrity, sha, source
from aletheia.schema import digest, read, require

REPORTS = Path("reports")
PILOTS = (
    "pilot-local",
    "pilot-sim",
    "pilot-encoder",
    "hard-pilot-sim",
    "hard-pilot-encoder",
    "bridge-pilot-local",
    "familiar-pilot-local",
    MAIN,
)
HISTORICAL_SOURCE = "3f831a48610171c2a73ebeaa720015ca053d35534d43d9e6dcf805815651a0b1"
STUDY_SOURCE = "b6d84c0f66697607bc6b0b46614cd2a350b3e0a17cc07bde19f8604812875c75"


def inventory() -> dict:
    comparison = read(REPORTS / "replay-compatibility.json")
    require(
        digest(source()) == comparison["release"]["source"], "study source differs from the release"
    )
    paths = [
        path
        for folder in (DOCS, CHECKS, *(REPORTS / run for run in PILOTS))
        for path in folder.iterdir()
        if path.is_file() and path.name != ".DS_Store"
    ]
    paths.extend(
        [
            REPORTS / "redesign/index.md",
            REPORTS / "replay-compatibility.json",
            REPORTS / "outcomes.json",
        ]
    )
    runs = {}
    for name in PILOTS:
        stamp = read(REPORTS / name / "summary.json")["stamp"]
        require(stamp["status"] == "complete" and stamp["exceptions"] == 0, f"{name} incomplete")
        runs[name] = {
            "id": stamp["id"],
            "semantic": stamp["semantic"],
            "source": HISTORICAL_SOURCE if name.startswith("pilot-") else STUDY_SOURCE,
        }
    require(comparison["pilot"] == runs[MAIN], "release comparison used another pilot")
    return {
        "release": comparison["release"],
        "runs": runs,
        "sha256": {str(p): sha(p) for p in sorted(paths)},
    }


def table(path: Path) -> dict:
    with path.open(encoding="utf-8", newline="") as stream:
        rows = [r for r in csv.DictReader(stream) if r.get("split", "test") == "test"]
    result = {row["system"]: row for row in rows}
    require(len(result) == len(rows), f"duplicate system in {path}")
    return result


def check_panel(name: str, panel: dict) -> int:
    folder = REPORTS / name
    summary = read(folder / "summary.json")
    require(panel["id"] == summary["stamp"]["id"], f"{name} run ID mismatch")
    op, latency = table(folder / "operating.csv"), table(folder / "latency.csv")
    require(set(panel["seeds"]) == {"11", "23", "47"}, f"{name} missing seed")
    count = 0
    for seed, system in panel["seeds"].items():
        base = f"{seed}/base"
        readers = summary["readers"][seed]
        require(system["reader_errors"] == readers["paid"]["errors"], "reader errors mismatch")
        require(
            system["reader"] == {k: v["accuracy"] for k, v in readers.items()}, "reader mismatch"
        )
        names = {
            key.split("/")[2]
            for key in op
            if key.startswith(base + "/") and key.endswith("/decision")
        }
        require(names == set(system["policies"]), f"{name} policy list mismatch")
        for method, record in system["policies"].items():
            key = f"{base}/{method}/decision"
            row = op[key]
            n = int(row["n"])
            answers, bad = int(row["answers"]), int(row["bad"])
            totals = json.loads(row["total"])
            calculated = {
                "answers": answers,
                "bad": bad,
                "coverage": answers / n,
                "marginal": bad / n,
                "conditional": (bad / answers if answers else None),
                "price": totals["price"] / n,
                "price_sum": totals["price"],
                "reads": totals["reads"] / n,
                "paid_calls": totals["paid_calls"] / n,
                "time": float(latency[key]["mean_ms"]),
            }
            require(
                n == panel["n"] == int(latency[key]["n"]) and calculated == record,
                f"explorer mismatch in {name} {key}",
            )
            count += 1
        for method, comparison in system["comparisons"].items():
            contrast = (
                summary["comparison"][base]
                if method == "entropy"
                else summary["alternatives"][f"{base}/{method}"]
            )
            pair = system["policies"]["pair"]
            other = system["policies"][method]
            expected = {
                "saving": (other["price_sum"] - pair["price_sum"]) / other["price_sum"],
                "interval": contrast["intervals"]["saving"],
                "coverage": pair["coverage"] - other["coverage"],
                "error": pair["marginal"] - other["marginal"],
            }
            require(
                comparison == expected and contrast["saving"] == expected["saving"],
                f"comparison mismatch in {name} {base} {method}",
            )
    return count


def check_traces(data: dict) -> int:
    count = 0
    for key, case in data["cases"].items():
        prices = dict(zip(case["facts"], case["prices"], strict=True))
        for arm in case["arms"].values():
            for policy, trace in arm["policies"].items():
                points = trace["points"]
                eligible = len(points) - 1 if policy == "read_all" else 0
                stop = next(
                    (
                        i
                        for i, p in enumerate(points)
                        if i >= eligible
                        and trace["cutoff"] is not None
                        and p["margin"] > trace["cutoff"]
                    ),
                    None,
                )
                charged = points if stop is None else points[: stop + 1]
                added = [k for p in charged for k, price in p["add"] if prices[k] == price]
                require(
                    len(set(added))
                    == len(added)
                    == trace["reads"]
                    == sum(len(p["add"]) for p in charged)
                    and sum(prices[k] for k in added) == trace["price"],
                    f"{key} bad charge",
                )
                require(
                    trace["stop"] == stop
                    and (
                        trace["decision"]["kind"] == "ABSTAIN"
                        if stop is None
                        else trace["decision"] == points[stop]["candidate"]
                    ),
                    f"{key} bad stopping point",
                )
                count += 1
    require(count == 90, "expected five examples with three arms and six policies each")
    original, reversed_priority, renamed = data["probe"]
    require(
        [r["label"] for r in data["probe"]] == [1, 0, 1]
        and [r["authority"] for r in data["probe"]] == ["list", "memo", "memo"]
        and [r["values"]["paid"] for r in (original, reversed_priority, renamed)]
        == [119969, 153136, 226780],
        "unexpected diagnostic",
    )
    require(
        any(original["text"] in v["arms"][MAIN]["text"] for v in data["cases"].values()),
        "example not found in pilot",
    )
    return count


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    extra = parser.add_mutually_exclusive_group()
    extra.add_argument(
        "--run", type=Path, help="also require a byte match on all 12 primary outputs"
    )
    extra.add_argument(
        "--print-manifest", action="store_true", help="print inventory instead of comparing it"
    )
    args = parser.parse_args()
    index = inventory()
    data = explorer()
    require(set(data["panels"]) == set(PILOTS) - {"pilot-encoder", "pilot-sim"}, "missing panel")
    count = sum(check_panel(name, panel) for name, panel in data["panels"].items())
    traces = check_traces(data)
    require(
        (DOCS / "observations.js").read_text(encoding="utf-8") == render(data), "example data drift"
    )
    if args.print_manifest:
        print(json.dumps(index, sort_keys=True, indent=2))
        return
    recorded = read(REPORTS / "manifest.json")
    require(
        recorded["runs"] == index["runs"] and recorded["release"] == index["release"],
        "pilot IDs or digests changed",
    )
    for key in sorted(recorded["sha256"].keys() | index["sha256"].keys()):
        require(recorded["sha256"].get(key) == index["sha256"].get(key), f"file changed: {key}")
    print(
        f"{len(PILOTS)} reports, {len(index['sha256'])} files, {count} operating points, {traces} traces verified"
    )
    if args.run:
        fresh = integrity(args.run)
        require(
            read(args.run / "manifest.json")["source_digest"] == recorded["release"]["source"],
            "fresh source differs",
        )
        require(
            fresh["semantic"] == recorded["release"]["semantic"],
            "fresh semantic digest differs. Compare verified outcomes separately with scripts/compare_outcomes.py",
        )
        print(
            f"{fresh['id']} matches the release replay of the primary run on deterministic outputs"
        )


if __name__ == "__main__":
    main()

"""Verify a fresh primary pilot, then compare its outputs independently of fitted weights."""

import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path

from aletheia.calibration import calibrate
from aletheia.evidence import SEMANTIC, integrity, rows, sha
from aletheia.schema import Row, digest, dumps, read, require
from aletheia.verification import verify

REFERENCE = Path("reports/outcomes.json")


def calibration_outputs(records: Row) -> tuple[Row, dict[str, str]]:
    """Keep the scores, rule and data. Omit only model IDs and their derived hashes."""
    outputs = {}
    links = {}
    for key, record in records.items():
        expected = calibrate(record["pipeline"], record["scores"], record["alpha"])
        require(dumps(record) == dumps(expected), f"invalid calibration for {key}")
        links[key] = expected.pop("digest")
        expected.pop("fingerprint")
        expected["pipeline"].pop("model")
        outputs[key] = expected
    return outputs, links


def episode_digest(path: Path, links: dict[str, str]) -> str:
    """Validate every proof reference before replacing it with its system key."""
    result = hashlib.sha256()
    for entry in rows(path):
        if entry["proof"] is not None:
            key = entry["system"]
            rule = entry["proof"]["rule"]
            require(rule["calibration"] == links[key], f"incorrect calibration link for {key}")
            rule["calibration"] = key
        result.update((dumps(entry) + "\n").encode())
    return result.hexdigest()


def outcomes(run: Path) -> dict[str, str]:
    """Use after full verification. Compare decompressed streams, including their order."""
    calibration, links = calibration_outputs(read(run / "calibration.json"))
    result = {"calibration.json": digest(calibration)}
    for name in SEMANTIC:
        path = run / name
        if name in ("models.json", "calibration.json"):
            continue
        if name in ("episodes.jsonl.gz", "failures.jsonl"):
            result[name] = episode_digest(path, links)
        elif name.endswith(".gz"):
            with gzip.open(path, "rb") as stream:
                result[name] = hashlib.file_digest(stream, "sha256").hexdigest()
        else:
            result[name] = sha(path)
    return result


def compare(expected: Row, actual: Row) -> None:
    changed = sorted(
        k
        for k in expected.keys() | actual.keys()
        if k not in expected or k not in actual or expected[k] != actual[k]
    )
    require(not changed, "output differences in " + ", ".join(changed))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="a completed hard-pilot run using the local readers")
    parser.add_argument(
        "--print-reference",
        action="store_true",
        help="print reference hashes only for an exact reproduction of the recorded release",
    )
    args = parser.parse_args()
    manifest = read(Path("reports/manifest.json"))
    release = manifest["release"]
    meta = read(args.run / "manifest.json")
    require(
        meta["source_digest"] == release["source"]
        and meta["backend"] == "local"
        and meta["config"]["profile"] == "hard-pilot",
        "expected the released source, hard-pilot profile and local readers",
    )
    if not args.print_reference:
        require(
            sha(REFERENCE) == manifest["sha256"][REFERENCE.as_posix()], "changed outcome reference"
        )
        reference = read(REFERENCE)
        require(reference["release"] == release, "reference belongs to a different release")
    result = verify(args.run)
    require(result["verified"] and result["source_matches_checkout"], "verify the release checkout")
    same_bytes = result["semantic"] == release["semantic"]
    current = outcomes(args.run)
    require(integrity(args.run)["semantic"] == result["semantic"], "run changed during comparison")
    if args.print_reference:
        require(same_bytes, "an exact reproduction is required to print the reference")
        print(json.dumps({"release": release, "outputs": current}, sort_keys=True, indent=2))
        return
    compare(reference["outputs"], current)
    print(json.dumps({"verification": result, "outcomes_match": True, "same_12_files": same_bytes}))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, EOFError) as exc:
        print(f"Comparison failed. {exc}", file=sys.stderr)
        raise SystemExit(2) from exc

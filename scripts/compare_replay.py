"""Compare two already verified runs across the release's replay validation fix.

The calibration pipeline contains the exact source digest. Check each binding
before comparing records. Never update a run or replace its semantic digest.
"""

import argparse
import json
from itertools import zip_longest
from pathlib import Path

from aletheia.calibration import calibrate
from aletheia.evidence import SEMANTIC, integrity, rows
from aletheia.schema import dumps, read, require


def compare(before: Path, after: Path) -> dict:
    sources = []
    indexes = []
    result = {}
    for name, path in [("pilot", before), ("release", after)]:
        stamp = integrity(path)
        sources.append({r["file"]: r["text"] for r in rows(path / "source.jsonl.gz")})
        indexes.append(read(path / "index.json"))
        result[name] = {
            "id": stamp["id"],
            "semantic": stamp["semantic"],
            "source": read(path / "manifest.json")["source_digest"],
        }
    require(sources[0].keys() == sources[1].keys(), "unexpected study file list")
    changed = sorted(k for k in sources[0] if sources[0][k] != sources[1][k])
    require(
        changed
        == ["src/aletheia/replay.py", "src/aletheia/verification.py", "tests/test_evidence.py"],
        "unexpected source changes",
    )
    identical = [key for key in SEMANTIC if indexes[0][key] == indexes[1][key]]
    require(
        set(SEMANTIC) - set(identical)
        == {"calibration.json", "episodes.jsonl.gz", "failures.jsonl"},
        "unexpected deterministic differences",
    )

    left, right = (read(path / "calibration.json") for path in (before, after))
    require(left.keys() == right.keys(), "different systems")
    for key, old in left.items():
        require(old["pipeline"]["source"] == result["pilot"]["source"], "wrong pilot source")
        require(
            dumps(old) == dumps(calibrate(old["pipeline"], old["scores"], old["alpha"])),
            "bad original calibration",
        )
        pipeline = {**old["pipeline"], "source": result["release"]["source"]}
        require(
            dumps(right[key]) == dumps(calibrate(pipeline, old["scores"], old["alpha"])),
            f"calibration changed for {key}",
        )

    counts = {}
    for name in ("episodes.jsonl.gz", "failures.jsonl"):
        n = 0
        for a, b in zip_longest(rows(before / name), rows(after / name)):
            require(a is not None and b is not None, f"length mismatch in {name}")
            if a["proof"] is not None:
                # Replace only the verified calibration reference in an in-memory copy.
                key = a["system"]
                rule = a["proof"]["rule"]
                require(rule["calibration"] == left[key]["digest"], "wrong calibration link")
                rule["calibration"] = right[key]["digest"]
            require(dumps(a) == dumps(b), f"changed {name} record {n + 1}")
            n += 1
        counts[name] = n
    return {
        **result,
        "changed_source_files": changed,
        "byte_identical": identical,
        "calibration_systems": len(left),
        "matched_except_calibration_reference": counts,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot", type=Path)
    parser.add_argument("release", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.pilot, args.release), indent=2, sort_keys=True))

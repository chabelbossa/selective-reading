import json
import os
import shutil
import subprocess
import sys
from xml.etree import ElementTree

import pytest

from aletheia.audit import overlap
from aletheia.calibration import calibrate
from aletheia.evidence import integrity, sha
from aletheia.generator import build, config
from aletheia.readers import simulate
from aletheia.replay import replay_case, show
from aletheia.reporting import report
from aletheia.runner import run
from aletheia.schema import InvalidInput, read
from aletheia.statistics import paired, wilson
from aletheia.verification import verify


@pytest.fixture(scope="module")
def local(tmp_path_factory):
    out = tmp_path_factory.mktemp("pilot") / "small"
    run("smoke", "local", out)
    return out


def test_full_offline_and_paired_aggregate(local):
    cmd = [sys.executable, "-S", "-m", "aletheia", "verify", "--run", str(local)]
    env = dict(os.environ, PYTHONPATH="src")
    result = subprocess.run(cmd, env=env, capture_output=True, text=True, check=True)
    r = json.loads(result.stdout)
    assert r["verified"] and r["source_matches_checkout"] and r["n"] == 12
    assert r["noisy"]["proofs"] + r["noisy"]["abstain"] == r["noisy"]["online"]
    assert r["exact"]["decisions"] > 0
    assert len(r["primary_totals"]) == 2


def test_report_and_replay(local, tmp_path):
    for name in ("a", "b"):
        report(local, tmp_path / name)
        ElementTree.parse(tmp_path / name / "cost-coverage.svg")
    one, two = tmp_path / "a", tmp_path / "b"
    assert {p.name: sha(p) for p in one.iterdir()} == {p.name: sha(p) for p in two.iterdir()}
    cases = read(local / "metrics.json")["examples"]
    for k, v in cases.items():
        if v:
            case = replay_case(local, k, "11/base/pair", "decision")
            assert "Return" in show(case) and case["key"] == v
    with pytest.raises(ValueError):
        replay_case(local, "unknown", "11/base/pair", "decision")


def test_corruption_and_overwrite(local, tmp_path):
    snapshot = integrity(local)
    with pytest.raises(FileExistsError):
        run("smoke", "local", local)
    assert integrity(local) == snapshot
    copy = tmp_path / "broken"
    shutil.copytree(local, copy)
    with (copy / "failures.jsonl").open("a") as f:
        f.write("{}\n")
    with pytest.raises(InvalidInput, match="digest mismatch"):
        verify(copy)
    with pytest.raises(InvalidInput):
        report(copy, tmp_path / "bad-report")


def test_incomplete_attempt(tmp_path):
    out = tmp_path / "incomplete"
    with pytest.raises(ValueError):
        run("smoke", "encoder", out)
    assert read(out / "ERROR.json")["status"] == "incomplete"
    with pytest.raises(FileNotFoundError):
        integrity(out)


def test_interval_boundaries_and_unpaired():
    assert wilson(0, 0) is None and wilson(0, 10)[0] == 0 and wilson(10, 10)[1] == 1
    row = {"key": "1", "decision": {"kind": "ABSTAIN"}, "error": None, "price": 0, "reads": 0}
    result = paired([row], [row], 99, 100)
    assert result["saving"] is None and result["undefined"]["saving"] == 100
    assert result["joint_selection_biased"]["n"] == 0
    with pytest.raises(InvalidInput):
        paired([row], [row | {"key": "other"}], 99, 100)
    with pytest.raises(InvalidInput):
        calibrate({"risk": "0.05"}, [], "0.40")


def test_paired_simulated_potentials():
    cfg = config("smoke")
    cases, _ = build(cfg, "simulated")
    parents = {c.group: c for c in cases if c.variant == "base"}
    for twin in cases:
        if twin.variant == "base":
            continue
        a = parents[twin.group]
        first = simulate(a, cfg["root"], 11)
        second = simulate(twin, cfg["root"], 11)
        for name in first:
            if twin.split == "invariant":
                assert sorted(first[name]) == sorted(second[name])
            else:
                assert sum(x != y for x, y in zip(first[name], second[name], strict=True)) == 1
    assert overlap()["pair"] == [1, 2, 2]


def test_redesign_full_local_smoke_and_validation_tamper(tmp_path):
    from aletheia.evidence import seal

    out = tmp_path / "hard"
    run("hard-smoke", "local", out)
    receipt = verify(out)
    assert receipt["source_matches_checkout"] and receipt["noisy"]["online"] > 0
    meta = read(out / "manifest.json")
    assert meta["generation"]["wording"]["pairwise"]["train/test"]["masked"] == 0
    metrics = read(out / "metrics.json")
    assert set(metrics["alternatives"]) == {"11/base/voi", "11/base/voi2", "11/base/margin"}
    assert set(metrics["exact"]["alternatives"]) == {"voi", "voi2"}
    assert "11/mesh" in metrics["exact"]["means"]
    assert metrics["operating"]["mesh"]["11/base/voi2/decision"]["n"] == 2
    for arm in metrics["alternatives"]:
        assert read(out / "calibration.json")[arm]["rank"] == 19
        assert arm.split("/")[-1] in read(out / "timings.json")["paired"]
    report(out, tmp_path / "report")
    summary = read(tmp_path / "report" / "summary.json")
    assert summary["alternatives"] == metrics["alternatives"]
    ElementTree.parse(tmp_path / "report" / "cost-coverage.svg")
    # Simulate an internally rehashed change. A seal alone must not validate a fit.
    models = read(out / "models.json")
    models["11"]["channel"]["bins"][0][0] += 1
    (out / "models.json").write_text(json.dumps(models))
    (out / "COMPLETE.json").unlink()
    (out / "index.json").unlink()
    seal(out, meta["id"])
    with pytest.raises(ValueError, match="validation response model"):
        verify(out)


@pytest.mark.parametrize(
    ("kind", "field"),
    [
        ("PATH", "decision"),
        ("PATH", "proof"),
        ("PATH", "error"),
        ("PATH", "price"),
        ("PATH", "reads"),
        ("PATH", "calls"),
        ("PATH", "stop"),
        ("ABSTAIN", "decision"),
        ("ABSTAIN", "proof"),
        ("ABSTAIN", "price"),
    ],
)
def test_replay_refuses_inconsistent_resealed_episode(local, tmp_path, kind, field):
    from aletheia.evidence import rows, seal, writer

    # A fresh seal proves integrity of the bytes, not agreement with the proof.
    out = tmp_path / "repacked"
    ledger = "episodes.jsonl.gz"
    shutil.copytree(
        local, out, ignore=shutil.ignore_patterns(ledger, "COMPLETE.json", "index.json")
    )
    key = None
    with writer(out / ledger) as stream:
        for episode in rows(local / ledger):
            if (
                key is None
                and episode["split"] == "test"
                and episode["system"] == "11/base/pair"
                and episode["method"] == "decision"
                and episode["decision"]["kind"] == kind
                and episode["error"] is None
            ):
                key = episode["key"]
                if field == "decision":
                    episode[field] = {"kind": "NO_PLAN"}
                elif field == "error":
                    episode[field] = "UNAVAILABLE"
                elif field == "proof":
                    episode[field] = {} if kind == "ABSTAIN" else None
                else:
                    episode[field] += 1
            stream.add(episode)
    assert key is not None
    seal(out, integrity(local)["id"])
    assert integrity(out)["status"] == "complete"
    with pytest.raises(ValueError, match="proof|stopping"):
        replay_case(out, key, "11/base/pair", "decision")
    if field == "decision":
        result = subprocess.run(
            [sys.executable, "-S", "-m", "aletheia", "replay", "--run", str(out), "--case", key],
            env=dict(os.environ, PYTHONPATH="src"),
            capture_output=True,
            text=True,
        )
        assert result.returncode == 2 and not result.stdout and "stopping" in result.stderr


@pytest.mark.parametrize("duplicate", [False, True])
def test_replay_reconstructs_the_selected_schedule(local, tmp_path, duplicate):
    from aletheia.evidence import rows, seal, writer

    out = tmp_path / "trajectory"
    ledger = "trajectories.jsonl.gz"
    shutil.copytree(
        local, out, ignore=shutil.ignore_patterns(ledger, "COMPLETE.json", "index.json")
    )
    key = None
    with writer(out / ledger) as stream:
        for row in rows(local / ledger):
            if key is None and row["split"] == "test" and row["system"] == "11/base/read_all":
                key = row["key"]
                if duplicate:
                    stream.add(row)
                else:
                    row["points"][-1]["added"][0]["price"] += 1
            stream.add(row)
    assert key is not None
    seal(out, integrity(local)["id"])
    with pytest.raises(ValueError, match="duplicate row" if duplicate else "potential trajectory"):
        replay_case(out, key, "11/base/read_all", "decision")

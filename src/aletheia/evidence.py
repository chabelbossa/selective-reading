"""Append-free local run bundles. A completion seal is written last."""

from __future__ import annotations

import gzip
import hashlib
import importlib.metadata
import os
import platform
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from .generator import Case
from .schema import Row, digest, dumps, loads, read, require


def utc() -> str:
    return datetime.now(UTC).isoformat()


def sha(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def write(path: Path, content: str) -> None:
    tmp = path.with_name(path.name + ".partial")
    require(not path.exists(), "refusing to overwrite " + path.name)
    with tmp.open("x", encoding="utf-8") as out:
        out.write(content)
    tmp.rename(path)


def save(path: Path, data: Any) -> None:
    write(path, dumps(data) + "\n")


class Lines:
    def __init__(self, stream: Any):
        self.stream = stream
        self.count = 0

    def add(self, row: Row) -> None:
        self.stream.write((dumps(row) + "\n").encode())
        self.count += 1


@contextmanager
def writer(path: Path) -> Iterator[Lines]:
    tmp = path.with_name(path.name + ".partial")
    require(not path.exists(), "refusing to overwrite " + path.name)
    with tmp.open("xb") as raw:
        if path.suffix == ".gz":
            with gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=4, mtime=0) as f:
                yield Lines(f)
        else:
            yield Lines(raw)
    tmp.rename(path)


def rows(path: Path) -> Iterator[Row]:
    with (
        gzip.open(path, "rt", encoding="utf-8")
        if path.suffix == ".gz"
        else path.open(encoding="utf-8")
    ) as f:
        for line in f:
            yield loads(line)


def source() -> dict[str, str]:
    paths = {
        Path(f)
        for f in (
            "pyproject.toml",
            "uv.lock",
            ".python-version",
            "EXPERIMENTAL_PROTOCOL.md",
            "IMPLEMENTATION_SPEC.md",
            "MATHEMATICAL_FOUNDATIONS.md",
        )
    }
    for folder, glob in (
        ("src", "*.py"),
        ("tests", "*.py"),
        ("experiments", "*.json"),
        ("experiments", "*.md"),
        ("experiments", "*.sh"),
        ("benchmarks", "*.json"),
        (".github", "*.yml"),
    ):
        paths.update(Path(folder).rglob(glob))
    return {p.as_posix(): p.read_text(encoding="utf-8") for p in sorted(paths)}


def version_state() -> Row:
    def git(*cmd: str) -> str:
        try:
            return subprocess.check_output(
                ["git", *cmd], stderr=subprocess.DEVNULL, text=True
            ).strip()
        except (OSError, subprocess.CalledProcessError):
            return ""

    status = git("status", "--porcelain", "--untracked-files=all")
    return {
        "head": git("rev-parse", "--verify", "HEAD") or None,
        "branch": git("branch", "--show-current") or None,
        "dirty": bool(status),
        "status_digest": digest(status),
        "changed_count": len(status.splitlines()),
    }


def environment() -> Row:
    versions = {}
    for pkg in ("numpy", "tokenizers", "onnxruntime", "torch", "transformers", "pytest", "uv"):
        try:
            versions[pkg] = importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError:
            pass
    return {
        "python": sys.version.split()[0],
        "machine": platform.machine(),
        "system": platform.system(),
        "os": platform.mac_ver()[0] or platform.release(),
        "logical_cpus": os.cpu_count(),
        "device": "CPU",
        "versions": versions,
        "threads": {
            k: os.environ.get(k)
            for k in (
                "OMP_NUM_THREADS",
                "OPENBLAS_NUM_THREADS",
                "VECLIB_MAXIMUM_THREADS",
                "MKL_NUM_THREADS",
                "TOKENIZERS_PARALLELISM",
            )
        },
    }


def partitions(data: list[Case]) -> Row:
    return {
        label: digest([c.row() for c in data if c.split == label])
        for label in sorted({c.split for c in data})
    }


def begin(out: Path, config: Row, backend: str) -> str:
    out.mkdir(parents=True, exist_ok=False)
    run_id = f"{config['profile']}-{backend}-{uuid4().hex[:12]}"
    save(
        out / "started.json", {"id": run_id, "utc": utc(), "status": "started", "backend": backend}
    )
    save(out / "config.json", config)
    return run_id


def manifest(
    out: Path, run_id: str, settings: Row, backend: str, model: Row, data: list[Case], stats: Row
) -> Row:
    content = source()
    parts = partitions(data)
    manifest = {
        "format": "local.v1",
        "id": run_id,
        "created_utc": utc(),
        "config": settings,
        "backend": backend,
        "environment": environment(),
        "git": version_state(),
        "source_digest": digest(content),
        "source_files": sorted(content),
        "lock": sha(Path("uv.lock")),
        "partition_hashes": parts,
        "generator": "signed-dag.v2" if settings.get("design") == 2 else "signed-dag.v1",
        "generation": stats,
        "seed_streams": "sha256(canonical JSON [root, role, group or family, trial or seed, ...]); Python Random",
        "comparisons": ["E1", "N1", "N2", "N3", "L1", "S1"],
        "model_recipe": model,
        "workload": "one request at a time, fresh graph, warm readers, randomized within group",
        "command": f"python -m aletheia run --profile {settings['profile']} --backend {backend} --out <new-directory>",
        "status": "planned",
        "status_record": "COMPLETE.json or ERROR.json",
    }
    if settings.get("design") == 2:
        manifest["language"] = settings["language"]
        manifest["acquisition"] = {
            "exact_extra": ["voi", "voi2"],
            "noisy_extra": ["voi", "voi2", "margin"],
            "response_fit": "validation",
            "proxy": "clipped-independent-bits.v1",
        }
        if backend in ("encoder", "causal"):
            manifest["command"] = (
                str(manifest["command"])
                + f" --model <local-model> --tokenizer <local-tokenizer> --revision {model['revision']}"
            )
    save(out / "manifest.json", manifest)
    save(out / "partition_hashes.json", parts)
    with writer(out / "source.jsonl.gz") as f:
        for k, v in content.items():
            f.add({"file": k, "text": v})
    with writer(out / "cases.jsonl") as f:
        for c in data:
            f.add(c.row())
    return manifest


SEMANTIC = (
    "cases.jsonl",
    "config.json",
    "partition_hashes.json",
    "models.json",
    "readings.jsonl",
    "exact.jsonl.gz",
    "trajectories.jsonl.gz",
    "calibration.json",
    "episodes.jsonl.gz",
    "failures.jsonl",
    "checks.json",
    "metrics.json",
)


def semantic(index: Row) -> str:
    return digest({k: index[k] for k in SEMANTIC})


def seal(out: Path, run_id: str) -> Row:
    require(not any(p.suffix == ".partial" for p in out.iterdir()), "unfinished artifacts")
    index = {p.name: sha(p) for p in out.iterdir() if p.is_file()}
    save(out / "index.json", index)
    record = {
        "id": run_id,
        "utc": utc(),
        "index_sha256": sha(out / "index.json"),
        "status": "complete",
        "semantic": semantic(index),
        "exceptions": 0,
    }
    save(out / "COMPLETE.json", record)
    return record


def integrity(out: Path) -> Row:
    record = read(out / "COMPLETE.json")
    require(
        record["status"] == "complete" and sha(out / "index.json") == record["index_sha256"],
        "invalid bundle seal",
    )
    index = read(out / "index.json")
    files = {p.name for p in out.iterdir()} - {"index.json", "COMPLETE.json"}
    require(
        set(index) == files and not any(p.is_symlink() for p in out.iterdir()), "file list changed"
    )
    for k in sorted(index):
        require(index[k] == sha(out / k), f"digest mismatch for {k}")
    require(record["semantic"] == semantic(index), "semantic digest mismatch")
    meta = read(out / "manifest.json")
    snap = {r["file"]: r["text"] for r in rows(out / "source.jsonl.gz")}
    require(
        meta["source_digest"] == digest(snap) and sorted(snap) == meta["source_files"],
        "source evidence mismatch",
    )
    require(hashlib.sha256(snap["uv.lock"].encode()).hexdigest() == meta["lock"], "lock mismatch")
    require(record["id"] == meta["id"] == read(out / "started.json")["id"], "run ID mismatch")
    return dict(record)

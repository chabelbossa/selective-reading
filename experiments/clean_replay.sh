#!/bin/sh
# Run from the repository root after uv sync --locked --extra local.
# Usage: sh experiments/clean_replay.sh runs/pilot-local
set -eu
root=$(pwd)
base=$1
case "$base" in
  /*) ;;
  *) base="$root/$base" ;;
esac
mkdir -p .cache
fresh=$(mktemp -d "$root/.cache/reproduction-XXXXXXXX")
printf 'Clean checkout copy at %s\n' "$fresh"
# Use the current trusted source. Never execute code extracted from an input bundle.
profile=$("$root/.venv/bin/python" -c 'import json,sys; print(json.load(open(sys.argv[1]))["profile"])' "$base/config.json")
backend=$("$root/.venv/bin/python" -c 'import json,sys; print(json.load(open(sys.argv[1]))["backend"])' "$base/manifest.json")
case "$backend" in
  local|simulated) ;;
  *) printf 'This CPU replay supports local and simulated runs only.\n' >&2; exit 2 ;;
esac
mkdir -p "$fresh/src/aletheia" "$fresh/tests"
cp .python-version pyproject.toml uv.lock EXPERIMENTAL_PROTOCOL.md IMPLEMENTATION_SPEC.md MATHEMATICAL_FOUNDATIONS.md "$fresh"
cp -R .github benchmarks experiments "$fresh"
cp src/aletheia/*.py "$fresh/src/aletheia/"
cp tests/*.py "$fresh/tests/"
cd "$fresh"
unset VIRTUAL_ENV PYTHONPATH UV_PROJECT_ENVIRONMENT
export UV_CACHE_DIR="$root/.uv-cache"
uv sync --offline --locked --extra local
export PYTHONHASHSEED=724
.venv/bin/python -m aletheia demo --fixture export --track exact
.venv/bin/python -m aletheia run --profile "$profile" --backend "$backend" --out runs/repeated
PYTHONPATH=src .venv/bin/python -S -m aletheia verify --run runs/repeated
.venv/bin/python - "$base" <<'PY'
from pathlib import Path
import sys
from aletheia.evidence import SEMANTIC, integrity, read
a=Path(sys.argv[1])
b=Path("runs/repeated")
x,y=integrity(a),integrity(b)
left,right=read(a/"index.json"),read(b/"index.json")
mismatch=[k for k in SEMANTIC if left[k]!=right[k]]
if mismatch or x["semantic"]!=y["semantic"]:
    raise SystemExit(f"Semantic differences in {mismatch}")
print("Byte-identical semantic artifacts",len(SEMANTIC),x["semantic"],x["id"],y["id"])
PY

#!/bin/sh
# From the project root, after uv sync. Pass a new output root for repeats.
# sh experiments/redesign.sh smoke runs [path-to-encoder]
# sh experiments/redesign.sh pilot runs [path-to-encoder]
set -eu
case "${1:-}" in
  smoke|pilot) stage=$1 ;;
  *) printf '%s\n' 'Expected smoke or pilot, an output root and optionally a local encoder directory.' >&2; exit 2 ;;
esac
output=${2:?supply a root for new run directories}
encoder=${3:-}
python_bin=.venv/bin/python
receipts="$output/review-$stage"
mkdir -p "$output"
mkdir "$receipts"
run_study() {
  profile="$1-$stage"
  backend="$2"
  tag="$profile-$3"
  folder="$output/$tag"
  shift 3
  "$python_bin" -m aletheia run --profile "$profile" --backend "$backend" --out "$folder" "$@"
  PYTHONPATH=src "$python_bin" -S -m aletheia verify --run "$folder" > "$receipts/$tag.json"
  cat "$receipts/$tag.json"
  PYTHONPATH=src "$python_bin" -S -m aletheia report --run "$folder" --out "$receipts/$tag"
}
run_study hard local local
run_study hard simulated sim
run_study bridge local local
run_study familiar local local
if [ -n "$encoder" ]; then
  run_study hard encoder encoder --model "$encoder" --tokenizer "$encoder" \
    --revision d8c86521100d3556476a063fc2342036d45c106f
fi

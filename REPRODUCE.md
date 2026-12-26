# Reproducing the evidence

Start from the [installation steps](README.md#reproduce-the-study) at the repository root. Use Python 3.12. The recorded measurements used Python 3.12.13, uv 0.11.18 and a single arm64 Mac. The full matrix takes longer than the smoke profiles. No cloud resources are needed.

## What you can check immediately

- Open [the example](https://chabelbossa.github.io/selective-reading/) or `docs/index.html` locally. The English notices are the actual synthetic inputs, including in the French interface. The [explorer](https://chabelbossa.github.io/selective-reading/explorer.html) works offline as a standalone HTML file.
- `PYTHONPATH=src python -S scripts/check_release.py` checks the study source, eight report directories, the published cross-checks and the explorer against the tables. Add `--print-manifest` to print a newly computed inventory for inspection. Consistency checks cannot authenticate an experiment or replace a fresh run.
- `PYTHONPATH=src python -S -m unittest discover -s tests -p test_core.py` runs the standard-library subset. Use `ruff check src tests papers scripts`, `ruff format --check src tests papers scripts`, `mypy` and `pytest -q` in the installed environment for the development checks. `PYTHONPATH=src python -S scripts/test_compare_outcomes.py` tests the outcome comparison separately.

## Main experiment

After the [main run](README.md#reproduce-the-study), inspect the [worked case](WALKTHROUGH.md) and run these checks.

```sh
python -S papers/check_totals.py runs/hard-pilot-local
python -S papers/check_acquisition.py runs/hard-pilot-local
sh experiments/clean_replay.sh runs/hard-pilot-local
```

The fresh-copy script reuses a populated `.uv-cache`, changes the Python hash seed and compares 12 deterministic outputs on the local or simulated backend. Wall time, environment, IDs and timestamps can change. If a comparison fails on another platform, keep both directories and inspect the differences before interpreting scores.

## Comparing runs on different computers

First run `PYTHONPATH=src python -S scripts/compare_outcomes.py runs/hard-pilot-local` on your completed local pilot. This verifies the entire run with the same checker as `python -m aletheia verify`. It then compares the run with the [release reference](reports/outcomes.json).

| Result | What it checks |
| --- | --- |
| `outcomes_match` | All 11 compared outputs agree, including the exact and noisy decisions, full trajectories, scores, thresholds, proof contents, charges and errors. |
| `same_12_files` | All 12 file hashes used in the release digest agree. This also covers the full-precision model file and the original compressed bytes. |

The comparison checks every calibration binding and every proof link before setting aside model identifiers and the hashes that depend on them. It decompresses the logs and omits `models.json`. It keeps every recorded quantized reading and uses no numerical tolerance. Timings, machine details, run dates and IDs are outside both comparisons. An outcome mismatch exits with an error and names the differing files. If verification itself fails, investigate that failure first. To check verification alone, run `PYTHONPATH=src python -S -m aletheia verify --run runs/hard-pilot-local`.

A successful comparison with `same_12_files` false establishes agreement on the recorded outputs. It says nothing about parameter equality or predictions on new examples. Require the strict byte check with `PYTHONPATH=src python -S scripts/check_release.py --run runs/hard-pilot-local`. To inspect the reference generation, add `--print-reference` to `compare_outcomes.py`. The command only prints a reference for a verified run matching the full release digest.

### What the Linux check established

The [GitHub CPU run](https://github.com/chabelbossa/selective-reading/actions/runs/51875794091) and the local Mac both verified two simulated smoke runs. Each row below shows the results common to both computers. The credit columns use the two primary policies.

| Profile | Exact decisions | Noisy decisions | Pair credits | Entropy credits | Mac digest prefix | Linux digest prefix |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| `smoke` | 11,600 | 372 | 77 | 89 | `83733a3289ff` | `99e924a29e60` |
| `hard-smoke` | 16,992 | 484 | 82 | 76 | `c07388c7b725` | `6466ee59d24a` |

The Linux job retained summary logs only. The counts and total costs agree, but the file digests differ. The logs cannot identify the cause or establish agreement on every row. The full trained-reader pilot was measured on the Mac.

## Release replay

The December 19 measurements were made before a correction to the replay command. In the earlier code an internally inconsistent episode could display a valid certificate for a route beside a different recorded answer. The full verifier rejected the example. The current command reconstructs the selected trajectory and checks the decision, abstention, proof, truth label and charges together. Use `verify` for the whole experiment, including calibration and aggregate results.

Three files in the study source snapshot changed for this release. They are the replay command, the verifier that now returns the checked verdict and the regression tests. The generator, readers, selectors, calibration procedure and stopping criteria are unchanged. Every calibration fingerprint includes the source digest. A source change therefore affects the calibration records and their references in the episode and failure ledgers.

The [comparison receipt](reports/replay-compatibility.json) lists both source digests and both deterministic run digests. The [comparison script](scripts/compare_replay.py) checks the nine unchanged deterministic files byte for byte. It recomputes the calibration references from the original scores under the new source identifier, then compares every episode and failure field. This check used the two verified local bundles. The original bundles are not distributed.

For a direct comparison with the earlier results, run the following after the main experiment.

```sh
for table in operating thresholds exact challenges
do
  cmp "runs/report/$table.csv" "reports/hard-pilot-local/$table.csv" || exit 1
done
```

## Complete matched runs

Run these commands in the same shell. The matrix generates, verifies and reports three trained-reader arms and one simulation. It also supports a fifth frozen encoder arm. Use the optional setup below **before** running the matrix if you want that arm. The original and redesigned test graphs differ. The three new local arms share assignments, prices and graphs.

```sh
mkdir -p runs
matrix=$(mktemp -d runs/matrix-XXXXXXXX)
sh experiments/redesign.sh smoke "$matrix"
sh experiments/redesign.sh pilot "$matrix"
python -S papers/compare_pilots.py --root "$matrix"
python -S papers/check_binding.py --root "$matrix"
```

For five arms, append `"$model"` to **both** shell script invocations. With all five arms present, `python -S papers/check_choices.py --root "$matrix"` reconstructs the actual charged prefixes. The [primary checks](papers/check_primary.py) work on individual full runs. For explorer replay commands, replace the example `runs/` prefix with `"$matrix"/` when using this matrix.

## Historical controls and website rebuild

To check disjointness with earlier groups, generate these three historical profiles in the same matrix directory.

```sh
python -m aletheia run --profile smoke --backend simulated --out "$matrix/smoke-sim"
python -m aletheia run --profile pilot --backend simulated --out "$matrix/pilot-sim"
python -m aletheia run --profile pilot --backend local --out "$matrix/pilot-local"
for trial in smoke-sim pilot-sim pilot-local
do
  PYTHONPATH=src python -S -m aletheia verify --run "$matrix/$trial"
done
python -S papers/check_language.py --root "$matrix" --legacy-root "$matrix"
```

Historical reports are snapshots of the 16 December source. The checkout retains those profiles and includes the later study and release changes, so the historical source digest will differ. Compare assignments, prices and answers. Keep historical and new results separate.

With the optional encoder included and all runs above present, use `PYTHONPATH=src python -S papers/build_redesign.py --root "$matrix" --out "$matrix/explorer.html"`. This builds a new explorer from your verified records. Its timings and run IDs belong to your computer. The Study link in the header expects the site’s `index.html` in the same directory. The interactive controls work in a standalone copy. For the published example, `python -S scripts/build_example.py` extracts the edited notices, main table and diagnostic counts from the checked-in evidence into `docs/observations.js`. GitHub Pages serves only `docs/`.

## Optional encoder

Install the additional dependencies with `uv sync --locked --extra local --extra encoder`. Set `model` to the root of an existing [Snowflake Arctic Embed XS snapshot](https://huggingface.co/Snowflake/snowflake-arctic-embed-xs/tree/d8c86521100d3556476a063fc2342036d45c106f) with `onnx/model.onnx`, `tokenizer.json` and `config.json`. The revision is `d8c86521100d3556476a063fc2342036d45c106f`. The code checks the hashes and rejects inputs above 48 tokens. It never downloads weights automatically.

After running the five-arm matrix, check individual item scores and optionally repeat the timing measurement.

```sh
python papers/check_encoder.py --run "$matrix/hard-pilot-encoder" --model "$model"
python papers/repeat_timing.py --run "$matrix/hard-pilot-encoder" --model "$model" --out "$matrix/timing"
PYTHONPATH=src python -S papers/repeat_timing.py --run "$matrix/hard-pilot-encoder" --out "$matrix/timing" --verify
```

The historical encoder profile can be generated with `python -m aletheia run --profile pilot --backend encoder --out "$matrix/pilot-encoder" --model "$model" --tokenizer "$model" --revision d8c86521100d3556476a063fc2342036d45c106f`. The comparison uses embeddings and fixed labels. No pretrained causal model was measured.

## Interpreting results

**A verified certificate has a scope.** In the noisy study the true world can fall outside the retained set. Inspect wrong returns, abstentions and coverage alongside prices. A timing improvement between systems with different error rates cannot establish a speedup at equal quality.

**Use trusted local bundles.** The CLI is a bounded research tool for an installed checkout. It checks record consistency and does not sandbox third-party files. Keep raw runs, caches and optional model files outside Git.

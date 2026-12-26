# Implementation contract

This is a specification for the first coding session. Paths, CLI examples and outputs below describe the target. Verify them after building before presenting them as working features.

## 1. Finish one complete experiment

Build the smallest honest version of the full research pipeline, including data generation, learned inference, scheduling, stopping, independent verification, statistics and an owner-facing report. Prefer a correct bounded implementation to large untested integrations. Keep a working end-to-end baseline while optimizing.

Use a project-local virtual environment and lock dependencies. Python 3.12 is a sensible initial target on Apple Silicon. Prefer `uv` when available. If its default cache is inaccessible, set `UV_CACHE_DIR="$PWD/.uv-cache"`. Test import availability in that environment. Keep the exact solver, reference, certificate checker, controlled simulation and a minimal test suite usable with the standard library. Use NumPy and PyTorch where they materially help. CPU is the portable reference. Accelerators are optional.

Use `src/aletheia` for importable functionality, `tests` for executable invariants, `benchmarks` for declarative public fixtures, `experiments` for versioned settings, `reports` for small reviewable outputs and `runs` for ignored artifacts. A source checkout should work with `PYTHONPATH=src` if installation is blocked. Keep dependencies in one direction. Offline verification should never require importing a neural model.

## 2. Boundary between evidence and truth

| Record | Fields and responsibilities |
| --- | --- |
| Public workflow | Nodes, edge IDs, endpoints, costs, guard literals, fact IDs and prices, public CNF, tolerance, budget and schema version |
| Evaluation record | Latent family and split, true assignment, generation recipe, full reader outcomes if simulated and labels. Remain outside planner inputs |
| Observation | Fact ID, exact bit or noisy probability, reader ID, acquisition price, step and observed provenance |
| Read-only policy state | Public workflow, observations so far, remaining actions and budget, current candidate, public world scores and witness summaries |
| Policy action | One available fact ID. The runtime handles stopping, forbids repeat charges and rejects invalid actions |
| Decision | Exactly one of `PATH` with edge IDs, `NO_PLAN` or `ABSTAIN` with reason. Distinguish solver limits from uncertainty |
| Certificate | Input digest, observed prefix, verification scope, answer, tolerance, applicable threshold and calibration digest, set definition, world count, lower and upper costs where meaningful, and verifiable path or infeasibility evidence |
| Run manifest | Config, source digest including untracked source, partition hash, model and data revision, seeds, software and device, UTC time, run ID, status and exceptions |

Use immutable value types where practical. Verify all boundaries. Never evaluate a guard with `eval` or execute a generated tool. Treat task strings as untrusted data. Store integer credits, integer probability millionths and deterministic canonical IDs. Reject nonfinite inputs. Encode infinity with an explicit tagged value in JSON. Keep missing, undefined and unbounded distinct.

The planner may derive consequences of all publicly allowed worlds, including hypothetical failure witnesses. It cannot know which one is true. Use a narrow callback for paid readings. No planner object should hold a truth-bearing case, paired future outcomes, evaluator, generation seed or answer key. The action mask depends on public history only. Test this by changing hidden truth and unobserved readings while keeping the visible prefix fixed.

## 3. Build order and acceptance checks

### M1. Exact core

Implement typed inputs, a strict parser, world enumeration including zero facts, guard evaluation, topological shortest paths, common-answer checking, disqualifying witnesses and deterministic ties. Start with the worked case below.

Implement a separate tiny reference using direct assignment and path enumeration. Re-evaluate signs and costs independently. Do not call the production solver from this reference or the certificate checker. The bounded checker must reconstruct the relevant worlds from public inputs and evidence, reject tampering and verify the answer on all required worlds. It may enumerate paths on tiny cases. Use a hard cap and a distinct unverified outcome beyond the cap. A digest only checks integrity.

### M2. Exact policies and benchmark

Implement the exact query interface, trial ledger, public cost controls and the expected-cost dynamic program. Add the generator, disjoint splits, counterfactual pairs and required comparators from [the protocol](EXPERIMENTAL_PROTOCOL.md). Start with small layered graphs and a fixed public vocabulary. Record generator rejection counts by reason. Avoid generating the same topology with a label-bearing ordering.

Implement an inexpensive learned scheduler. On training graphs only, collect optimal action cost-to-go values at reachable E states. Fit a shared action scorer to features such as entropy, price, accepting/rejecting pair mass, number of guards affected, measured gap when finite and a missing-gap flag. Normalize using training states. Handle optimal ties explicitly. No raw case IDs or future readings. A deterministic linear ranker is a valid first learned policy. Compare with a small MLP where feasible. Report held-out policy cost, training time, parameter count and transfer degradation in N. Do not select the primary policy on test performance.

### M3. Noisy readers, stop scores and calibration

Implement three backends behind one observation interface.

1. **Controlled simulation.** For each bit preassign a fallible binary estimate from an inexpensive reader and one from a paid reader. Start with 20% and 8% flip probabilities using separate deterministic streams. Draw confidence magnitudes from overlapping ranges, e.g. 0.55–0.95 for cheap and 0.65–0.99 for paid. Reverse around 0.5 on an error. Label these artificial errors. Add a stress mode with a shared error event. Keep all simulated values out of the real-reader table.
2. **Self-contained training.** Generate labeled notices from the training split. Fit a basic count or unigram logistic classifier and a contextual classifier using word bigrams, negation scope or local token sequences. Use a regularized linear classifier or a small neural encoder. A dependency-free option is smoothed unigram and bigram naïve Bayes with log-sum-exp normalization. Fit an actual tiny neural reader on CPU where feasible. Fit probability scaling only on validation. Freeze before calibration. Collect actual online predictions. Both readers may be wrong.
3. **Frozen pretrained reader.** Provide a tested adapter and explicit CLI configuration for a local model and tokenizer. Prefer reproducible scoring of complete allowed labels under the same prompt, including multi-token labels. Record prompt formatting, label normalization, precision, padding, hardware and model revision. Run a smoke test when compatible weights are available. Use an offline fake backend for interface tests and label it as a fixture. Do not represent mock execution as pretrained evidence.

Implement maximum-margin proposal, full threshold-independent trajectories, calibration, online early stopping, exact world comparator and local confidence control. Store trace segments needed to reconstruct every threshold. The test runner must refuse mismatched policy, model, score, budget or data-profile fingerprints. Train and calibrate each materially different system separately.

### M4. Audit and measurement

Use reference enumeration on small random cases, fixture replay, malformed input tests, leakage probes, paired transformations, statistical controls and independent rejection of damaged certificates. Add a paired runner that uses identical task instances per method. Keep precomputed predictions for policy replay separate from online calls used for runtime measurements. Record true invocation counts independently of logical fact counts. A batch of six items is one invocation and six evaluated items.

Profile initialization, perception, graph computation, acquisition, proof checking, serialization and total elapsed wall time. Run a cheap-only comparator, a full batch and adaptive execution with the same data. Use monotonic clocks, warmup and matched run order. No host-wide tuning. Include unsupported measurements in the report with a reason.

### M5. Review bundle

Create a local report with an overview, dataset counts, calibration ranks, main comparison, uncertainty, challenge cases, raw run IDs, costs, latency, limitations, implementation deviations, closest prior work and next research decision. Generate tables and at least one legible cost-versus-coverage plot from saved measurements. A deterministic SVG or vector PDF is acceptable. Preserve machine-readable results and a replayable worked example. Give a command that regenerates the report from artifacts without rerunning models.

Add a concise methods and results draft under `papers/` only using evidence actually produced. Include a threat-to-validity section and a claim-to-evidence ledger. Label exploratory findings. Keep private paths and machine identifiers out of files intended for future release.

## 4. Canonical fixture

Place the following public example in the future fixture suite. The loader may adapt key names if it documents a stable equivalent format. An edge is encoded as `[id, source, destination, credits, signed_literals]` and a minus sign negates a fact. No hidden answer appears here.

```json
{
  "schema": "workflow.v1",
  "source": "s",
  "goal": "t",
  "nodes": ["s", "a", "b_node", "c", "d", "t"],
  "facts": [{"id": "v", "price": 1}, {"id": "b", "price": 1}],
  "cnf": [],
  "epsilon": 0,
  "edges": [
    ["a1", "s", "a", 1, ["v"]],
    ["a2", "a", "t", 2, ["-v"]],
    ["b1", "s", "b_node", 2, ["b"]],
    ["b2", "b_node", "t", 3, []],
    ["c1", "s", "c", 4, []],
    ["c2", "c", "t", 4, []],
    ["d1", "s", "d", 6, []],
    ["d2", "d", "t", 6, []]
  ]
}
```

Required fixture outcomes are defined independently of any model.

| Input or modification | Expected behavior |
| --- | --- |
| All four worlds, tolerance 0 | $L=5$, $U=8$, no shared answer. The optimal first query is `b` with expected cost 1 |
| Observe `b=1` | `["b1","b2"]` costs 5 |
| Observe `b=0` | `["c1","c2"]` costs 8 |
| All four worlds, tolerance 3 | C is acceptable with zero checks |
| Remove B, C and D | `NO_PLAN` across all worlds, despite both edges of A being individually possible |
| Keep only B, with `b` unknown | Mixed reachability. Request evidence or abstain |
| Replace C's costs by 2 and 3 | C ties B when enabled and is always optimal. Do not force one arbitrary truth label |
| Empty public universe, unknown fact, cyclic graph, duplicate edge ID or nonpositive price | Reject explicitly |
| Zero acquisition budget with unresolved exact case | `ABSTAIN`. If already solved, return the answer |
| Calibration values 0, 0.2, 0.2, 0.7 and α = 0.4 | Rank 3 gives 0.2. Reject a margin of 0.2, accept 0.200001 |
| Same four values and α = 0.05 | Rank 5 gives an infinite threshold and no calibrated return |
| All candidates bad in at least one world in the initial tied group | Best margin 0. No certified statistical exit yet |

For a noisy fixture, feed the reader estimates `p(v=1)=0.50` and `p(b=1)=0.90` through the specified scoring rule. The raw maximum incompatibilities are 0.50 when `b=1` and 0.90 when `b=0`. Subtracting the minimum yields scores 0 and 0.40. At tolerance zero the best margin is 0.40 for B. A threshold of 0.40 blocks exit. At 0.39 the retained set contains only worlds with `b=1`. This says nothing about the accuracy of the original reader.

## 5. Target command contract

Prefer these invocations so a fresh owner session can replay the work. If a command must change, update every guide and verify the replacement. Provide `--help` and nonzero failure codes. Run from the project root after environment setup.

```sh
python -m aletheia demo --fixture export --track exact
python -m aletheia audit --profile smoke
python -m aletheia run --profile pilot --backend simulated --out runs/pilot-sim
python -m aletheia run --profile pilot --backend local --out runs/pilot-local
python -m aletheia verify --run runs/pilot-local
python -m aletheia report --run runs/pilot-local --out reports/pilot-local
```

Use new output directories on repeat runs, or a verified resume mode that appends evidence without rewriting past results. Include exact installation and test commands, an offline path and a separate optional pretrained example in the updated README.

## 6. Evidence layout and stopping conditions

Each run should preserve `manifest.json`, `config.json`, `partition_hashes.json`, `calibration.json`, `episodes.jsonl`, `checks.json`, `metrics.json`, `failures.jsonl` and a stable digest index, or documented equivalents. Join traces to configuration and source by immutable IDs. Save raw latency samples separately. Use atomic writes and a clear incomplete or complete status.

The reference should cross-check all instances in a bounded smoke set, including hundreds of small randomized settings where feasible. Demonstrate rejection of modified credits, omitted worlds, flipped guards, invalid paths, altered margins or incompatible thresholds. Check empirical calculations by independently recomputing a small aggregate. Recreate the semantic summary in a clean temporary environment. A time limit, missing model or unavailable package belongs in the final limitations table. Carry out other independent work rather than leaving a plan in place of an implementation.

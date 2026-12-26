# Selective Reading for Workflow Planning

**Which instruction should a planner pay to read again?**

A file export needs the right API version, a compatible format and permission to use a bulk operation. Each check takes time. A planner can save a check if the answer would leave its best route unchanged. It can also trust the wrong instruction and return an impossible plan.

[Try the interactive example](https://chabelbossa.github.io/selective-reading/) · [Explore the recorded decisions](https://chabelbossa.github.io/selective-reading/explorer.html) · [Read the results](reports/redesign/index.md) · [Reproduce the study](#reproduce-the-study)

## The result in one table

The main pilot uses 256 synthetic workflows and 1,149 English notices. Each policy starts with the same inexpensive predictions and can pay for another reading of each notice. An unanswered request still pays for the readings it used.

| How the next fact was chosen | Reading credits | Answers | Wrong answers | Mean time per request |
| --- | ---: | ---: | ---: | ---: |
| Highest uncertainty per credit | 1,728 | 149 | 7 | 0.811 ms |
| Separate worlds that disagree on the proposed plan | 1,558 | 172 | 12 | 0.875 ms |
| One-step value of information | 1,519 | 173 | 11 | 1.047 ms |
| Two-step value of information | 1,520 | 173 | 11 | 1.698 ms |
| Expected increase in the decision margin | 1,545 | 161 | 9 | 1.826 ms |
| Read everything in a single batch | 2,319 | 189 | 13 | 0.694 ms |

[Operating points](reports/hard-pilot-local/operating.csv) and [timings](reports/hard-pilot-local/latency.csv) use the trained local readers, seed 11, zero execution tolerance and a separately calibrated decision rule for each policy.

Pair separation saved **9.84%** of the reading price compared with uncertainty per credit. A paired 95% bootstrap interval spans 6.42% to 13.27%. It answered 23 more requests and made five more mistakes. The one-step rule spent slightly less than pair separation. Their price ordering changed across fits. The batched reader was faster on average on this CPU. Reading credits are synthetic. Pair separation answered 67.19% of requests, below the 90% coverage target.

## A mistake you can check

> It is marked blocked on the memo. Its status in the list is allowed. Prefer the list to the memo when checking the snow format.

The list wins. The format is allowed. The paid classifier assigned it a 12% chance of being enabled. If only the priority sentence changes so the memo wins, the correct answer flips. The model's probability rises to 15%, and its answer stays the same.

On 289 notices with conflicting reports and no time labels, reversing priority changed the classifier's answer just 22 times. This [diagnostic](papers/BINDING_DIAGNOSTIC.md) was designed after the pilot. The [step-by-step case](WALKTHROUGH.md) explains how a checked plan can fail when the reader excludes the true situation.

## A case you can solve on paper

A session uses a single API version. Let `v` mean version 2 is active and `b` mean the account has bulk access.

| Route | Execution credits | Preconditions |
| --- | ---: | --- |
| A | 3 | One step needs `v`, the next needs `¬v` |
| B | 5 | Bulk access `b` |
| C | 8 | Always available |
| D | 12 | Always available |

A cannot run in any consistent session. Only `b` matters to the optimum. If three extra execution credits are acceptable, C works without a check. Execution credits price the route. Reading credits price the information used to choose it.

## Reproduce the study

Use the repository root. Python 3.12 and [uv](https://docs.astral.sh/uv/) are sufficient for the local pilot. The first installation needs the locked packages or a populated cache. No hosted model, account or API key is required.

```sh
git clone https://github.com/chabelbossa/selective-reading.git
cd selective-reading
uv sync --locked --extra local
source .venv/bin/activate
python -m aletheia demo --fixture export --track exact
python -m aletheia demo --fixture lookahead --track exact
python -m aletheia demo --fixture export --track noisy
pytest -q
PYTHONPATH=src python -S scripts/check_release.py
```

The last command checks the published tables, interactive examples and recorded file digests. To try the core without installing dependencies, use `PYTHONPATH=src python3.12 -S -m aletheia demo --track exact`.

For a small end-to-end run, then the full main pilot, use the following commands. The full run and verifier can each take several minutes. Use a new output folder for any repeat. The CLI refuses to overwrite a run.

```sh
python -m aletheia run --profile hard-smoke --backend local --out runs/hard-smoke-local
python -m aletheia verify --run runs/hard-smoke-local
python -m aletheia run --profile hard-pilot --backend local --out runs/hard-pilot-local
PYTHONPATH=src python -S scripts/compare_outcomes.py runs/hard-pilot-local
python -m aletheia replay --run runs/hard-pilot-local --case bad
python -m aletheia report --run runs/hard-pilot-local --out runs/report
python -S papers/check_primary.py runs/hard-pilot-local
python -S papers/check_exact_choices.py runs/hard-pilot-local
```

`compare_outcomes.py` runs the full verifier, then checks the readings, decisions, errors and costs against the [recorded outcomes](reports/outcomes.json). It reports `outcomes_match` and `same_12_files` separately. Tiny differences in fitted parameters can change the file hashes even when every decision agrees. Keep any mismatch for inspection. The [comparison instructions](REPRODUCE.md#comparing-runs-on-different-computers) explain the stricter byte check and the limits of cross-platform evidence.

The [reproduction guide](REPRODUCE.md) covers the matched controls, simulation, historical profiles, optional frozen reader, clean replay and website rebuild. The [evidence index](reports/manifest.json) identifies the measured runs. Raw generated runs, private working notes, trained parameters and third-party weights are excluded. New runs create their own records.

The internal Python command `aletheia` is the original experiment codename. The original measurements are preserved. The release adds stricter checks to single-episode replay and a [comparison with the measured run](REPRODUCE.md#release-replay). No package is being released to a registry.

## What the checks mean

- **Exact facts.** Every assignment consistent with the observations must accept the same answer. On the primary graphs the minimum expected reading price was 3.241, compared with 3.322 for two-step value and 3.919 for pair separation. The exact study averages over every valid assignment per graph.
- **Fallible readings.** A proof checks the worlds retained by the score cutoff. The true world can lie outside that set. The 5% target concerns the marginal chance of a wrong return under exchangeability. In the main run, 12 of 256 requests were wrong and 12 of 172 answered requests were wrong. The two denominators answer different questions.
- **Scope.** These are exploratory local measurements with synthetic instructions. The study found no consistent price advantage over the strongest controls. It does not establish production cost savings, real service reliability or a new general-purpose algorithm.

## Find the implementation

| Question | Code and evidence |
| --- | --- |
| What makes one route acceptable in several worlds? | [Definitions](MATHEMATICAL_FOUNDATIONS.md) · [Solver](src/aletheia/solver.py) · [Independent enumerator](src/aletheia/reference.py) |
| How are new instructions held out? | [Language generator](src/aletheia/language.py) · [Split audit](reports/redesign/checks/language.json) |
| How does lookahead work? | [Decision value](src/aletheia/acquisition.py) · [Exhaustive tests](tests/test_value.py) |
| How is stopping calibrated? | [Calibration](src/aletheia/calibration.py) · [Certificate checker](src/aletheia/checker.py) |
| What was decided before the experiment? | [Protocol](EXPERIMENTAL_PROTOCOL.md) · [Redesign](experiments/REDESIGN.md) · [Results and limits](papers/REDESIGN.md) |

The [implementation specification](IMPLEMENTATION_SPEC.md) records the original targets. Some example paths there already contain historical results in this checkout. Use the fresh output paths in the [reproduction guide](REPRODUCE.md).

## Credits and scope of release

This is an AI-assisted research software project. An AI assistant implemented the experiments, executed the local runs and prepared the analyses. The public materials document the decisions, tests and failure cases needed to challenge the findings. See the [methods and attribution notes](LITERATURE_REVIEW.md) for sources. No third-party model weights or datasets are distributed here. No project license is included.

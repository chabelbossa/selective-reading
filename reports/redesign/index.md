# Reading under conflicting instructions

**Synthetic workflows · 19 December 2026 UTC · Second exploratory pilot**

[Interactive comparison](https://chabelbossa.github.io/selective-reading/explorer.html) · [Walk through one mistake](../../WALKTHROUGH.md#reconstruct-a-bad-noisy-return) · [Research note](../../papers/REDESIGN.md) · [Frozen design](../../experiments/REDESIGN.md) · [Original evidence](../pilot-local/index.md)

## Decision

**Keep the benchmark and the stronger baselines. Improve source binding before scaling the reader.** The original advantage over entropy survived in the main local fit, but it was smaller and accompanied by 84 abstentions and five more failures than entropy. A value-of-information rule used slightly fewer credits. Buying every item in one batch took less time.

The strongest control changes the interpretation. With the same graphs and fitted classifiers, reusing the new training layouts produced 169 paid-reader errors versus 139 on unseen layouts. Reversing which source was authoritative changed the paid prediction in just 22 of 289 unmarked conflicts. Unfamiliarity alone does not explain the failure.

### Primary local results

Each row uses all 256 test workflows, seed 11, zero execution tolerance and a separately calibrated decision margin. Each method made 256 initial low-cost calls covering 1,149 items. The prices below cover paid acquisitions only. A request that abstains still pays for its readings.

| Selector | Price | Paid items | Paid calls | Answers | Wrong | Wrong / 256 | Wrong / answers | Mean ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair separation | 1,558 | 822 | 822 | 172 | 12 | 4.69% | 6.98% | 0.875 |
| Entropy per price | 1,728 | 896 | 896 | 149 | 7 | 2.73% | 4.70% | 0.811 |
| One-step value | 1,519 | 785 | 785 | 173 | 11 | 4.30% | 6.36% | 1.047 |
| Two-step value | 1,520 | 786 | 786 | 173 | 11 | 4.30% | 6.36% | 1.698 |
| Expected margin | 1,545 | 781 | 781 | 161 | 9 | 3.52% | 5.59% | 1.826 |
| Learned MLP ranker | 1,611 | 828 | 828 | 175 | 11 | 4.30% | 6.29% | 1.040 |
| Cheap only | 0 | 0 | 0 | 104 | 15 | 5.86% | 14.42% | 0.426 |
| Read all in one batch | 2,319 | 1,149 | 256 | 189 | 13 | 5.08% | 6.88% | 0.694 |

[All policies](../hard-pilot-local/operating.csv) · [Timing components](../hard-pilot-local/latency.csv) · [Cutoffs](../hard-pilot-local/thresholds.csv) · [Rebuilt invoices](checks/totals-hard-pilot-local.json)

- **Cost.** The paired price saving against entropy is 9.84% [6.42%, 13.27%]. The reduction in paid items is 8.26% [5.12%, 11.31%]. Pair spent 762 credits on its 84 abstentions and 796 on its 172 answers.
- **Coverage and mistakes.** Pair answered 23 more requests than entropy but made 5 more errors. Observed coverage was 67.19%, below the 90% target. Its observed marginal error of 4.69% is compatible with substantial error among answers. The calibration argument concerns a fresh exchangeable episode and a random calibration sample.
- **Additional comparators.** Pair's estimated saving against one-step value was −2.57% [−5.35%, 0.13%]. Against two-step value it was −2.50% [−5.34%, 0.07%]. Both intervals include zero. The order changed at seed 23. Intervals use 2,000 paired workflow resamples, conditional on fixed fits and cutoffs. Multiple secondary comparisons are descriptive.
- **Executed purchases.** [Checking the live prefixes](checks/choices.json) shows that the two value policies made different purchases or changed the order on 44 requests, bought different sets on 17 and returned the same decisions on all 256. Two-step value chose a different item from entropy at 253 of its 676 states with at least two options. The [analysis](../../papers/CHOICE_DIAGNOSTIC.md) was added after the runs.
- **Time.** Pair used fewer paid items than the batched control but took 26.09% longer on average [20.30%, 32.03%]. It was faster on 79 of 256 requests. The machine and runtime are local. Prices are synthetic.
- **Exact checks.** On the same 256 graphs the optimal expected price averaged 3.241, two-step value 3.322, pair 3.919 and entropy 5.246. On 32 separate six-fact, 27-route graphs those means were 5.304, 5.609, 6.310 and 7.442. See [the complete exact grid](../hard-pilot-local/exact.csv).

## Original and fresh experiments

Each primary test has 256 parent groups. Only the fresh rows share the same graphs and hidden assignments. Simulation uses artificial response noise, so its runtime is a lookup cost. The frozen model is an embedding encoder. Neither measures a hosted language model.

| Run and report | Dataset root | Pair price | Entropy price | Pair answers | Pair errors | Pair saving |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Original local](../pilot-local/index.md) | 1729 | 966 | 1,264 | 256 | 13 | 23.58% |
| [Original simulation](../pilot-sim/index.md) | 1729 | 1,806 | 1,839 | 108 | 14 | 1.79% |
| [Original frozen](../pilot-encoder/index.md) | 1729 | 2,062 | 2,048 | 37 | 7 | −0.68% |
| [Original wording on fresh graphs](../bridge-pilot-local/index.md) | 724631 | 934 | 1,265 | 256 | 9 | 26.17% |
| [Reused conflict layouts](../familiar-pilot-local/index.md) | 724631 | 1,925 | 1,877 | 140 | 15 | −2.56% |
| [Unseen conflict layouts](../hard-pilot-local/index.md) | 724631 | 1,558 | 1,728 | 172 | 12 | 9.84% |
| [New simulation](../hard-pilot-sim/index.md) | 724631 | 1,812 | 1,894 | 120 | 11 | 4.33% |
| [New frozen](../hard-pilot-encoder/index.md) | 724631 | 1,387 | 1,384 | 105 | 15 | −0.22% |

The complete [matched comparisons](checks/paired.json) resample the new test workflows only. Reusing the original generator measures the effect of the full change in the language task, including refitting. Reusing the conflict layouts retains the same model files and changes the surface forms in calibration and evaluation. The latter comparison is the cleaner check for a wording effect.

## What can be challenged

| Claim | Check and evidence | What would undermine it |
| --- | --- | --- |
| The test wording is held out from fitting | [Language audit](checks/language.json) · [independent decoder](../../papers/check_language.py) | A repeated stripped sentence across fitting and evaluation, a reused parent, or a conflicting directive that encodes the wrong label |
| The graphs and labels match across fresh local arms | [Matched results](checks/paired.json) · [comparison code](../../papers/compare_pilots.py) | A difference in graph, world, item price, fact order, intervention or the hard and familiar model files |
| Added rules use public information | [Independent schedules](checks/acquisition-hard-pilot-local.json) · [rational tests](../../tests/test_value.py) | A next action that requires an unobserved outcome or disagrees with exhaustive valuation |
| Cutoffs, charges and errors are correct | [Strict exits and intervals](checks/primary-hard-pilot-local.json) · [invoices](checks/totals-hard-pilot-local.json) | A wrong return outside the trajectory bound, a missed or premature exit, or an unpaid acquisition |
| Binding is a failure mode | [Edited notices](checks/binding.json) · [post-pilot scope](../../papers/BINDING_DIAGNOSTIC.md) | Correct changes after reversing the rule and invariance under harmless renamings on a fresh set |
| The encoder scores were executed locally | [Independent feed check](checks/encoder.json) · [reader implementation](../../src/aletheia/frozen.py) | Any changed input hash, inconsistent token count or batch versus individual prediction |
| Prior outputs remain unchanged | [Report checksums](../manifest.json) · [release check](../../scripts/check_release.py) | A changed report byte, locked dependency or mismatch against a recorded run ID |

The masked test layouts numbered 1,149 for 1,149 items. The 25 test sentence frames were absent from training and validation and shared with calibration. The split does not imply unseen vocabulary, human-authored material or absence from a pretrained model's corpus. The [generator](../../src/aletheia/language.py) is fully visible. The independent decoder also removes the variable slots entirely. It reconstructs which report wins from the written English.

The primary paid classifier made errors on 0/420 agreements, 6/440 marked conflicts and 133/289 unmarked conflicts. On the lexical challenge, every one of 147 status reversals collapsed to the same trained trigram feature vector. Pair answered just 6/32 there, with zero mistakes among those six. On the harder route mesh it answered 11/32 and made four mistakes. Neither challenge inherits the primary statistical guarantee. On the decision-changing pairs both answers were correct for 8/32 groups, and on the renaming pairs for 14/32 groups.

## Verification ledger

All paths in this table are under the ignored `runs/` directory. The [index](../manifest.json) lists the published report files and identifies their runs. The underlying raw files can be regenerated with the [reproduction guide](../../REPRODUCE.md). Counts include stress strata, sensitivities, score controls and multiple seeds. There are 256 primary test groups per fit. The shared exact ledger counts once. Across the five noisy experiments, all 120,000 online decisions matched replay. They include 61,821 proofs and 58,179 abstentions. The same workflow contributes to multiple systems.

| Directory | Run ID | Noisy traces | Potential prefixes | Online decisions | Proofs / abstentions |
| --- | --- | ---: | ---: | ---: | ---: |
| `hard-pilot-local` | `hard-pilot-local-a2f32a089f09` | 26,523 | 120,802 | 24,096 | 12,974 / 11,122 |
| `bridge-pilot-local` | `bridge-pilot-local-a940730a9ada` | 26,523 | 120,802 | 24,096 | 22,416 / 1,680 |
| `familiar-pilot-local` | `familiar-pilot-local-a81c90c4bb62` | 26,523 | 120,802 | 24,096 | 10,868 / 13,228 |
| `hard-pilot-sim` | `hard-pilot-simulated-9e062342614f` | 25,830 | 118,010 | 24,384 | 8,455 / 15,929 |
| `hard-pilot-encoder` | `hard-pilot-encoder-18044d5d0832` | 25,158 | 115,142 | 23,328 | 7,108 / 16,220 |

- The exact grid covered 1,568 graph settings, 339,664 decisions and 72,824 distinct proof records within settings. The separate 400-graph audit checked 6,780 subsets and 1,200 proposals, and rejected 6,084 altered proofs. A [second implementation](../../papers/check_exact_choices.py) enumerated paths and reconstructed 298,539 purchases over 131,090 exact decisions for the two value rules, pair, entropy and optimal search. Its [price results](checks/exact-choices.json) agree in all 1,056 seed 11 settings. Step counts include visits shared by different assignments. This checker also rejected 80 in-memory changes to queries, exits, costs and the optimum.
- The offline verifier uses a second path enumerator for proof validity and also replays the policies. Separately, `check_primary.py` reconstructs cutoffs, first exits and bootstrap statistics through direct world evaluation. `check_acquisition.py` computes test choices from observed estimates and a validation fit, without importing the study package. These checks cover the three additional selectors on seed 11's calibration, test and mesh traces.
- The clean copies change the Python hash seed and use an isolated environment on the same machine. All 12 deterministic files matched byte for byte in the local repeat `hard-pilot-local-824141bca7c6` and the simulation repeat `hard-pilot-simulated-f7a4191a0af6`. Local pair averaged 1.213 ms against 0.960 ms for batch-all on the repeat, again 26% longer. IDs and timings are outside the deterministic comparison.
- Ruff, mypy, 45 pytest tests and 12 subtests passed. The 10-test standard-library subset also passed. These were local checks on the pilot source. They do not establish independent scientific replication. No pretrained causal language model was evaluated.

## How stable was the encoder timing?

The original frozen run included two unusually slow requests. Pair took 3,605.579 ms on `ecc4900e940e61917588f474` and entropy took 4,661.577 ms on `97903953adc428994ee09d4b`. Most of that time was in the paid reader. The cause is unknown. Both observations remain in the results.

The [additional timing check](../../papers/TIMING_CHECK.md) used the same test inputs and original fitted pipeline. It reduced the comparison to six methods, changed the randomized order within requests and verified all 1,536 decisions against their saved prefixes and proofs. The 30 warm-up calls used validation inputs. These are separate same-machine measurements. Positive differences mean the indicated policy finished sooner than batch-all.

| Run | Method | Mean ms | p50 ms | p95 ms | Maximum ms | Batch mean minus method, ms [95% interval] |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Original | Pair | 50.195 | 43.470 | 79.852 | 3,605.579 | 11.352 [−19.778, 29.506] |
| Original | Entropy | 55.485 | 43.677 | 81.448 | 4,661.577 | 6.062 [−32.511, 28.165] |
| Original | One-step value | 39.821 | 41.307 | 84.548 | 560.698 | 21.725 [15.048, 28.102] |
| Original | Two-step value | 37.520 | 45.498 | 78.194 | 182.911 | 24.027 [19.122, 29.541] |
| Original | Expected margin | 40.219 | 40.303 | 80.532 | 1,023.812 | 21.328 [11.238, 29.609] |
| Original | Batch-all | 61.547 | 56.586 | 104.087 | 404.927 | Reference |
| Repeat | Pair | 49.050 | 56.235 | 110.839 | 128.915 | 29.093 [24.363, 34.045] |
| Repeat | Entropy | 48.902 | 54.641 | 112.219 | 124.453 | 29.241 [24.485, 34.070] |
| Repeat | One-step value | 49.842 | 54.240 | 113.098 | 132.228 | 28.300 [23.425, 33.202] |
| Repeat | Two-step value | 49.697 | 56.205 | 110.543 | 122.034 | 28.446 [23.720, 33.330] |
| Repeat | Expected margin | 49.106 | 52.183 | 113.112 | 127.165 | 29.036 [24.266, 33.969] |
| Repeat | Batch-all | 78.142 | 78.290 | 110.439 | 127.338 | Reference |

Pair saved an estimated 18.44% [−32.56%, 46.42%] of batch time in the original and 37.23% [31.08%, 43.70%] in the repeat. Its mean time changed little, but its median increased and the batch control also slowed. Its 105 answers included 15 errors, while the batched reader returned 47 answers with 11 errors. The operating points differ. These timings do not demonstrate an efficiency gain at equal quality.

[Both sets of statistics](checks/encoder-timing.json) · [Timing replay code](../../papers/repeat_timing.py) · [Original per-method timing](../hard-pilot-encoder/latency.csv)

## Reproduction

[Start with the main pilot](../../README.md#reproduce-the-study) or follow the [complete instructions](../../REPRODUCE.md) for the controls and source-level checks. The timings here are the recorded observations. New timings and run IDs will differ.

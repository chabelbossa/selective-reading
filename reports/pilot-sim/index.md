# Selective reading | simulated | pilot

Exploratory local evidence. Run `pilot-simulated-1d97b7da3e0b`, 2026-12-16 UTC. The primary comparison uses seed 11 and 256 held-out groups. Each request counts, including abstentions.

Pair separation spent **1806** acquisition units and entropy spent **1839**. The estimated saving was **1.79%** with a paired 95% interval of [-1.91%, 5.70%]. Pair answered 108 requests and got 14 wrong. Entropy answered 99 and got 11 wrong.

![Paid price versus coverage for each policy](cost-coverage.svg)

## Paired primary comparison

Graph-level percentile bootstrap with 2,000 resamples. All intervals condition on the fitted readers, selector and calibration set. Positive savings favor pair. Differences in coverage and bad returns subtract entropy from pair.

| Measure | Estimate | 95% interval | Undefined draws |
| --- | ---: | ---: | ---: |
| Price saved per request | 0.129 | [-0.137, 0.410] | 0 |
| Price saved | 1.79% | [-1.91%, 5.70%] | 0 |
| Reads saved per request | 0.066 | [-0.047, 0.188] | 0 |
| Reads saved | 1.80% | [-1.29%, 4.95%] | 0 |
| Coverage difference | 3.52% | [0.00%, 7.03%] | 0 |
| Marginal error difference | 1.17% | [-1.17%, 3.52%] | 0 |

Pair cost less on 34 and more on 24 of 256 requests. Both methods answered 92. On that selection-biased subset the mean prices were 3.641 and 3.717, respectively.

## Operating points

Wilson intervals describe individual rates. The rank argument concerns marginal bad returns across calibration and future episodes. It gives no guarantee for errors among answers, shifted groups or one fitted threshold.

| Policy | A / N | F | Coverage | F / N | F / A | Correct / N | Price | Reads | Paid calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair separation | 108/256 | 14 | 42.19% | 5.47% | 12.96% | 36.72% | 7.055 | 3.629 | 3.629 |
| Entropy / price | 99/256 | 11 | 38.67% | 4.30% | 11.11% | 34.38% | 7.184 | 3.695 | 3.695 |
| Path first | 103/256 | 11 | 40.23% | 4.30% | 10.68% | 35.94% | 7.152 | 3.645 | 3.645 |
| Region pairs | 107/256 | 14 | 41.80% | 5.47% | 13.08% | 36.33% | 7.055 | 3.633 | 3.633 |
| Random | 93/256 | 15 | 36.33% | 5.86% | 16.13% | 30.47% | 7.703 | 3.867 | 3.867 |
| MLP ranker | 101/256 | 10 | 39.45% | 3.91% | 9.90% | 35.55% | 7.176 | 3.664 | 3.664 |
| Linear ranker | 104/256 | 14 | 40.62% | 5.47% | 13.46% | 35.16% | 7.258 | 3.723 | 3.723 |
| Read all | 117/256 | 15 | 45.70% | 5.86% | 12.82% | 39.84% | 9.133 | 4.574 | 1.000 |
| Cheap only | 88/256 | 16 | 34.38% | 6.25% | 18.18% | 28.12% | 0.000 | 0.000 | 0.000 |

| Policy | Coverage 95% | Marginal 95% | Conditional 95% | Unavailable | False no-plan | Excess |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair separation | [36.30%, 48.31%] | [3.29%, 8.97%] | [7.88%, 20.59%] | 8 | 4 | 2 |
| Entropy / price | [32.92%, 44.76%] | [2.42%, 7.53%] | [6.32%, 18.81%] | 5 | 5 | 1 |
| Read all | [39.71%, 51.82%] | [3.58%, 9.44%] | [7.93%, 20.08%] | 10 | 4 | 1 |
| Cheap only | [28.83%, 40.39%] | [3.88%, 9.91%] | [11.51%, 27.51%] | 9 | 4 | 3 |

Forced-answer error at the cheap prefix was 27.34%. After all paid readings it was 13.28%. The forced controls do not use a calibrated exit. The CSV retains regret histograms, invalid counts and full accounting.

## Calibration and score controls

The primary cutoff is rank 190 of 199 at nominal risk 0.05. Scores below are fractions of the integer grid. Strict exceedance is required. Each selector has its own trajectory maximum. The world and decision rules both compare the proposal margin to their respective cutoff. The confidence rule checks only a representative world.

| Selector | Rule | Cutoff | Price | Coverage | F / N | F / A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| pair | decision | 0.590913 | 7.055 | 42.19% | 5.47% | 12.96% |
| pair | world | 0.671017 | 8.027 | 24.61% | 2.34% | 9.52% |
| pair | confidence | 0.884609 | 7.234 | 23.83% | 4.69% | 19.67% |
| entropy | decision | 0.626584 | 7.184 | 38.67% | 4.30% | 11.11% |
| entropy | world | 0.688196 | 8.016 | 23.44% | 3.91% | 16.67% |
| entropy | confidence | 0.873100 | 7.309 | 25.00% | 4.69% | 18.75% |

Against its own world rule, pair used fewer reads on 43 cases, more on 0 and returned 45 additional answers. The full calibration trajectories for pair represent 852 paid items and 1711 acquisition units. Offline replay shares predictions. Deployment totals exclude training and calibration. Add the fixed calibration price divided by the intended deployment volume for amortized cost.

## Exact experiment

Each graph receives equal weight after averaging over its valid worlds. The 256 test graphs contain 6556 valid worlds. The full E grid replayed 288,464 decisions across all settings. Pair saved 22.81% relative to entropy, with interval [20.16%, 25.42%].

| Selector | Mean price | Mean reads | Excess price over DP |
| --- | ---: | ---: | ---: |
| Entropy / price | 5.181 | 2.940 | 1.883 |
| Linear ranker | 3.657 | 2.016 | 0.359 |
| One step | 3.493 | 1.891 | 0.195 |
| MLP ranker | 3.548 | 1.861 | 0.249 |
| Exact DP | 3.298 | 1.729 | 0.000 |
| Pair separation | 3.999 | 2.363 | 0.701 |
| Path first | 3.680 | 1.842 | 0.381 |
| Random | 5.828 | 2.937 | 2.530 |
| Read all | 9.133 | 4.574 | 5.834 |
| Region pairs | 4.017 | 2.375 | 0.719 |

The cheapest path in the union graph underestimated the joint minimum on 36 graphs. 130 paths used individually possible edges that could never coexist. 96 sampled assignments had no plan, 206 graphs had mixed reachability and 1 sampled assignments had ties. The pairwise region baseline omits higher-order overlaps.

## Training and perception

Artificial errors only. Cheap and paid flip probabilities are 0.20 and 0.08. The correlated stratum adds a shared 0.15 flip event. Timing here measures retrieval and planner work only.

| Seed | Reader | Items | Accuracy | Brier | ECE | Fixes | Breaks | ms / batch |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 11 | cheap | 1171 | 80.36% | 0.173 | 0.105 | n/a | n/a | n/a |
| 11 | paid | 1171 | 91.97% | 0.098 | 0.128 | 212 | 76 | n/a |
| 23 | cheap | 1171 | 78.05% | 0.189 | 0.118 | n/a | n/a | n/a |
| 23 | paid | 1171 | 91.72% | 0.097 | 0.112 | 239 | 79 | n/a |
| 47 | cheap | 1171 | 80.61% | 0.175 | 0.113 | n/a | n/a | n/a |
| 47 | paid | 1171 | 90.95% | 0.097 | 0.098 | 211 | 90 | n/a |

Acquisition training used 11,972 E states and 29,438 actions. 682 states had multiple optimal actions. The linear scorer has 13 parameters and the MLP has 225. Applying these rankers to N is a transfer test. Reader calibration uses ten equal-width probability bins. Fixes and breaks compare every potential paid label to the cheap label, with a positive prediction at 0.5.

## Seed and sensitivity checks

The same groups recur across seeds and variants. Each changed pipeline gets a fresh calibration. Epsilon is in execution credits.

| Seed / variant | Saving | 95% interval | Reads saved | Pair coverage | Pair F / N | Entropy coverage | Entropy F / N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 11/base | 1.79% | [-1.91%, 5.70%] | 1.80% | 42.19% | 5.47% | 38.67% | 4.30% |
| 11/epsilon1 | 5.93% | [1.87%, 9.83%] | 5.81% | 45.31% | 6.64% | 38.67% | 4.30% |
| 11/epsilon3 | 1.05% | [-2.88%, 4.98%] | 0.97% | 42.97% | 5.08% | 40.62% | 4.69% |
| 11/unit | -5.35% | [-9.18%, -1.78%] | -5.35% | 34.77% | 3.91% | 38.67% | 5.86% |
| 23/base | -0.38% | [-3.84%, 3.09%] | 0.32% | 39.84% | 3.12% | 38.67% | 3.52% |
| 47/base | 10.54% | [6.44%, 14.65%] | 8.95% | 51.17% | 4.30% | 33.59% | 4.30% |

## Single-request timing

Randomized blocks use warmed readers, a fresh solver and no prediction cache in live runs. Means include initial perception, paid batches, scheduling, graph work, proof production and checking for answers, and output encoding. P95 is withheld below 100 samples, P99 below 1,000. Component columns show mean milliseconds. Simulated lookup has no model latency interpretation.

| Policy | Mean ms | P50 | P95 | Cheap | Paid | Propose | Schedule | Check | Requests/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair separation | 0.498 | 0.413 | 1.135 | 0.001 | 0.001 | 0.149 | 0.097 | 0.078 | 2008.618 |
| Entropy / price | 0.408 | 0.344 | 0.871 | 0.001 | 0.001 | 0.150 | 0.017 | 0.071 | 2450.483 |
| Path first | 0.428 | 0.363 | 0.948 | 0.001 | 0.001 | 0.148 | 0.033 | 0.075 | 2334.409 |
| Region pairs | 1.193 | 0.558 | 4.348 | 0.001 | 0.001 | 0.150 | 0.790 | 0.079 | 838.280 |
| Random | 0.403 | 0.338 | 0.903 | 0.001 | 0.001 | 0.154 | 0.012 | 0.068 | 2483.160 |
| MLP ranker | 0.630 | 0.540 | 1.304 | 0.001 | 0.001 | 0.153 | 0.234 | 0.071 | 1587.855 |
| Linear ranker | 0.521 | 0.427 | 1.099 | 0.001 | 0.001 | 0.154 | 0.117 | 0.077 | 1920.257 |
| Read all | 0.300 | 0.257 | 0.809 | 0.001 | 0.001 | 0.036 | 0.000 | 0.092 | 3327.939 |
| Cheap only | 0.250 | 0.208 | 0.687 | 0.001 | 0.000 | 0.036 | 0.000 | 0.061 | 3996.217 |

Peak process RSS for the whole run was 86.328 MiB. This includes training and analysis. Energy is unavailable. Setup and training times are separate in the summary. Timing covers one CPU process at concurrency one.

## Planning targets

These descriptive checks do not establish noninferiority. Eligibility here uses observed coverage at least 90% and marginal error at most 5%. Timing comparisons use the base decision controls.

| Target | Observed |
| --- | ---: |
| At least 30% fewer paid items | 1.80% |
| At least 90% coverage | 42.19% |
| Coverage difference at least -2 points | 3.52% |
| At most 5% marginal error | 5.47% |
| Marginal difference at most +1 point | 1.17% |
| At least 20% faster | No eligible live baseline |

## Cases for inspection

- Replay bad with `python -m aletheia replay --run runs/pilot-sim --case ea3e33bdf9f51cc528089270`.
- Replay loss with `python -m aletheia replay --run runs/pilot-sim --case a0f502158fc635cee75c4598`.
- Replay paid success with `python -m aletheia replay --run runs/pilot-sim --case 78b2eb5b57d9333b04452e29`.

Replace the example run directory with the actual directory used. Examples minimize fact count, then world, vertex and edge counts within the primary test cases. Missing example categories had no match. The separate two-fact tied example is available through `demo --fixture overlap`.

## Challenge and leakage audit

These out-of-distribution rows carry no transferred risk guarantee. Paired success requires two correct answers. A wrong relation means no decision change when required or an unexpected change under renaming, among jointly answered pairs.

| Stratum | Policy | N | Price | Coverage | F / N | F / A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| concentrated | pair | 32 | 7.875 | 18.75% | 6.25% | 33.33% |
| concentrated | entropy | 32 | 8.000 | 15.62% | 6.25% | 40.00% |
| correlated | pair | 32 | 7.375 | 43.75% | 18.75% | 42.86% |
| correlated | entropy | 32 | 7.406 | 43.75% | 18.75% | 42.86% |
| dense | pair | 32 | 4.906 | 53.12% | 0.00% | 0.00% |
| dense | entropy | 32 | 5.062 | 53.12% | 0.00% | 0.00% |
| large | pair | 32 | 7.469 | 37.50% | 0.00% | 0.00% |
| large | entropy | 32 | 7.750 | 31.25% | 0.00% | 0.00% |
| novel | pair | 32 | 7.531 | 37.50% | 9.38% | 25.00% |
| novel | entropy | 32 | 7.156 | 37.50% | 6.25% | 16.67% |

| Pairs | Policy | Groups | Both answered | Both correct | Wrong relation / both |
| --- | ---: | ---: | ---: | ---: | ---: |
| change | pair | 32 | 18.75% | 12.50% | 0.00% |
| change | entropy | 32 | 15.62% | 9.38% | 0.00% |
| invariant | pair | 32 | 34.38% | 31.25% | 0.00% |
| invariant | entropy | 32 | 40.62% | 37.50% | 0.00% |

The following add-one count probes train on training groups only. Each cell is test accuracy. Word counts may convey genuine label information. A low score does not rule out other shortcuts.

| Probe | Fact bit | Reachable |
| --- | ---: | ---: |
| bag | 50.90% | 59.38% |
| degrees | 48.08% | 60.94% |
| edges | 49.36% | 55.47% |
| format | 46.80% | 57.81% |
| length | 52.01% | 52.73% |
| lines | 44.92% | 62.50% |
| name | 49.79% | 61.72% |
| positions | 49.79% | 48.44% |
| price | 50.13% | 62.50% |
| template | 49.53% | 62.89% |
| Prevalence | 47.65% | 62.50% |
| Train majority | 47.65% | 62.50% |

## Provenance and limits

Generated groups total 871. Counts by split are `{"calibration":199,"change":64,"concentrated":32,"correlated":32,"dense":32,"invariant":64,"large":32,"novel":32,"test":256,"train":128,"validation":64}`. Generator rejections are `{"no_disjoint_one_bit_flip":3}`. Training, validation, calibration and test use 128, 64, 199 and 256 groups respectively.

The bounded audit compared 400 additional graphs and rejected 5,994 altered proofs. Across mixed settings, 18,432 online prefixes matched replay. An internally valid proof can omit the real world. The stopping guarantee assumes exchangeability and a frozen pipeline. The generator and short notices limit external validity. No energy counter, GPU benchmark or external replication is available.

The pilots use overlapping decision regions, established in [Javdani et al.](https://proceedings.mlr.press/v33/javdani14.html), and an episode maximum related to [selection-safe early exits](https://arxiv.org/abs/2610.20773). The pair-cut and path-first selectors are simplified controls. No priority or approximation claim is made.

Source `3f831a48610171c2a73ebeaa720015ca053d35534d43d9e6dcf805815651a0b1`. Semantic digest `135b07f4633db78a0d5afda1dce9d698c3ca9e41a0aec8f4d4bdb7d4111decb9`. Bundle index `a54c34533cb3523206fbc5ae71701eb570fcfece778922c91eec5aee98b8501e`. Use the separate verify command for a full semantic replay. The report checks file integrity before reading stored summaries.

[All operating points](operating.csv) · [Exact settings](exact.csv) · [Challenges](challenges.csv) · [Timing components](latency.csv) · [Thresholds](thresholds.csv) · [Summary](summary.json)

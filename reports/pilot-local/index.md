# Selective reading | local | pilot

Exploratory local evidence. Run `pilot-local-0c12b92c5822`, 2026-12-16 UTC. The primary comparison uses seed 11 and 256 held-out groups. Each request counts, including abstentions.

Pair separation spent **966** acquisition units and entropy spent **1264**. The estimated saving was **23.58%** with a paired 95% interval of [19.76%, 27.43%]. Pair answered 256 requests and got 13 wrong. Entropy answered 256 and got 15 wrong.

![Paid price versus coverage for each policy](cost-coverage.svg)

## Paired primary comparison

Graph-level percentile bootstrap with 2,000 resamples. All intervals condition on the fitted readers, selector and calibration set. Positive savings favor pair. Differences in coverage and bad returns subtract entropy from pair.

| Measure | Estimate | 95% interval | Undefined draws |
| --- | ---: | ---: | ---: |
| Price saved per request | 1.164 | [0.945, 1.395] | 0 |
| Price saved | 23.58% | [19.76%, 27.43%] | 0 |
| Reads saved per request | 0.613 | [0.504, 0.723] | 0 |
| Reads saved | 21.54% | [18.07%, 25.00%] | 0 |
| Coverage difference | 0.00% | [0.00%, 0.00%] | 0 |
| Marginal error difference | -0.78% | [-3.12%, 1.56%] | 0 |

Pair cost less on 114 and more on 13 of 256 requests. Both methods answered 256. On that selection-biased subset the mean prices were 3.773 and 4.938, respectively.

## Operating points

Wilson intervals describe individual rates. The rank argument concerns marginal bad returns across calibration and future episodes. It gives no guarantee for errors among answers, shifted groups or one fitted threshold.

| Policy | A / N | F | Coverage | F / N | F / A | Correct / N | Price | Reads | Paid calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair separation | 256/256 | 13 | 100.00% | 5.08% | 5.08% | 94.92% | 3.773 | 2.234 | 2.234 |
| Entropy / price | 256/256 | 15 | 100.00% | 5.86% | 5.86% | 94.14% | 4.938 | 2.848 | 2.848 |
| Path first | 256/256 | 13 | 100.00% | 5.08% | 5.08% | 94.92% | 3.879 | 2.004 | 2.004 |
| Region pairs | 256/256 | 14 | 100.00% | 5.47% | 5.47% | 94.53% | 3.844 | 2.277 | 2.277 |
| Random | 256/256 | 17 | 100.00% | 6.64% | 6.64% | 93.36% | 5.652 | 2.828 | 2.828 |
| MLP ranker | 256/256 | 6 | 100.00% | 2.34% | 2.34% | 97.66% | 3.590 | 1.895 | 1.895 |
| Linear ranker | 256/256 | 12 | 100.00% | 4.69% | 4.69% | 95.31% | 3.562 | 1.953 | 1.953 |
| Read all | 256/256 | 0 | 100.00% | 0.00% | 0.00% | 100.00% | 9.133 | 4.574 | 1.000 |
| Cheap only | 41/256 | 10 | 16.02% | 3.91% | 24.39% | 12.11% | 0.000 | 0.000 | 0.000 |

| Policy | Coverage 95% | Marginal 95% | Conditional 95% | Unavailable | False no-plan | Excess |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair separation | [98.52%, 100.00%] | [2.99%, 8.49%] | [2.99%, 8.49%] | 9 | 4 | 0 |
| Entropy / price | [98.52%, 100.00%] | [3.58%, 9.44%] | [3.58%, 9.44%] | 11 | 3 | 1 |
| Read all | [98.52%, 100.00%] | [0.00%, 1.48%] | [0.00%, 1.48%] | 0 | 0 | 0 |
| Cheap only | [12.03%, 21.01%] | [2.14%, 7.04%] | [13.83%, 39.34%] | 7 | 2 | 1 |

Forced-answer error at the cheap prefix was 51.56%. After all paid readings it was 0.00%. The forced controls do not use a calibrated exit. The CSV retains regret histograms, invalid counts and full accounting.

## Calibration and score controls

The primary cutoff is rank 190 of 199 at nominal risk 0.05. Scores below are fractions of the integer grid. Strict exceedance is required. Each selector has its own trajectory maximum. The world and decision rules both compare the proposal margin to their respective cutoff. The confidence rule checks only a representative world.

| Selector | Rule | Cutoff | Price | Coverage | F / N | F / A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| pair | decision | 0.126351 | 3.773 | 100.00% | 5.08% | 5.08% |
| pair | world | 0.176868 | 4.148 | 100.00% | 0.00% | 0.00% |
| pair | confidence | 1.000000 | 8.594 | 0.00% | 0.00% | n/a |
| entropy | decision | 0.149790 | 4.938 | 100.00% | 5.86% | 5.86% |
| entropy | world | 0.215800 | 5.277 | 100.00% | 1.17% | 1.17% |
| entropy | confidence | 1.000000 | 8.594 | 0.00% | 0.00% | n/a |

Against its own world rule, pair used fewer reads on 30 cases, more on 0 and returned 0 additional answers. The full calibration trajectories for pair represent 852 paid items and 1711 acquisition units. Offline replay shares predictions. Deployment totals exclude training and calibration. Add the fixed calibration price divided by the intended deployment volume for amortized cost.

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

Local CPU models trained on synthetic notices. Cheap uses unigram naive Bayes. The paid model is a 24-unit tanh network on counts through trigrams. Bigram logistic regression is a separate paid control. Only temperature uses validation labels. There is no generative LLM in this measurement.

| Seed | Reader | Items | Accuracy | Brier | ECE | Fixes | Breaks | ms / batch |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 11 | bigram | 1171 | 97.18% | 0.024 | 0.017 | 549 | 7 | 0.036 |
| 11 | cheap | 1171 | 50.90% | 0.253 | 0.034 | n/a | n/a | 0.024 |
| 11 | paid | 1171 | 100.00% | 0.000 | 0.000 | 575 | 0 | 0.081 |
| 23 | bigram | 1171 | 96.33% | 0.024 | 0.016 | 541 | 9 | 0.035 |
| 23 | cheap | 1171 | 50.90% | 0.253 | 0.034 | n/a | n/a | 0.024 |
| 23 | paid | 1171 | 100.00% | 0.000 | 0.000 | 575 | 0 | 0.080 |
| 47 | bigram | 1171 | 96.58% | 0.024 | 0.015 | 545 | 10 | 0.034 |
| 47 | cheap | 1171 | 50.90% | 0.253 | 0.034 | n/a | n/a | 0.023 |
| 47 | paid | 1171 | 100.00% | 0.000 | 0.000 | 575 | 0 | 0.079 |

Acquisition training used 11,972 E states and 29,438 actions. 682 states had multiple optimal actions. The linear scorer has 13 parameters and the MLP has 225. Applying these rankers to N is a transfer test. Reader calibration uses ten equal-width probability bins. Fixes and breaks compare every potential paid label to the cheap label, with a positive prediction at 0.5.

## Seed and sensitivity checks

The same groups recur across seeds and variants. Each changed pipeline gets a fresh calibration. Epsilon is in execution credits.

| Seed / variant | Saving | 95% interval | Reads saved | Pair coverage | Pair F / N | Entropy coverage | Entropy F / N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 11/base | 23.58% | [19.76%, 27.43%] | 21.54% | 100.00% | 5.08% | 100.00% | 5.86% |
| 11/bigram | 19.51% | [15.89%, 22.96%] | 17.72% | 98.44% | 4.30% | 98.05% | 5.08% |
| 11/epsilon1 | 23.87% | [19.91%, 27.80%] | 21.79% | 100.00% | 5.08% | 100.00% | 5.86% |
| 11/epsilon3 | 24.81% | [20.58%, 28.94%] | 22.76% | 100.00% | 6.25% | 100.00% | 6.64% |
| 11/unit | 41.49% | [37.55%, 45.25%] | 41.49% | 100.00% | 3.12% | 100.00% | 3.91% |
| 23/base | 23.58% | [19.76%, 27.43%] | 21.54% | 100.00% | 5.08% | 100.00% | 5.86% |
| 47/base | 23.58% | [19.76%, 27.43%] | 21.54% | 100.00% | 5.08% | 100.00% | 5.86% |

## Single-request timing

Randomized blocks use warmed readers, a fresh solver and no prediction cache in live runs. Means include initial perception, paid batches, scheduling, graph work, proof production and checking for answers, and output encoding. P95 is withheld below 100 samples, P99 below 1,000. Component columns show mean milliseconds. Simulated lookup has no model latency interpretation.

| Policy | Mean ms | P50 | P95 | Cheap | Paid | Propose | Schedule | Check | Requests/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair separation | 0.701 | 0.560 | 1.458 | 0.030 | 0.058 | 0.114 | 0.071 | 0.210 | 1425.618 |
| Entropy / price | 0.688 | 0.625 | 1.360 | 0.030 | 0.073 | 0.136 | 0.015 | 0.211 | 1453.411 |
| Path first | 0.635 | 0.554 | 1.216 | 0.030 | 0.052 | 0.107 | 0.019 | 0.209 | 1575.933 |
| Region pairs | 1.454 | 0.748 | 4.462 | 0.030 | 0.061 | 0.119 | 0.810 | 0.214 | 687.640 |
| Random | 0.681 | 0.591 | 1.353 | 0.030 | 0.073 | 0.134 | 0.010 | 0.212 | 1467.657 |
| MLP ranker | 0.757 | 0.621 | 1.590 | 0.030 | 0.050 | 0.103 | 0.149 | 0.208 | 1321.779 |
| Linear ranker | 0.688 | 0.574 | 1.490 | 0.030 | 0.051 | 0.106 | 0.076 | 0.208 | 1453.348 |
| Read all | 0.600 | 0.580 | 1.023 | 0.030 | 0.089 | 0.038 | 0.000 | 0.219 | 1667.467 |
| Cheap only | 0.235 | 0.206 | 0.468 | 0.030 | 0.000 | 0.037 | 0.000 | 0.026 | 4259.874 |

Pair took 1.17 times the mean full-batch latency. Different coverage and reliability can make a timing comparison unsuitable for deployment.

| Pair versus | Mean time saved | Paired 95% interval | Faster blocks |
| --- | ---: | ---: | ---: |
| Cheap only | -198.81% | [-217.57%, -180.05%] | 8 |
| Entropy / price | -1.95% | [-3.55%, -0.34%] | 99 |
| Linear ranker | -1.95% | [-3.72%, -0.31%] | 135 |
| MLP ranker | 7.28% | [5.55%, 8.96%] | 191 |
| Path first | -10.54% | [-12.83%, -8.30%] | 68 |
| Random | -2.95% | [-5.22%, -0.68%] | 117 |
| Read all | -16.96% | [-20.00%, -14.00%] | 75 |
| Region pairs | 51.77% | [46.53%, 56.61%] | 225 |

Intervals resample randomized blocks. They exclude changes in device, workload and training. The measured per-invocation means below group real paid calls by batch size in the primary base decision runs.

| Paid items per call | Invocations | Mean ms |
| --- | ---: | ---: |
| 1 | 4106 | 0.026 |
| 3 | 64 | 0.060 |
| 4 | 47 | 0.079 |
| 5 | 79 | 0.097 |
| 6 | 66 | 0.115 |

Peak process RSS for the whole run was 100.578 MiB. This includes training and analysis. Energy is unavailable. Setup and training times are separate in the summary. Timing covers one CPU process at concurrency one.

## Planning targets

These descriptive checks do not establish noninferiority. Eligibility here uses observed coverage at least 90% and marginal error at most 5%. Timing comparisons use the base decision controls.

| Target | Observed |
| --- | ---: |
| At least 30% fewer paid items | 21.54% |
| At least 90% coverage | 100.00% |
| Coverage difference at least -2 points | 0.00% |
| At most 5% marginal error | 5.08% |
| Marginal difference at most +1 point | -0.78% |
| At least 20% faster than Read all | -16.96% |

## Cases for inspection

- Replay bad with `python -m aletheia replay --run runs/pilot-local --case 43185290824b2d2cd9854302`.
- Replay loss with `python -m aletheia replay --run runs/pilot-local --case 01c125b827e0007603e98a28`.
- Replay paid success with `python -m aletheia replay --run runs/pilot-local --case 78b2eb5b57d9333b04452e29`.

Replace the example run directory with the actual directory used. Examples minimize fact count, then world, vertex and edge counts within the primary test cases. Missing example categories had no match. The separate two-fact tied example is available through `demo --fixture overlap`.

## Challenge and leakage audit

These out-of-distribution rows carry no transferred risk guarantee. Paired success requires two correct answers. A wrong relation means no decision change when required or an unexpected change under renaming, among jointly answered pairs.

| Stratum | Policy | N | Price | Coverage | F / N | F / A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| concentrated | pair | 32 | 4.000 | 100.00% | 3.12% | 3.12% |
| concentrated | entropy | 32 | 5.344 | 100.00% | 6.25% | 6.25% |
| dense | pair | 32 | 1.594 | 100.00% | 0.00% | 0.00% |
| dense | entropy | 32 | 2.094 | 100.00% | 3.12% | 3.12% |
| large | pair | 32 | 3.844 | 100.00% | 3.12% | 3.12% |
| large | entropy | 32 | 4.906 | 100.00% | 3.12% | 3.12% |
| novel | pair | 32 | 5.188 | 78.12% | 37.50% | 48.00% |
| novel | entropy | 32 | 6.500 | 75.00% | 37.50% | 50.00% |

| Pairs | Policy | Groups | Both answered | Both correct | Wrong relation / both |
| --- | ---: | ---: | ---: | ---: | ---: |
| change | pair | 32 | 100.00% | 84.38% | 12.50% |
| change | entropy | 32 | 100.00% | 87.50% | 12.50% |
| invariant | pair | 32 | 100.00% | 93.75% | 6.25% |
| invariant | entropy | 32 | 100.00% | 87.50% | 9.38% |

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

Generated groups total 839. Counts by split are `{"calibration":199,"change":64,"concentrated":32,"dense":32,"invariant":64,"large":32,"novel":32,"test":256,"train":128,"validation":64}`. Generator rejections are `{"no_disjoint_one_bit_flip":3}`. Training, validation, calibration and test use 128, 64, 199 and 256 groups respectively.

The bounded audit compared 400 additional graphs and rejected 5,994 altered proofs. Across mixed settings, 18,432 online prefixes matched replay. An internally valid proof can omit the real world. The stopping guarantee assumes exchangeability and a frozen pipeline. The generator and short notices limit external validity. No energy counter, GPU benchmark or external replication is available.

The pilots use overlapping decision regions, established in [Javdani et al.](https://proceedings.mlr.press/v33/javdani14.html), and an episode maximum related to [selection-safe early exits](https://arxiv.org/abs/2610.20773). The pair-cut and path-first selectors are simplified controls. No priority or approximation claim is made.

Source `3f831a48610171c2a73ebeaa720015ca053d35534d43d9e6dcf805815651a0b1`. Semantic digest `bdc12d9fbf272b3ae86722c83c066c5e122b0ef1c772ad86e44b428c52f5f594`. Bundle index `0756d02404526abdf179b6311fca0fac2b90d09bc751a090512ff93d7d961073`. Use the separate verify command for a full semantic replay. The report checks file integrity before reading stored summaries.

[All operating points](operating.csv) · [Exact settings](exact.csv) · [Challenges](challenges.csv) · [Timing components](latency.csv) · [Thresholds](thresholds.csv) · [Summary](summary.json)

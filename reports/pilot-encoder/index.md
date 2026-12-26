# Selective reading | encoder | pilot

Exploratory local evidence. Run `pilot-encoder-1cef6465b5a5`, 2026-12-16 UTC. The primary comparison uses seed 11 and 256 held-out groups. Each request counts, including abstentions.

Pair separation spent **2062** acquisition units and entropy spent **2048**. The estimated saving was **-0.68%** with a paired 95% interval of [-1.64%, 0.00%]. Pair answered 37 requests and got 7 wrong. Entropy answered 39 and got 8 wrong.

![Paid price versus coverage for each policy](cost-coverage.svg)

## Paired primary comparison

Graph-level percentile bootstrap with 2,000 resamples. All intervals condition on the fitted readers, selector and calibration set. Positive savings favor pair. Differences in coverage and bad returns subtract entropy from pair.

| Measure | Estimate | 95% interval | Undefined draws |
| --- | ---: | ---: | ---: |
| Price saved per request | -0.055 | [-0.129, 0.000] | 0 |
| Price saved | -0.68% | [-1.64%, 0.00%] | 0 |
| Reads saved per request | -0.023 | [-0.059, 0.000] | 0 |
| Reads saved | -0.58% | [-1.50%, 0.00%] | 0 |
| Coverage difference | -0.78% | [-1.95%, 0.00%] | 0 |
| Marginal error difference | -0.39% | [-1.17%, 0.00%] | 0 |

Pair cost less on 0 and more on 3 of 256 requests. Both methods answered 37. On that selection-biased subset the mean prices were 0.486 and 0.405, respectively.

## Operating points

Wilson intervals describe individual rates. The rank argument concerns marginal bad returns across calibration and future episodes. It gives no guarantee for errors among answers, shifted groups or one fitted threshold.

| Policy | A / N | F | Coverage | F / N | F / A | Correct / N | Price | Reads | Paid calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair separation | 37/256 | 7 | 14.45% | 2.73% | 18.92% | 11.72% | 8.055 | 4.043 | 4.043 |
| Entropy / price | 39/256 | 8 | 15.23% | 3.12% | 20.51% | 12.11% | 8.000 | 4.020 | 4.020 |
| Path first | 38/256 | 9 | 14.84% | 3.52% | 23.68% | 11.33% | 7.996 | 4.020 | 4.020 |
| Region pairs | 38/256 | 7 | 14.84% | 2.73% | 18.42% | 12.11% | 8.031 | 4.031 | 4.031 |
| Random | 42/256 | 10 | 16.41% | 3.91% | 23.81% | 12.50% | 7.883 | 3.965 | 3.965 |
| MLP ranker | 37/256 | 7 | 14.45% | 2.73% | 18.92% | 11.72% | 8.016 | 4.027 | 4.027 |
| Linear ranker | 37/256 | 7 | 14.45% | 2.73% | 18.92% | 11.72% | 8.016 | 4.027 | 4.027 |
| Read all | 35/256 | 6 | 13.67% | 2.34% | 17.14% | 11.33% | 9.133 | 4.574 | 1.000 |
| Cheap only | 41/256 | 10 | 16.02% | 3.91% | 24.39% | 12.11% | 0.000 | 0.000 | 0.000 |

| Policy | Coverage 95% | Marginal 95% | Conditional 95% | Unavailable | False no-plan | Excess |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair separation | [10.67%, 19.29%] | [1.33%, 5.54%] | [9.48%, 34.20%] | 4 | 3 | 0 |
| Entropy / price | [11.35%, 20.15%] | [1.59%, 6.04%] | [10.78%, 35.53%] | 4 | 4 | 0 |
| Read all | [10.00%, 18.42%] | [1.08%, 5.02%] | [8.10%, 32.68%] | 5 | 1 | 0 |
| Cheap only | [12.03%, 21.01%] | [2.14%, 7.04%] | [13.83%, 39.34%] | 7 | 2 | 1 |

Forced-answer error at the cheap prefix was 51.56%. After all paid readings it was 52.34%. The forced controls do not use a calibrated exit. The CSV retains regret histograms, invalid counts and full accounting.

## Calibration and score controls

The primary cutoff is rank 190 of 199 at nominal risk 0.05. Scores below are fractions of the integer grid. Strict exceedance is required. Each selector has its own trajectory maximum. The world and decision rules both compare the proposal margin to their respective cutoff. The confidence rule checks only a representative world.

| Selector | Rule | Cutoff | Price | Coverage | F / N | F / A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| pair | decision | 0.102306 | 8.055 | 14.45% | 2.73% | 18.92% |
| pair | world | 0.134388 | 8.355 | 9.77% | 0.78% | 8.00% |
| pair | confidence | 0.607570 | 8.148 | 8.98% | 2.73% | 30.43% |
| entropy | decision | 0.102306 | 8.000 | 15.23% | 3.12% | 20.51% |
| entropy | world | 0.134885 | 8.355 | 9.77% | 0.78% | 8.00% |
| entropy | confidence | 0.607570 | 8.148 | 8.98% | 2.73% | 30.43% |

Against its own world rule, pair used fewer reads on 12 cases, more on 0 and returned 12 additional answers. The full calibration trajectories for pair represent 852 paid items and 1711 acquisition units. Offline replay shares predictions. Deployment totals exclude training and calibration. Add the fixed calibration price divided by the intended deployment volume for amortized cost.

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

Frozen Snowflake Arctic Embed XS, revision `d8c86521100d3556476a063fc2342036d45c106f`. The paid estimate compares normalized CLS embeddings to two fixed status sentences. The cheap classifier is locally trained. Repeated seeds share the same frozen weights. This is an embedding experiment.

| Seed | Reader | Items | Accuracy | Brier | ECE | Fixes | Breaks | ms / batch |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 11 | cheap | 1171 | 50.90% | 0.253 | 0.034 | n/a | n/a | 0.047 |
| 11 | paid | 1171 | 49.27% | 0.253 | 0.031 | 247 | 266 | 50.937 |
| 23 | cheap | 1171 | 50.90% | 0.253 | 0.034 | n/a | n/a | 0.044 |
| 23 | paid | 1171 | 49.27% | 0.253 | 0.031 | 247 | 266 | 50.973 |
| 47 | cheap | 1171 | 50.90% | 0.253 | 0.034 | n/a | n/a | 0.044 |
| 47 | paid | 1171 | 49.27% | 0.253 | 0.031 | 247 | 266 | 50.903 |

Acquisition training used 11,972 E states and 29,438 actions. 682 states had multiple optimal actions. The linear scorer has 13 parameters and the MLP has 225. Applying these rankers to N is a transfer test. Reader calibration uses ten equal-width probability bins. Fixes and breaks compare every potential paid label to the cheap label, with a positive prediction at 0.5.

## Seed and sensitivity checks

The same groups recur across seeds and variants. Each changed pipeline gets a fresh calibration. Epsilon is in execution credits.

| Seed / variant | Saving | 95% interval | Reads saved | Pair coverage | Pair F / N | Entropy coverage | Entropy F / N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 11/base | -0.68% | [-1.64%, 0.00%] | -0.58% | 14.45% | 2.73% | 15.23% | 3.12% |
| 11/epsilon1 | -0.69% | [-1.66%, 0.00%] | -0.59% | 14.84% | 3.12% | 15.62% | 3.52% |
| 11/epsilon3 | -3.01% | [-5.79%, -0.86%] | -2.78% | 17.19% | 3.91% | 19.92% | 5.86% |
| 11/unit | -1.56% | [-3.63%, 0.29%] | -1.56% | 13.28% | 2.73% | 15.23% | 3.52% |
| 23/base | -0.68% | [-1.64%, 0.00%] | -0.58% | 14.45% | 2.73% | 15.23% | 3.12% |
| 47/base | -0.68% | [-1.64%, 0.00%] | -0.58% | 14.45% | 2.73% | 15.23% | 3.12% |

## Single-request timing

Randomized blocks use warmed readers, a fresh solver and no prediction cache in live runs. Means include initial perception, paid batches, scheduling, graph work, proof production and checking for answers, and output encoding. P95 is withheld below 100 samples, P99 below 1,000. Component columns show mean milliseconds. Simulated lookup has no model latency interpretation.

| Policy | Mean ms | P50 | P95 | Cheap | Paid | Propose | Schedule | Check | Requests/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair separation | 47.946 | 55.910 | 71.616 | 0.051 | 47.279 | 0.241 | 0.146 | 0.023 | 20.857 |
| Entropy / price | 47.025 | 55.953 | 71.634 | 0.052 | 46.443 | 0.250 | 0.039 | 0.025 | 21.265 |
| Path first | 47.003 | 55.752 | 71.671 | 0.049 | 46.428 | 0.235 | 0.066 | 0.024 | 21.275 |
| Region pairs | 47.694 | 56.428 | 75.186 | 0.047 | 46.106 | 0.233 | 1.087 | 0.023 | 20.967 |
| Random | 46.060 | 55.474 | 71.788 | 0.048 | 45.527 | 0.229 | 0.029 | 0.027 | 21.711 |
| MLP ranker | 47.148 | 56.270 | 72.202 | 0.048 | 46.339 | 0.237 | 0.301 | 0.023 | 21.210 |
| Linear ranker | 47.474 | 55.846 | 72.794 | 0.049 | 46.786 | 0.238 | 0.176 | 0.023 | 21.064 |
| Read all | 51.628 | 54.850 | 69.119 | 0.049 | 51.313 | 0.061 | 0.000 | 0.031 | 19.369 |
| Cheap only | 0.272 | 0.239 | 0.511 | 0.050 | 0.000 | 0.040 | 0.000 | 0.027 | 3681.473 |

Pair took 0.93 times the mean full-batch latency. Different coverage and reliability can make a timing comparison unsuitable for deployment.

| Pair versus | Mean time saved | Paired 95% interval | Faster blocks |
| --- | ---: | ---: | ---: |
| Cheap only | -17551.11% | [-18926.52%, -16220.57%] | 18 |
| Entropy / price | -1.96% | [-3.71%, -0.50%] | 121 |
| Linear ranker | -0.99% | [-3.63%, 1.07%] | 136 |
| MLP ranker | -1.69% | [-4.52%, 0.43%] | 161 |
| Path first | -2.01% | [-5.11%, 0.62%] | 131 |
| Random | -4.09% | [-7.26%, -1.39%] | 118 |
| Read all | 7.13% | [2.87%, 11.50%] | 69 |
| Region pairs | -0.53% | [-3.17%, 1.32%] | 164 |

Intervals resample randomized blocks. They exclude changes in device, workload and training. The measured per-invocation means below group real paid calls by batch size in the primary base decision runs.

| Paid items per call | Invocations | Mean ms |
| --- | ---: | ---: |
| 1 | 7202 | 11.549 |
| 3 | 64 | 34.076 |
| 4 | 47 | 44.956 |
| 5 | 79 | 55.906 |
| 6 | 66 | 67.058 |

Peak process RSS for the whole run was 258.078 MiB. This includes training and analysis. Energy is unavailable. Setup and training times are separate in the summary. Timing covers one CPU process at concurrency one.

## Planning targets

These descriptive checks do not establish noninferiority. Eligibility here uses observed coverage at least 90% and marginal error at most 5%. Timing comparisons use the base decision controls.

| Target | Observed |
| --- | ---: |
| At least 30% fewer paid items | -0.58% |
| At least 90% coverage | 14.45% |
| Coverage difference at least -2 points | -0.78% |
| At most 5% marginal error | 2.73% |
| Marginal difference at most +1 point | -0.39% |
| At least 20% faster | No eligible live baseline |

## Cases for inspection

- Replay bad with `python -m aletheia replay --run runs/pilot-encoder --case ea3e33bdf9f51cc528089270`.
- Replay loss with `python -m aletheia replay --run runs/pilot-encoder --case 4e4fdcdadab745dc3c45a752`.
- Replay paid success with `python -m aletheia replay --run runs/pilot-encoder --case 09e8d456d6b7e02ff49ebcf7`.

Replace the example run directory with the actual directory used. Examples minimize fact count, then world, vertex and edge counts within the primary test cases. Missing example categories had no match. The separate two-fact tied example is available through `demo --fixture overlap`.

## Challenge and leakage audit

These out-of-distribution rows carry no transferred risk guarantee. Paired success requires two correct answers. A wrong relation means no decision change when required or an unexpected change under renaming, among jointly answered pairs.

| Stratum | Policy | N | Price | Coverage | F / N | F / A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| concentrated | pair | 32 | 8.594 | 3.12% | 3.12% | 100.00% |
| concentrated | entropy | 32 | 8.594 | 3.12% | 3.12% | 100.00% |
| dense | pair | 32 | 4.906 | 46.88% | 0.00% | 0.00% |
| dense | entropy | 32 | 4.875 | 46.88% | 0.00% | 0.00% |
| large | pair | 32 | 7.656 | 15.62% | 0.00% | 0.00% |
| large | entropy | 32 | 7.656 | 15.62% | 0.00% | 0.00% |
| novel | pair | 32 | 8.406 | 9.38% | 0.00% | 0.00% |
| novel | entropy | 32 | 8.406 | 9.38% | 0.00% | 0.00% |

| Pairs | Policy | Groups | Both answered | Both correct | Wrong relation / both |
| --- | ---: | ---: | ---: | ---: | ---: |
| change | pair | 32 | 12.50% | 0.00% | 100.00% |
| change | entropy | 32 | 12.50% | 0.00% | 100.00% |
| invariant | pair | 32 | 15.62% | 15.62% | 0.00% |
| invariant | entropy | 32 | 15.62% | 15.62% | 0.00% |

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

The bounded audit compared 400 additional graphs and rejected 5,994 altered proofs. Across mixed settings, 17,664 online prefixes matched replay. An internally valid proof can omit the real world. The stopping guarantee assumes exchangeability and a frozen pipeline. The generator and short notices limit external validity. No energy counter, GPU benchmark or external replication is available.

The pilots use overlapping decision regions, established in [Javdani et al.](https://proceedings.mlr.press/v33/javdani14.html), and an episode maximum related to [selection-safe early exits](https://arxiv.org/abs/2610.20773). The pair-cut and path-first selectors are simplified controls. No priority or approximation claim is made.

Source `3f831a48610171c2a73ebeaa720015ca053d35534d43d9e6dcf805815651a0b1`. Semantic digest `7f18fbd1fe69fe40cd7cb46c07c492b899f226cd8a3beee02f598b720df4ea03`. Bundle index `9ae79d592c90407f47c711a362a76bc135e4ae4d135b11036d7554c6e0373b79`. Use the separate verify command for a full semantic replay. The report checks file integrity before reading stored summaries.

[All operating points](operating.csv) · [Exact settings](exact.csv) · [Challenges](challenges.csv) · [Timing components](latency.csv) · [Thresholds](thresholds.csv) · [Summary](summary.json)

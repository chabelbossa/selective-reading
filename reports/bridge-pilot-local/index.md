# Selective reading | local | bridge-pilot

Exploratory local evidence. Run `bridge-pilot-local-a940730a9ada`, 2026-12-19 UTC. The primary comparison uses seed 11 and 256 held-out groups. Each request counts, including abstentions.

Pair separation spent **934** acquisition units and entropy spent **1265**. The estimated saving was **26.17%** with a paired 95% interval of [21.60%, 30.58%]. Pair answered 256 requests and got 9 wrong. Entropy answered 256 and got 10 wrong.

![Paid price versus coverage for each policy](cost-coverage.svg)

## Paired primary comparison

Graph-level percentile bootstrap with 2,000 resamples. All intervals condition on the fitted readers, selector and calibration set. Positive savings favor pair. Differences in coverage and bad returns subtract entropy from pair.

| Measure | Estimate | 95% interval | Undefined draws |
| --- | ---: | ---: | ---: |
| Price saved per request | 1.293 | [1.023, 1.578] | 0 |
| Price saved | 26.17% | [21.60%, 30.58%] | 0 |
| Reads saved per request | 0.637 | [0.516, 0.762] | 0 |
| Reads saved | 22.93% | [19.06%, 26.72%] | 0 |
| Coverage difference | 0.00% | [0.00%, 0.00%] | 0 |
| Marginal error difference | -0.39% | [-2.34%, 1.17%] | 0 |

Pair cost less on 111 and more on 14 of 256 requests. Both methods answered 256. On that selection-biased subset the mean prices were 3.648 and 4.941, respectively.

## Operating points

Wilson intervals describe individual rates. The rank argument concerns marginal bad returns across calibration and future episodes. It gives no guarantee for errors among answers, shifted groups or one fitted threshold.

| Policy | A / N | F | Coverage | F / N | F / A | Correct / N | Price | Reads | Paid calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair separation | 256/256 | 9 | 100.00% | 3.52% | 3.52% | 96.48% | 3.648 | 2.141 | 2.141 |
| Entropy / price | 256/256 | 10 | 100.00% | 3.91% | 3.91% | 96.09% | 4.941 | 2.777 | 2.777 |
| One-step value | 256/256 | 6 | 100.00% | 2.34% | 2.34% | 97.66% | 3.059 | 1.598 | 1.598 |
| Two-step value | 256/256 | 7 | 100.00% | 2.73% | 2.73% | 97.27% | 2.957 | 1.566 | 1.566 |
| Expected margin | 256/256 | 10 | 100.00% | 3.91% | 3.91% | 96.09% | 3.008 | 1.559 | 1.559 |
| Path first | 256/256 | 6 | 100.00% | 2.34% | 2.34% | 97.66% | 3.684 | 1.887 | 1.887 |
| Region pairs | 256/256 | 9 | 100.00% | 3.52% | 3.52% | 96.48% | 3.684 | 2.172 | 2.172 |
| Random | 256/256 | 8 | 100.00% | 3.12% | 3.12% | 96.88% | 5.195 | 2.617 | 2.617 |
| MLP ranker | 256/256 | 8 | 100.00% | 3.12% | 3.12% | 96.88% | 3.230 | 1.727 | 1.727 |
| Linear ranker | 256/256 | 6 | 100.00% | 2.34% | 2.34% | 97.66% | 3.328 | 1.848 | 1.848 |
| Read all | 256/256 | 0 | 100.00% | 0.00% | 0.00% | 100.00% | 9.059 | 4.488 | 1.000 |
| Cheap only | 47/256 | 5 | 18.36% | 1.95% | 10.64% | 16.41% | 0.000 | 0.000 | 0.000 |

| Policy | Coverage 95% | Marginal 95% | Conditional 95% | Unavailable | False no-plan | Excess |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair separation | [98.52%, 100.00%] | [1.86%, 6.55%] | [1.86%, 6.55%] | 5 | 2 | 2 |
| Entropy / price | [98.52%, 100.00%] | [2.14%, 7.04%] | [2.14%, 7.04%] | 5 | 1 | 4 |
| Read all | [98.52%, 100.00%] | [0.00%, 1.48%] | [0.00%, 1.48%] | 0 | 0 | 0 |
| Cheap only | [14.10%, 23.56%] | [0.84%, 4.49%] | [4.63%, 22.59%] | 2 | 1 | 2 |

Forced-answer error at the cheap prefix was 56.25%. After all paid readings it was 0.00%. The forced controls do not use a calibrated exit. The CSV retains regret histograms, invalid counts and full accounting.

## Calibration and score controls

The primary cutoff is rank 190 of 199 at nominal risk 0.05. Scores below are fractions of the integer grid. Strict exceedance is required. Each selector has its own trajectory maximum. The world and decision rules both compare the proposal margin to their respective cutoff. The confidence rule checks only a representative world.

| Selector | Rule | Cutoff | Price | Coverage | F / N | F / A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| pair | decision | 0.166578 | 3.648 | 100.00% | 3.52% | 3.52% |
| pair | world | 0.221110 | 3.844 | 100.00% | 2.34% | 2.34% |
| pair | confidence | 0.633194 | 4.859 | 99.61% | 6.25% | 6.27% |
| entropy | decision | 0.221961 | 4.941 | 100.00% | 3.91% | 3.91% |
| entropy | world | 0.268874 | 5.160 | 100.00% | 1.56% | 1.56% |
| entropy | confidence | 0.634437 | 5.629 | 99.61% | 6.25% | 6.27% |

Against its own world rule, pair used fewer reads on 18 cases, more on 0 and returned 0 additional answers. The full calibration trajectories for pair represent 855 paid items and 1732 acquisition units. Offline replay shares predictions. Deployment totals exclude training and calibration. Add the fixed calibration price divided by the intended deployment volume for amortized cost.

## Exact experiment

Each graph receives equal weight after averaging over its valid worlds. The 256 test graphs contain 6262 valid worlds. The full E grid replayed 339,664 decisions across all settings. Pair saved 25.29% relative to entropy, with interval [22.12%, 28.35%].

| Selector | Mean price | Mean reads | Excess price over DP |
| --- | ---: | ---: | ---: |
| Entropy / price | 5.246 | 2.908 | 2.005 |
| Linear ranker | 3.451 | 1.843 | 0.210 |
| One step | 3.437 | 1.833 | 0.196 |
| MLP ranker | 3.413 | 1.792 | 0.172 |
| Exact DP | 3.241 | 1.682 | 0.000 |
| Pair separation | 3.919 | 2.277 | 0.678 |
| Path first | 3.612 | 1.791 | 0.371 |
| Random | 5.730 | 2.829 | 2.489 |
| Read all | 9.059 | 4.488 | 5.818 |
| Region pairs | 3.937 | 2.293 | 0.695 |
| One-step value | 3.457 | 1.828 | 0.216 |
| Two-step value | 3.322 | 1.747 | 0.081 |

The cheapest path in the union graph underestimated the joint minimum on 25 graphs. 110 paths used individually possible edges that could never coexist. 77 sampled assignments had no plan, 197 graphs had mixed reachability and 11 sampled assignments had ties. The pairwise region baseline omits higher-order overlaps.

## Training and perception

Local CPU models trained on synthetic notices. Cheap uses unigram naive Bayes. The paid model is a 24-unit tanh network on counts through trigrams. Bigram logistic regression is a separate paid control. Temperature and the response model use validation labels. There is no generative LLM in this measurement.

| Seed | Reader | Items | Accuracy | Brier | ECE | Fixes | Breaks | ms / batch |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 11 | bigram | 1149 | 97.39% | 0.019 | 0.019 | 569 | 10 | 0.035 |
| 11 | cheap | 1149 | 48.74% | 0.254 | 0.067 | n/a | n/a | 0.024 |
| 11 | paid | 1149 | 100.00% | 0.000 | 0.000 | 589 | 0 | 0.079 |
| 23 | bigram | 1149 | 97.48% | 0.019 | 0.012 | 570 | 10 | 0.034 |
| 23 | cheap | 1149 | 48.74% | 0.254 | 0.067 | n/a | n/a | 0.023 |
| 23 | paid | 1149 | 100.00% | 0.000 | 0.000 | 589 | 0 | 0.078 |
| 47 | bigram | 1149 | 97.56% | 0.018 | 0.010 | 570 | 9 | 0.034 |
| 47 | cheap | 1149 | 48.74% | 0.254 | 0.067 | n/a | n/a | 0.023 |
| 47 | paid | 1149 | 100.00% | 0.000 | 0.000 | 589 | 0 | 0.077 |

Acquisition training used 11,780 E states and 28,815 actions. 527 states had multiple optimal actions. The linear scorer has 13 parameters and the MLP has 225. Applying these rankers to N is a transfer test. Reader calibration uses ten equal-width probability bins. Fixes and breaks compare every potential paid label to the cheap label, with a positive prediction at 0.5.

## Seed and sensitivity checks

The same groups recur across seeds and variants. Each changed pipeline gets a fresh calibration. Epsilon is in execution credits.

| Seed / variant | Saving | 95% interval | Reads saved | Pair coverage | Pair F / N | Entropy coverage | Entropy F / N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 11/base | 26.17% | [21.60%, 30.58%] | 22.93% | 100.00% | 3.52% | 100.00% | 3.91% |
| 11/bigram | 23.58% | [19.48%, 27.75%] | 20.58% | 98.44% | 1.95% | 98.05% | 1.95% |
| 11/epsilon1 | 26.98% | [22.15%, 31.57%] | 23.83% | 100.00% | 2.73% | 100.00% | 3.12% |
| 11/epsilon3 | 26.29% | [21.32%, 31.06%] | 23.36% | 100.00% | 2.73% | 100.00% | 2.34% |
| 11/unit | 40.14% | [36.15%, 44.14%] | 40.14% | 100.00% | 3.91% | 100.00% | 3.12% |
| 23/base | 26.17% | [21.60%, 30.58%] | 22.93% | 100.00% | 3.52% | 100.00% | 3.91% |
| 47/base | 26.17% | [21.60%, 30.58%] | 22.93% | 100.00% | 3.52% | 100.00% | 3.91% |

## Additional acquisition comparisons

All methods see the same current estimates. Value uses the largest posterior mass covered by one valid decision. Two-step value prices an optional second query in each outcome. Expected margin simulates replacement of an estimate. Each uses a paid response model fitted on validation groups alone. Thresholds affect only stopping.

Savings are relative to the named alternative. Coverage and error differences subtract that alternative from pair. These comparisons are exploratory, with no multiplicity adjustment.

| Seed / selector | Its cutoff | Pair saving | 95% interval | Coverage Δ | Bad / N Δ | Pair dearer |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 11/base/margin | 0.170939 | -21.30% | [-27.15%, -15.28%] | 0.00% | -0.39% | 102 |
| 11/base/voi | 0.163436 | -19.28% | [-25.19%, -13.53%] | 0.00% | 1.17% | 94 |
| 11/base/voi2 | 0.156872 | -23.38% | [-28.76%, -18.06%] | 0.00% | 0.78% | 98 |
| 23/base/margin | 0.170939 | -21.30% | [-27.15%, -15.28%] | 0.00% | -0.39% | 102 |
| 23/base/voi | 0.163436 | -19.28% | [-25.19%, -13.53%] | 0.00% | 1.17% | 94 |
| 23/base/voi2 | 0.156872 | -23.38% | [-28.76%, -18.06%] | 0.00% | 0.78% | 98 |
| 47/base/margin | 0.170939 | -21.30% | [-27.15%, -15.28%] | 0.00% | -0.39% | 102 |
| 47/base/voi | 0.163436 | -19.28% | [-25.19%, -13.53%] | 0.00% | 1.17% | 94 |
| 47/base/voi2 | 0.156872 | -23.38% | [-28.76%, -18.06%] | 0.00% | 0.78% | 98 |

## Language checks

This control uses the original notice generator on the fresh sample.

Accuracy is per notice for seed 11. Fixes and breaks compare the paid estimate with the initial one.

| Stratum | Items | Cheap accuracy | Paid accuracy | Fixes | Breaks |
| --- | ---: | ---: | ---: | ---: | ---: |
| novel/novel | 147 | 49.66% | 53.74% | 33 | 27 |
| test/direct | 153 | 43.79% | 100.00% | 86 | 0 |
| test/exception | 176 | 47.73% | 100.00% | 92 | 0 |
| test/negation | 172 | 53.49% | 100.00% | 80 | 0 |
| test/override | 165 | 52.12% | 100.00% | 79 | 0 |
| test/precedence | 151 | 52.32% | 100.00% | 72 | 0 |
| test/reversal | 166 | 45.78% | 100.00% | 90 | 0 |
| test/revision | 166 | 45.78% | 100.00% | 90 | 0 |

## Exact price on the separate mesh challenge

These six-fact graphs have 27 candidate routes each before guards. Their averages are separate from the primary test.

| Selector | Primary price | Mesh price | Mesh excess over DP |
| --- | ---: | ---: | ---: |
| Entropy / price | 5.246 | 7.442 | 2.138 |
| Linear ranker | 3.451 | 6.315 | 1.011 |
| One step | 3.437 | 5.984 | 0.680 |
| MLP ranker | 3.413 | 6.308 | 1.004 |
| Exact DP | 3.241 | 5.304 | 0.000 |
| Pair separation | 3.919 | 6.310 | 1.006 |
| Path first | 3.612 | 6.381 | 1.077 |
| Random | 5.730 | 8.608 | 3.304 |
| Read all | 9.059 | 11.875 | 6.571 |
| Region pairs | 3.937 | 6.113 | 0.809 |
| One-step value | 3.457 | 5.744 | 0.441 |
| Two-step value | 3.322 | 5.609 | 0.305 |

## Single-request timing

Randomized blocks use warmed readers, a fresh solver and no prediction cache in live runs. Means include initial perception, paid batches, scheduling, graph work, proof production and checking for answers, and output encoding. P95 is withheld below 100 samples, P99 below 1,000. Component columns show mean milliseconds. Simulated lookup has no model latency interpretation.

| Policy | Mean ms | P50 | P95 | Cheap | Paid | Propose | Schedule | Check | Requests/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair separation | 0.704 | 0.582 | 1.457 | 0.033 | 0.061 | 0.110 | 0.068 | 0.210 | 1419.634 |
| Entropy / price | 0.699 | 0.591 | 1.443 | 0.032 | 0.078 | 0.132 | 0.016 | 0.215 | 1431.399 |
| One-step value | 0.771 | 0.636 | 1.665 | 0.034 | 0.050 | 0.096 | 0.155 | 0.215 | 1296.465 |
| Two-step value | 1.163 | 0.856 | 3.051 | 0.033 | 0.049 | 0.093 | 0.551 | 0.214 | 860.208 |
| Expected margin | 1.174 | 0.828 | 3.276 | 0.033 | 0.050 | 0.082 | 0.569 | 0.216 | 851.714 |
| Path first | 0.705 | 0.535 | 1.399 | 0.034 | 0.057 | 0.106 | 0.019 | 0.265 | 1417.550 |
| Region pairs | 1.385 | 0.716 | 4.691 | 0.032 | 0.070 | 0.118 | 0.714 | 0.222 | 722.146 |
| Random | 0.680 | 0.568 | 1.344 | 0.033 | 0.073 | 0.125 | 0.011 | 0.214 | 1470.583 |
| MLP ranker | 0.760 | 0.632 | 1.600 | 0.033 | 0.053 | 0.098 | 0.144 | 0.213 | 1316.076 |
| Linear ranker | 0.695 | 0.579 | 1.500 | 0.033 | 0.055 | 0.103 | 0.075 | 0.210 | 1437.961 |
| Read all | 0.632 | 0.541 | 1.131 | 0.034 | 0.102 | 0.041 | 0.000 | 0.224 | 1583.133 |
| Cheap only | 0.255 | 0.214 | 0.691 | 0.034 | 0.000 | 0.038 | 0.000 | 0.036 | 3917.203 |

Pair took 1.12 times the mean full-batch latency. Different coverage and reliability can make a timing comparison unsuitable for deployment.

| Pair versus | Mean time saved | Paired 95% interval | Faster blocks |
| --- | ---: | ---: | ---: |
| Cheap only | -175.93% | [-196.55%, -155.70%] | 16 |
| Entropy / price | -0.83% | [-2.90%, 1.23%] | 118 |
| Linear ranker | -1.29% | [-3.84%, 1.98%] | 136 |
| Expected margin | 40.00% | [36.88%, 42.96%] | 243 |
| MLP ranker | 7.29% | [4.68%, 10.48%] | 188 |
| Path first | 0.15% | [-10.57%, 14.92%] | 86 |
| Random | -3.59% | [-5.94%, -1.19%] | 120 |
| Read all | -11.52% | [-15.56%, -6.54%] | 88 |
| Region pairs | 49.13% | [43.87%, 54.24%] | 217 |
| One-step value | 8.68% | [5.45%, 13.22%] | 188 |
| Two-step value | 39.41% | [37.25%, 41.52%] | 247 |

Intervals resample randomized blocks. They exclude changes in device, workload and training. The measured per-invocation means below group real paid calls by batch size in the primary base decision runs.

| Paid items per call | Invocations | Mean ms |
| --- | ---: | ---: |
| 1 | 5092 | 0.030 |
| 3 | 66 | 0.066 |
| 4 | 64 | 0.093 |
| 5 | 61 | 0.108 |
| 6 | 65 | 0.142 |

Peak process RSS for the whole run was 110.609 MiB. This includes training and analysis. Energy is unavailable. Setup and training times are separate in the summary. Timing covers one CPU process at concurrency one.

## Planning targets

These descriptive checks do not establish noninferiority. Eligibility here uses observed coverage at least 90% and marginal error at most 5%. Timing comparisons use the base decision controls.

| Target | Observed |
| --- | ---: |
| At least 30% fewer paid items | 22.93% |
| At least 90% coverage | 100.00% |
| Coverage difference at least -2 points | 0.00% |
| At most 5% marginal error | 3.52% |
| Marginal difference at most +1 point | -0.39% |
| At least 20% faster than Read all | -11.52% |

## Cases for inspection

- Replay bad with `python -m aletheia replay --run runs/bridge-pilot-local --case c5d27697b8eaf1fc57c22425`.
- Replay loss with `python -m aletheia replay --run runs/bridge-pilot-local --case a324ce0f02e4ce5571e75d28`.
- Replay paid success with `python -m aletheia replay --run runs/bridge-pilot-local --case 3d70fe70d13ef0fdf66ae196`.

Replace the example run directory with the actual directory used. Examples minimize fact count, then world, vertex and edge counts within the primary test cases. Missing example categories had no match. The separate two-fact tied example is available through `demo --fixture overlap`.

## Challenge and leakage audit

These out-of-distribution rows carry no transferred risk guarantee. Paired success requires two correct answers. A wrong relation means no decision change when required or an unexpected change under renaming, among jointly answered pairs.

| Stratum | Policy | N | Price | Coverage | F / N | F / A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| concentrated | pair | 32 | 3.969 | 100.00% | 6.25% | 6.25% |
| concentrated | entropy | 32 | 5.156 | 100.00% | 3.12% | 3.12% |
| concentrated | voi | 32 | 3.156 | 100.00% | 6.25% | 6.25% |
| concentrated | voi2 | 32 | 3.094 | 100.00% | 6.25% | 6.25% |
| concentrated | margin | 32 | 3.656 | 100.00% | 0.00% | 0.00% |
| dense | pair | 32 | 1.750 | 100.00% | 3.12% | 3.12% |
| dense | entropy | 32 | 2.750 | 100.00% | 6.25% | 6.25% |
| dense | voi | 32 | 1.906 | 100.00% | 3.12% | 3.12% |
| dense | voi2 | 32 | 1.781 | 100.00% | 3.12% | 3.12% |
| dense | margin | 32 | 1.719 | 100.00% | 6.25% | 6.25% |
| large | pair | 32 | 3.625 | 100.00% | 0.00% | 0.00% |
| large | entropy | 32 | 4.844 | 100.00% | 0.00% | 0.00% |
| large | voi | 32 | 3.312 | 100.00% | 0.00% | 0.00% |
| large | voi2 | 32 | 3.219 | 100.00% | 0.00% | 0.00% |
| large | margin | 32 | 3.062 | 100.00% | 0.00% | 0.00% |
| mesh | pair | 32 | 6.750 | 100.00% | 0.00% | 0.00% |
| mesh | entropy | 32 | 8.312 | 100.00% | 6.25% | 6.25% |
| mesh | voi | 32 | 6.219 | 100.00% | 3.12% | 3.12% |
| mesh | voi2 | 32 | 6.000 | 100.00% | 3.12% | 3.12% |
| mesh | margin | 32 | 6.094 | 100.00% | 3.12% | 3.12% |
| novel | pair | 32 | 5.719 | 68.75% | 25.00% | 36.36% |
| novel | entropy | 32 | 6.625 | 62.50% | 25.00% | 40.00% |
| novel | voi | 32 | 5.844 | 68.75% | 28.12% | 40.91% |
| novel | voi2 | 32 | 5.688 | 68.75% | 28.12% | 40.91% |
| novel | margin | 32 | 5.719 | 68.75% | 25.00% | 36.36% |

| Pairs | Policy | Groups | Both answered | Both correct | Wrong relation / both |
| --- | ---: | ---: | ---: | ---: | ---: |
| change | pair | 32 | 100.00% | 90.62% | 9.38% |
| change | entropy | 32 | 100.00% | 87.50% | 12.50% |
| change | voi | 32 | 100.00% | 84.38% | 15.62% |
| change | voi2 | 32 | 100.00% | 87.50% | 12.50% |
| change | margin | 32 | 100.00% | 90.62% | 6.25% |
| invariant | pair | 32 | 100.00% | 90.62% | 9.38% |
| invariant | entropy | 32 | 100.00% | 90.62% | 3.12% |
| invariant | voi | 32 | 100.00% | 96.88% | 3.12% |
| invariant | voi2 | 32 | 100.00% | 96.88% | 3.12% |
| invariant | margin | 32 | 100.00% | 93.75% | 6.25% |

The following add-one count probes train on training groups only. Each cell is test accuracy. Word counts may convey genuine label information. A low score does not rule out other shortcuts.

| Probe | Fact bit | Reachable |
| --- | ---: | ---: |
| bag | 48.74% | 64.06% |
| degrees | 50.65% | 69.92% |
| edges | 51.44% | 59.38% |
| format | 48.74% | 61.72% |
| length | 47.87% | 60.16% |
| lines | 49.78% | 69.92% |
| name | 47.61% | 68.36% |
| positions | 53.79% | 56.64% |
| price | 48.74% | 69.53% |
| template | 50.39% | 68.75% |
| Prevalence | 50.22% | 69.92% |
| Train majority | 49.78% | 69.92% |

## Provenance and limits

Generated groups total 871. Counts by split are `{"calibration":199,"change":64,"concentrated":32,"dense":32,"invariant":64,"large":32,"mesh":32,"novel":32,"test":256,"train":128,"validation":64}`. Generator rejections are `{"no_disjoint_one_bit_flip":5}`. Training, validation, calibration and test use 128, 64, 199 and 256 groups respectively.

The bounded audit compared 400 additional graphs and rejected 6,084 altered proofs. Across mixed settings, 24,096 online prefixes matched replay. An internally valid proof can omit the real world. The stopping guarantee assumes exchangeability and a frozen pipeline. The generator and short notices limit external validity. No energy counter, GPU benchmark or external replication is available.

The pilots use overlapping decision regions, established in [Javdani et al.](https://proceedings.mlr.press/v33/javdani14.html), and an episode maximum related to [selection-safe early exits](https://arxiv.org/abs/2610.20773). The pair-cut and path-first selectors are simplified controls. No priority or approximation claim is made.

Source `b6d84c0f66697607bc6b0b46614cd2a350b3e0a17cc07bde19f8604812875c75`. Semantic digest `ff36a17439a5b3e3903043bca41e5d7cbdca34c50c66496de2cdd955a2cb37e2`. Bundle index `4bf88a2cc7fbbbe3fee1f29e2877c4659fae534b39e36d528c88578e42677ea6`. Use the separate verify command for a full semantic replay. The report checks file integrity before reading stored summaries.

[All operating points](operating.csv) · [Exact settings](exact.csv) · [Challenges](challenges.csv) · [Timing components](latency.csv) · [Thresholds](thresholds.csv) · [Summary](summary.json)

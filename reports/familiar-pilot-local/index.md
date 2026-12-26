# Selective reading | local | familiar-pilot

Exploratory local evidence. Run `familiar-pilot-local-a81c90c4bb62`, 2026-12-19 UTC. The primary comparison uses seed 11 and 256 held-out groups. Each request counts, including abstentions.

Pair separation spent **1925** acquisition units and entropy spent **1877**. The estimated saving was **-2.56%** with a paired 95% interval of [-5.35%, 0.21%]. Pair answered 140 requests and got 15 wrong. Entropy answered 131 and got 12 wrong.

![Paid price versus coverage for each policy](cost-coverage.svg)

## Paired primary comparison

Graph-level percentile bootstrap with 2,000 resamples. All intervals condition on the fitted readers, selector and calibration set. Positive savings favor pair. Differences in coverage and bad returns subtract entropy from pair.

| Measure | Estimate | 95% interval | Undefined draws |
| --- | ---: | ---: | ---: |
| Price saved per request | -0.188 | [-0.387, 0.016] | 0 |
| Price saved | -2.56% | [-5.35%, 0.21%] | 0 |
| Reads saved per request | -0.098 | [-0.184, -0.008] | 0 |
| Reads saved | -2.63% | [-5.10%, -0.21%] | 0 |
| Coverage difference | 3.52% | [0.78%, 6.64%] | 0 |
| Marginal error difference | 1.17% | [0.00%, 2.73%] | 0 |

Pair cost less on 17 and more on 31 of 256 requests. Both methods answered 128. On that selection-biased subset the mean prices were 5.766 and 5.398, respectively.

## Operating points

Wilson intervals describe individual rates. The rank argument concerns marginal bad returns across calibration and future episodes. It gives no guarantee for errors among answers, shifted groups or one fitted threshold.

| Policy | A / N | F | Coverage | F / N | F / A | Correct / N | Price | Reads | Paid calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair separation | 140/256 | 15 | 54.69% | 5.86% | 10.71% | 48.83% | 7.520 | 3.816 | 3.816 |
| Entropy / price | 131/256 | 12 | 51.17% | 4.69% | 9.16% | 46.48% | 7.332 | 3.719 | 3.719 |
| One-step value | 139/256 | 15 | 54.30% | 5.86% | 10.79% | 48.44% | 7.145 | 3.625 | 3.625 |
| Two-step value | 139/256 | 15 | 54.30% | 5.86% | 10.79% | 48.44% | 7.148 | 3.625 | 3.625 |
| Expected margin | 143/256 | 17 | 55.86% | 6.64% | 11.89% | 49.22% | 6.906 | 3.453 | 3.453 |
| Path first | 145/256 | 16 | 56.64% | 6.25% | 11.03% | 50.39% | 7.336 | 3.688 | 3.688 |
| Region pairs | 138/256 | 15 | 53.91% | 5.86% | 10.87% | 48.05% | 7.590 | 3.844 | 3.844 |
| Random | 150/256 | 17 | 58.59% | 6.64% | 11.33% | 51.95% | 7.379 | 3.715 | 3.715 |
| MLP ranker | 139/256 | 15 | 54.30% | 5.86% | 10.79% | 48.44% | 7.816 | 3.926 | 3.926 |
| Linear ranker | 145/256 | 14 | 56.64% | 5.47% | 9.66% | 51.17% | 7.816 | 3.918 | 3.918 |
| Read all | 146/256 | 15 | 57.03% | 5.86% | 10.27% | 51.17% | 9.059 | 4.488 | 1.000 |
| Cheap only | 68/256 | 11 | 26.56% | 4.30% | 16.18% | 22.27% | 0.000 | 0.000 | 0.000 |

| Policy | Coverage 95% | Marginal 95% | Conditional 95% | Unavailable | False no-plan | Excess |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair separation | [48.57%, 60.67%] | [3.58%, 9.44%] | [6.60%, 16.93%] | 10 | 5 | 0 |
| Entropy / price | [45.08%, 57.23%] | [2.70%, 8.01%] | [5.32%, 15.33%] | 7 | 5 | 0 |
| Read all | [50.91%, 62.95%] | [3.58%, 9.44%] | [6.33%, 16.26%] | 9 | 6 | 0 |
| Cheap only | [21.53%, 32.29%] | [2.42%, 7.53%] | [9.28%, 26.69%] | 7 | 3 | 1 |

Forced-answer error at the cheap prefix was 41.41%. After all paid readings it was 16.80%. The forced controls do not use a calibrated exit. The CSV retains regret histograms, invalid counts and full accounting.

## Calibration and score controls

The primary cutoff is rank 190 of 199 at nominal risk 0.05. Scores below are fractions of the integer grid. Strict exceedance is required. Each selector has its own trajectory maximum. The world and decision rules both compare the proposal margin to their respective cutoff. The confidence rule checks only a representative world.

| Selector | Rule | Cutoff | Price | Coverage | F / N | F / A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| pair | decision | 0.706484 | 7.520 | 54.69% | 5.86% | 10.71% |
| pair | world | 0.812353 | 8.070 | 37.11% | 2.34% | 6.32% |
| pair | confidence | 0.924319 | 6.074 | 52.73% | 6.64% | 12.59% |
| entropy | decision | 0.740810 | 7.332 | 51.17% | 4.69% | 9.16% |
| entropy | world | 0.813204 | 7.859 | 38.67% | 2.34% | 6.06% |
| entropy | confidence | 0.924319 | 6.535 | 53.12% | 6.64% | 12.50% |

Against its own world rule, pair used fewer reads on 36 cases, more on 0 and returned 45 additional answers. The full calibration trajectories for pair represent 855 paid items and 1732 acquisition units. Offline replay shares predictions. Deployment totals exclude training and calibration. Add the fixed calibration price divided by the intended deployment volume for amortized cost.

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
| 11 | bigram | 1149 | 87.82% | 0.084 | 0.044 | 307 | 37 | 0.081 |
| 11 | cheap | 1149 | 64.32% | 0.221 | 0.084 | n/a | n/a | 0.049 |
| 11 | paid | 1149 | 85.29% | 0.108 | 0.054 | 298 | 57 | 0.178 |
| 23 | bigram | 1149 | 87.99% | 0.083 | 0.044 | 309 | 37 | 0.073 |
| 23 | cheap | 1149 | 64.32% | 0.221 | 0.084 | n/a | n/a | 0.044 |
| 23 | paid | 1149 | 85.81% | 0.110 | 0.061 | 302 | 55 | 0.172 |
| 47 | bigram | 1149 | 87.73% | 0.083 | 0.039 | 305 | 36 | 0.075 |
| 47 | cheap | 1149 | 64.32% | 0.221 | 0.084 | n/a | n/a | 0.047 |
| 47 | paid | 1149 | 86.25% | 0.104 | 0.067 | 307 | 55 | 0.176 |

Acquisition training used 11,780 E states and 28,815 actions. 527 states had multiple optimal actions. The linear scorer has 13 parameters and the MLP has 225. Applying these rankers to N is a transfer test. Reader calibration uses ten equal-width probability bins. Fixes and breaks compare every potential paid label to the cheap label, with a positive prediction at 0.5.

## Seed and sensitivity checks

The same groups recur across seeds and variants. Each changed pipeline gets a fresh calibration. Epsilon is in execution credits.

| Seed / variant | Saving | 95% interval | Reads saved | Pair coverage | Pair F / N | Entropy coverage | Entropy F / N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 11/base | -2.56% | [-5.35%, 0.21%] | -2.63% | 54.69% | 5.86% | 51.17% | 4.69% |
| 11/bigram | 6.48% | [3.14%, 9.76%] | 5.13% | 63.67% | 4.69% | 58.20% | 4.69% |
| 11/epsilon1 | -2.78% | [-5.55%, -0.10%] | -2.85% | 54.69% | 5.86% | 51.17% | 4.69% |
| 11/epsilon3 | -4.68% | [-7.57%, -2.04%] | -4.31% | 57.42% | 5.86% | 56.25% | 6.64% |
| 11/unit | -5.61% | [-8.40%, -3.00%] | -5.61% | 55.47% | 5.86% | 52.73% | 4.69% |
| 23/base | -2.22% | [-4.98%, 0.40%] | -2.13% | 60.16% | 5.08% | 55.08% | 4.30% |
| 47/base | 4.01% | [0.88%, 7.25%] | 2.99% | 65.23% | 6.64% | 53.52% | 3.91% |

## Additional acquisition comparisons

All methods see the same current estimates. Value uses the largest posterior mass covered by one valid decision. Two-step value prices an optional second query in each outcome. Expected margin simulates replacement of an estimate. Each uses a paid response model fitted on validation groups alone. Thresholds affect only stopping.

Savings are relative to the named alternative. Coverage and error differences subtract that alternative from pair. These comparisons are exploratory, with no multiplicity adjustment.

| Seed / selector | Its cutoff | Pair saving | 95% interval | Coverage Δ | Bad / N Δ | Pair dearer |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 11/base/margin | 0.715243 | -8.88% | [-11.94%, -6.18%] | -1.17% | -0.78% | 66 |
| 11/base/voi | 0.715243 | -5.25% | [-7.68%, -2.96%] | 0.39% | 0.00% | 42 |
| 11/base/voi2 | 0.715243 | -5.19% | [-7.34%, -3.12%] | 0.39% | 0.00% | 41 |
| 23/base/margin | 0.727689 | -6.67% | [-9.47%, -4.17%] | 1.95% | 0.78% | 58 |
| 23/base/voi | 0.715243 | -3.62% | [-5.96%, -1.31%] | 3.12% | 0.39% | 43 |
| 23/base/voi2 | 0.715243 | -3.34% | [-5.68%, -1.11%] | 2.73% | 0.39% | 40 |
| 47/base/margin | 0.726927 | -5.20% | [-8.34%, -2.17%] | 4.30% | 1.56% | 63 |
| 47/base/voi | 0.782152 | 3.86% | [0.74%, 6.97%] | 11.72% | 2.73% | 32 |
| 47/base/voi2 | 0.782152 | 4.16% | [1.08%, 7.28%] | 11.33% | 2.73% | 32 |

## Language checks

Training layouts recur by design in the familiar control. The lexical challenge has separate status words and sentence frames. The checks mask sources, names, nouns, polarity and local time labels.

| Splits | Shared notices | Shared layouts |
| --- | ---: | ---: |
| calibration/test | 0 | 395 |
| train/calibration | 0 | 455 |
| train/test | 0 | 496 |
| train/validation | 0 | 0 |
| validation/calibration | 0 | 0 |
| validation/test | 0 | 0 |

Accuracy is per notice for seed 11. Fixes and breaks compare the paid estimate with the initial one.

| Stratum | Items | Cheap accuracy | Paid accuracy | Fixes | Breaks |
| --- | ---: | ---: | ---: | ---: | ---: |
| novel/binding | 41 | 56.10% | 39.02% | 5 | 12 |
| novel/consensus | 52 | 48.08% | 51.92% | 9 | 7 |
| novel/marked | 54 | 53.70% | 40.74% | 5 | 12 |
| test/binding | 289 | 48.10% | 47.75% | 49 | 50 |
| test/consensus | 420 | 91.67% | 98.33% | 34 | 6 |
| test/marked | 440 | 48.86% | 97.50% | 215 | 1 |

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
| Pair separation | 0.972 | 0.738 | 2.064 | 0.062 | 0.208 | 0.199 | 0.134 | 0.136 | 1028.576 |
| Entropy / price | 0.848 | 0.670 | 1.804 | 0.060 | 0.205 | 0.195 | 0.027 | 0.129 | 1178.927 |
| One-step value | 1.243 | 0.929 | 2.777 | 0.057 | 0.225 | 0.209 | 0.368 | 0.134 | 804.801 |
| Two-step value | 1.827 | 1.254 | 4.587 | 0.055 | 0.216 | 0.195 | 0.984 | 0.137 | 547.363 |
| Expected margin | 1.995 | 1.278 | 5.270 | 0.054 | 0.204 | 0.172 | 1.185 | 0.143 | 501.269 |
| Path first | 0.884 | 0.698 | 1.986 | 0.064 | 0.195 | 0.193 | 0.049 | 0.141 | 1131.224 |
| Region pairs | 2.047 | 0.945 | 6.166 | 0.057 | 0.212 | 0.201 | 1.191 | 0.142 | 488.490 |
| Random | 0.858 | 0.681 | 1.742 | 0.061 | 0.198 | 0.188 | 0.018 | 0.155 | 1165.745 |
| MLP ranker | 1.122 | 0.930 | 2.350 | 0.058 | 0.204 | 0.200 | 0.296 | 0.132 | 891.111 |
| Linear ranker | 1.227 | 0.787 | 2.328 | 0.078 | 0.247 | 0.244 | 0.211 | 0.157 | 815.183 |
| Read all | 0.773 | 0.543 | 1.510 | 0.060 | 0.190 | 0.050 | 0.000 | 0.209 | 1294.478 |
| Cheap only | 0.357 | 0.283 | 0.896 | 0.060 | 0.000 | 0.049 | 0.000 | 0.054 | 2800.455 |

Pair took 1.26 times the mean full-batch latency. Different coverage and reliability can make a timing comparison unsuitable for deployment.

| Pair versus | Mean time saved | Paired 95% interval | Faster blocks |
| --- | ---: | ---: | ---: |
| Cheap only | -172.27% | [-209.46%, -142.50%] | 15 |
| Entropy / price | -14.62% | [-28.19%, -4.07%] | 50 |
| Linear ranker | 20.75% | [3.05%, 37.47%] | 168 |
| Expected margin | 51.27% | [45.39%, 55.37%] | 230 |
| MLP ranker | 13.36% | [3.28%, 19.95%] | 217 |
| Path first | -9.98% | [-20.83%, -1.28%] | 58 |
| Random | -13.34% | [-24.97%, -4.35%] | 65 |
| Read all | -25.85% | [-49.51%, 0.85%] | 53 |
| Region pairs | 52.51% | [43.38%, 60.32%] | 208 |
| One-step value | 21.76% | [9.72%, 33.19%] | 214 |
| Two-step value | 46.78% | [42.48%, 50.02%] | 235 |

Intervals resample randomized blocks. They exclude changes in device, workload and training. The measured per-invocation means below group real paid calls by batch size in the primary base decision runs.

| Paid items per call | Invocations | Mean ms |
| --- | ---: | ---: |
| 1 | 9556 | 0.057 |
| 3 | 66 | 0.141 |
| 4 | 64 | 0.162 |
| 5 | 61 | 0.192 |
| 6 | 65 | 0.267 |

Peak process RSS for the whole run was 113.234 MiB. This includes training and analysis. Energy is unavailable. Setup and training times are separate in the summary. Timing covers one CPU process at concurrency one.

## Planning targets

These descriptive checks do not establish noninferiority. Eligibility here uses observed coverage at least 90% and marginal error at most 5%. Timing comparisons use the base decision controls.

| Target | Observed |
| --- | ---: |
| At least 30% fewer paid items | -2.63% |
| At least 90% coverage | 54.69% |
| Coverage difference at least -2 points | 3.52% |
| At most 5% marginal error | 5.86% |
| Marginal difference at most +1 point | 1.17% |
| At least 20% faster | No eligible live baseline |

## Cases for inspection

- Replay bad with `python -m aletheia replay --run runs/familiar-pilot-local --case 928f0eee11acd394740a6177`.
- Replay loss with `python -m aletheia replay --run runs/familiar-pilot-local --case a324ce0f02e4ce5571e75d28`.
- Replay paid success with `python -m aletheia replay --run runs/familiar-pilot-local --case 97903953adc428994ee09d4b`.

Replace the example run directory with the actual directory used. Examples minimize fact count, then world, vertex and edge counts within the primary test cases. Missing example categories had no match. The separate two-fact tied example is available through `demo --fixture overlap`.

## Challenge and leakage audit

These out-of-distribution rows carry no transferred risk guarantee. Paired success requires two correct answers. A wrong relation means no decision change when required or an unexpected change under renaming, among jointly answered pairs.

| Stratum | Policy | N | Price | Coverage | F / N | F / A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| concentrated | pair | 32 | 7.656 | 43.75% | 6.25% | 14.29% |
| concentrated | entropy | 32 | 7.750 | 37.50% | 3.12% | 8.33% |
| concentrated | voi | 32 | 7.781 | 43.75% | 6.25% | 14.29% |
| concentrated | voi2 | 32 | 7.781 | 43.75% | 6.25% | 14.29% |
| concentrated | margin | 32 | 7.688 | 43.75% | 6.25% | 14.29% |
| dense | pair | 32 | 6.156 | 62.50% | 3.12% | 5.00% |
| dense | entropy | 32 | 5.875 | 56.25% | 0.00% | 0.00% |
| dense | voi | 32 | 5.906 | 62.50% | 3.12% | 5.00% |
| dense | voi2 | 32 | 6.000 | 62.50% | 3.12% | 5.00% |
| dense | margin | 32 | 5.938 | 62.50% | 3.12% | 5.00% |
| large | pair | 32 | 7.438 | 56.25% | 12.50% | 22.22% |
| large | entropy | 32 | 7.062 | 53.12% | 12.50% | 23.53% |
| large | voi | 32 | 7.000 | 53.12% | 12.50% | 23.53% |
| large | voi2 | 32 | 7.000 | 53.12% | 12.50% | 23.53% |
| large | margin | 32 | 6.750 | 56.25% | 12.50% | 22.22% |
| mesh | pair | 32 | 11.562 | 25.00% | 6.25% | 25.00% |
| mesh | entropy | 32 | 10.969 | 25.00% | 6.25% | 25.00% |
| mesh | voi | 32 | 11.031 | 28.12% | 6.25% | 22.22% |
| mesh | voi2 | 32 | 11.031 | 28.12% | 6.25% | 22.22% |
| mesh | margin | 32 | 10.719 | 28.12% | 6.25% | 22.22% |
| novel | pair | 32 | 8.156 | 12.50% | 0.00% | 0.00% |
| novel | entropy | 32 | 8.156 | 12.50% | 0.00% | 0.00% |
| novel | voi | 32 | 8.156 | 12.50% | 0.00% | 0.00% |
| novel | voi2 | 32 | 8.156 | 12.50% | 0.00% | 0.00% |
| novel | margin | 32 | 8.156 | 12.50% | 0.00% | 0.00% |

| Pairs | Policy | Groups | Both answered | Both correct | Wrong relation / both |
| --- | ---: | ---: | ---: | ---: | ---: |
| change | pair | 32 | 25.00% | 9.38% | 62.50% |
| change | entropy | 32 | 18.75% | 6.25% | 66.67% |
| change | voi | 32 | 31.25% | 12.50% | 60.00% |
| change | voi2 | 32 | 28.12% | 9.38% | 66.67% |
| change | margin | 32 | 25.00% | 9.38% | 62.50% |
| invariant | pair | 32 | 28.12% | 28.12% | 0.00% |
| invariant | entropy | 32 | 25.00% | 25.00% | 0.00% |
| invariant | voi | 32 | 31.25% | 31.25% | 0.00% |
| invariant | voi2 | 32 | 31.25% | 31.25% | 0.00% |
| invariant | margin | 32 | 28.12% | 28.12% | 0.00% |

The following add-one count probes train on training groups only. Each cell is test accuracy. Word counts may convey genuine label information. A low score does not rule out other shortcuts.

| Probe | Fact bit | Reachable |
| --- | ---: | ---: |
| bag | 64.32% | 62.50% |
| degrees | 50.65% | 69.92% |
| edges | 51.44% | 59.38% |
| format | 49.00% | 58.20% |
| length | 51.44% | 60.16% |
| lines | 49.78% | 69.92% |
| name | 47.61% | 68.36% |
| positions | 53.79% | 56.64% |
| price | 48.74% | 69.53% |
| template | 49.78% | 66.41% |
| Prevalence | 50.22% | 69.92% |
| Train majority | 49.78% | 69.92% |

## Provenance and limits

Generated groups total 871. Counts by split are `{"calibration":199,"change":64,"concentrated":32,"dense":32,"invariant":64,"large":32,"mesh":32,"novel":32,"test":256,"train":128,"validation":64}`. Generator rejections are `{"no_disjoint_one_bit_flip":5}`. Training, validation, calibration and test use 128, 64, 199 and 256 groups respectively.

The bounded audit compared 400 additional graphs and rejected 6,084 altered proofs. Across mixed settings, 24,096 online prefixes matched replay. An internally valid proof can omit the real world. The stopping guarantee assumes exchangeability and a frozen pipeline. The generator and short notices limit external validity. No energy counter, GPU benchmark or external replication is available.

The pilots use overlapping decision regions, established in [Javdani et al.](https://proceedings.mlr.press/v33/javdani14.html), and an episode maximum related to [selection-safe early exits](https://arxiv.org/abs/2610.20773). The pair-cut and path-first selectors are simplified controls. No priority or approximation claim is made.

Source `b6d84c0f66697607bc6b0b46614cd2a350b3e0a17cc07bde19f8604812875c75`. Semantic digest `3002c3e41a43e5d223e4b432e2b958597387205fd3febf119ca12c66831b0659`. Bundle index `38d81c7fae204e73065850834a328145bf9c1c1bcb185fc0a786fca2deede179`. Use the separate verify command for a full semantic replay. The report checks file integrity before reading stored summaries.

[All operating points](operating.csv) · [Exact settings](exact.csv) · [Challenges](challenges.csv) · [Timing components](latency.csv) · [Thresholds](thresholds.csv) · [Summary](summary.json)

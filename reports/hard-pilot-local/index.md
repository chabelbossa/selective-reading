# Selective reading | local | hard-pilot

Exploratory local evidence. Run `hard-pilot-local-a2f32a089f09`, 2026-12-19 UTC. The primary comparison uses seed 11 and 256 held-out groups. Each request counts, including abstentions.

Pair separation spent **1558** acquisition units and entropy spent **1728**. The estimated saving was **9.84%** with a paired 95% interval of [6.42%, 13.27%]. Pair answered 172 requests and got 12 wrong. Entropy answered 149 and got 7 wrong.

![Paid price versus coverage for each policy](cost-coverage.svg)

## Paired primary comparison

Graph-level percentile bootstrap with 2,000 resamples. All intervals condition on the fitted readers, selector and calibration set. Positive savings favor pair. Differences in coverage and bad returns subtract entropy from pair.

| Measure | Estimate | 95% interval | Undefined draws |
| --- | ---: | ---: | ---: |
| Price saved per request | 0.664 | [0.430, 0.902] | 0 |
| Price saved | 9.84% | [6.42%, 13.27%] | 0 |
| Reads saved per request | 0.289 | [0.180, 0.395] | 0 |
| Reads saved | 8.26% | [5.12%, 11.31%] | 0 |
| Coverage difference | 8.98% | [5.47%, 12.89%] | 0 |
| Marginal error difference | 1.95% | [0.39%, 3.91%] | 0 |

Pair cost less on 63 and more on 20 of 256 requests. Both methods answered 148. On that selection-biased subset the mean prices were 4.189 and 5.007, respectively.

## Operating points

Wilson intervals describe individual rates. The rank argument concerns marginal bad returns across calibration and future episodes. It gives no guarantee for errors among answers, shifted groups or one fitted threshold.

| Policy | A / N | F | Coverage | F / N | F / A | Correct / N | Price | Reads | Paid calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair separation | 172/256 | 12 | 67.19% | 4.69% | 6.98% | 62.50% | 6.086 | 3.211 | 3.211 |
| Entropy / price | 149/256 | 7 | 58.20% | 2.73% | 4.70% | 55.47% | 6.750 | 3.500 | 3.500 |
| One-step value | 173/256 | 11 | 67.58% | 4.30% | 6.36% | 63.28% | 5.934 | 3.066 | 3.066 |
| Two-step value | 173/256 | 11 | 67.58% | 4.30% | 6.36% | 63.28% | 5.938 | 3.070 | 3.070 |
| Expected margin | 161/256 | 9 | 62.89% | 3.52% | 5.59% | 59.38% | 6.035 | 3.051 | 3.051 |
| Path first | 167/256 | 10 | 65.23% | 3.91% | 5.99% | 61.33% | 6.457 | 3.277 | 3.277 |
| Region pairs | 172/256 | 12 | 67.19% | 4.69% | 6.98% | 62.50% | 6.141 | 3.238 | 3.238 |
| Random | 173/256 | 11 | 67.58% | 4.30% | 6.36% | 63.28% | 6.805 | 3.418 | 3.418 |
| MLP ranker | 175/256 | 11 | 68.36% | 4.30% | 6.29% | 64.06% | 6.293 | 3.234 | 3.234 |
| Linear ranker | 175/256 | 10 | 68.36% | 3.91% | 5.71% | 64.45% | 6.535 | 3.336 | 3.336 |
| Read all | 189/256 | 13 | 73.83% | 5.08% | 6.88% | 68.75% | 9.059 | 4.488 | 1.000 |
| Cheap only | 104/256 | 15 | 40.62% | 5.86% | 14.42% | 34.77% | 0.000 | 0.000 | 0.000 |

| Policy | Coverage 95% | Marginal 95% | Conditional 95% | Unavailable | False no-plan | Excess |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair separation | [61.22%, 72.65%] | [2.70%, 8.01%] | [4.04%, 11.80%] | 8 | 3 | 1 |
| Entropy / price | [52.08%, 64.08%] | [1.33%, 5.54%] | [2.29%, 9.38%] | 4 | 2 | 1 |
| Read all | [68.12%, 78.83%] | [2.99%, 8.49%] | [4.06%, 11.41%] | 9 | 2 | 2 |
| Cheap only | [34.79%, 46.74%] | [3.58%, 9.44%] | [8.94%, 22.44%] | 11 | 3 | 1 |

Forced-answer error at the cheap prefix was 36.33%. After all paid readings it was 12.11%. The forced controls do not use a calibrated exit. The CSV retains regret histograms, invalid counts and full accounting.

## Calibration and score controls

The primary cutoff is rank 190 of 199 at nominal risk 0.05. Scores below are fractions of the integer grid. Strict exceedance is required. Each selector has its own trajectory maximum. The world and decision rules both compare the proposal margin to their respective cutoff. The confidence rule checks only a representative world.

| Selector | Rule | Cutoff | Price | Coverage | F / N | F / A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| pair | decision | 0.530606 | 6.086 | 67.19% | 4.69% | 6.98% |
| pair | world | 0.711316 | 7.867 | 42.58% | 1.17% | 2.75% |
| pair | confidence | 0.837938 | 5.242 | 60.55% | 6.25% | 10.32% |
| entropy | decision | 0.592856 | 6.750 | 58.20% | 2.73% | 4.70% |
| entropy | world | 0.724684 | 7.816 | 40.62% | 1.17% | 2.88% |
| entropy | confidence | 0.837938 | 5.621 | 60.55% | 5.86% | 9.68% |

Against its own world rule, pair used fewer reads on 98 cases, more on 0 and returned 63 additional answers. The full calibration trajectories for pair represent 855 paid items and 1732 acquisition units. Offline replay shares predictions. Deployment totals exclude training and calibration. Add the fixed calibration price divided by the intended deployment volume for amortized cost.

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
| 11 | bigram | 1149 | 87.03% | 0.082 | 0.049 | 270 | 46 | 0.060 |
| 11 | cheap | 1149 | 67.54% | 0.194 | 0.090 | n/a | n/a | 0.039 |
| 11 | paid | 1149 | 87.90% | 0.088 | 0.024 | 272 | 38 | 0.131 |
| 23 | bigram | 1149 | 87.38% | 0.080 | 0.045 | 268 | 40 | 0.056 |
| 23 | cheap | 1149 | 67.54% | 0.194 | 0.090 | n/a | n/a | 0.036 |
| 23 | paid | 1149 | 86.77% | 0.090 | 0.045 | 267 | 46 | 0.127 |
| 47 | bigram | 1149 | 87.47% | 0.082 | 0.049 | 268 | 39 | 0.055 |
| 47 | cheap | 1149 | 67.54% | 0.194 | 0.090 | n/a | n/a | 0.036 |
| 47 | paid | 1149 | 87.38% | 0.092 | 0.054 | 265 | 37 | 0.124 |

Acquisition training used 11,780 E states and 28,815 actions. 527 states had multiple optimal actions. The linear scorer has 13 parameters and the MLP has 225. Applying these rankers to N is a transfer test. Reader calibration uses ten equal-width probability bins. Fixes and breaks compare every potential paid label to the cheap label, with a positive prediction at 0.5.

## Seed and sensitivity checks

The same groups recur across seeds and variants. Each changed pipeline gets a fresh calibration. Epsilon is in execution credits.

| Seed / variant | Saving | 95% interval | Reads saved | Pair coverage | Pair F / N | Entropy coverage | Entropy F / N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 11/base | 9.84% | [6.42%, 13.27%] | 8.26% | 67.19% | 4.69% | 58.20% | 2.73% |
| 11/bigram | 15.78% | [12.10%, 19.68%] | 14.23% | 73.05% | 3.91% | 67.19% | 3.52% |
| 11/epsilon1 | 0.96% | [-2.24%, 4.00%] | 0.97% | 67.19% | 4.69% | 67.97% | 5.08% |
| 11/epsilon3 | 2.05% | [-1.03%, 5.25%] | 2.12% | 67.97% | 5.08% | 68.75% | 5.08% |
| 11/unit | 5.30% | [1.32%, 9.17%] | 5.30% | 67.58% | 4.69% | 58.98% | 3.12% |
| 23/base | 16.17% | [12.39%, 19.90%] | 13.63% | 68.36% | 5.08% | 51.95% | 2.34% |
| 47/base | 5.62% | [2.36%, 9.06%] | 4.91% | 65.23% | 5.08% | 54.69% | 1.56% |

## Additional acquisition comparisons

All methods see the same current estimates. Value uses the largest posterior mass covered by one valid decision. Two-step value prices an optional second query in each outcome. Expected margin simulates replacement of an estimate. Each uses a paid response model fitted on validation groups alone. Thresholds affect only stopping.

Savings are relative to the named alternative. Coverage and error differences subtract that alternative from pair. These comparisons are exploratory, with no multiplicity adjustment.

| Seed / selector | Its cutoff | Pair saving | 95% interval | Coverage Δ | Bad / N Δ | Pair dearer |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 11/base/margin | 0.566970 | -0.84% | [-4.49%, 2.59%] | 4.30% | 1.17% | 53 |
| 11/base/voi | 0.536359 | -2.57% | [-5.35%, 0.13%] | -0.39% | 0.39% | 43 |
| 11/base/voi2 | 0.536359 | -2.50% | [-5.34%, 0.07%] | -0.39% | 0.39% | 39 |
| 23/base/margin | 0.638222 | 10.51% | [7.04%, 13.90%] | 13.28% | 2.34% | 28 |
| 23/base/voi | 0.553145 | 0.94% | [-2.26%, 4.13%] | 1.95% | 0.78% | 39 |
| 23/base/voi2 | 0.553145 | 0.51% | [-2.70%, 3.72%] | 1.95% | 0.78% | 36 |
| 47/base/margin | 0.675876 | 0.73% | [-2.88%, 4.69%] | 8.98% | 3.12% | 49 |
| 47/base/voi | 0.614352 | -4.19% | [-6.44%, -2.01%] | 0.00% | 0.00% | 44 |
| 47/base/voi2 | 0.614352 | -4.63% | [-6.79%, -2.58%] | -0.39% | 0.00% | 41 |

## Language checks

The training, validation and pooled evaluation sentence banks are disjoint after masking. Calibration and test share a sentence inventory and use distinct combinations. The lexical challenge has separate status words and sentence frames. The checks mask sources, names, nouns, polarity and local time labels.

| Splits | Shared notices | Shared layouts |
| --- | ---: | ---: |
| calibration/test | 0 | 0 |
| train/calibration | 0 | 0 |
| train/test | 0 | 0 |
| train/validation | 0 | 0 |
| validation/calibration | 0 | 0 |
| validation/test | 0 | 0 |

Accuracy is per notice for seed 11. Fixes and breaks compare the paid estimate with the initial one.

| Stratum | Items | Cheap accuracy | Paid accuracy | Fixes | Breaks |
| --- | ---: | ---: | ---: | ---: | ---: |
| novel/binding | 41 | 56.10% | 39.02% | 5 | 12 |
| novel/consensus | 52 | 48.08% | 51.92% | 9 | 7 |
| novel/marked | 54 | 53.70% | 40.74% | 5 | 12 |
| test/binding | 289 | 45.33% | 53.98% | 61 | 36 |
| test/consensus | 420 | 99.76% | 100.00% | 1 | 0 |
| test/marked | 440 | 51.36% | 98.64% | 210 | 2 |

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
| Pair separation | 0.875 | 0.751 | 1.881 | 0.053 | 0.149 | 0.166 | 0.109 | 0.164 | 1142.325 |
| Entropy / price | 0.811 | 0.675 | 1.615 | 0.053 | 0.164 | 0.189 | 0.025 | 0.145 | 1232.979 |
| One-step value | 1.047 | 0.863 | 2.335 | 0.052 | 0.141 | 0.166 | 0.283 | 0.170 | 955.180 |
| Two-step value | 1.698 | 1.152 | 4.380 | 0.053 | 0.156 | 0.173 | 0.898 | 0.171 | 588.828 |
| Expected margin | 1.826 | 1.128 | 5.045 | 0.052 | 0.161 | 0.152 | 1.067 | 0.158 | 547.794 |
| Path first | 0.800 | 0.684 | 1.642 | 0.051 | 0.146 | 0.168 | 0.040 | 0.162 | 1249.994 |
| Region pairs | 1.756 | 0.922 | 5.688 | 0.050 | 0.161 | 0.172 | 0.877 | 0.257 | 569.408 |
| Random | 0.796 | 0.667 | 1.597 | 0.052 | 0.152 | 0.174 | 0.016 | 0.168 | 1256.354 |
| MLP ranker | 1.040 | 0.858 | 2.254 | 0.056 | 0.150 | 0.171 | 0.253 | 0.175 | 961.077 |
| Linear ranker | 0.945 | 0.760 | 2.047 | 0.056 | 0.163 | 0.174 | 0.144 | 0.168 | 1058.069 |
| Read all | 0.694 | 0.571 | 1.427 | 0.052 | 0.169 | 0.045 | 0.000 | 0.191 | 1440.378 |
| Cheap only | 0.426 | 0.319 | 0.876 | 0.053 | 0.000 | 0.044 | 0.000 | 0.094 | 2346.782 |

Pair took 1.26 times the mean full-batch latency. Different coverage and reliability can make a timing comparison unsuitable for deployment.

| Pair versus | Mean time saved | Paired 95% interval | Faster blocks |
| --- | ---: | ---: | ---: |
| Cheap only | -105.44% | [-153.78%, -54.15%] | 12 |
| Entropy / price | -7.94% | [-15.96%, 1.60%] | 78 |
| Linear ranker | 7.38% | [2.11%, 13.13%] | 171 |
| Expected margin | 52.05% | [49.24%, 54.62%] | 236 |
| MLP ranker | 15.87% | [12.36%, 19.08%] | 215 |
| Path first | -9.43% | [-13.40%, -5.51%] | 86 |
| Random | -9.98% | [-14.43%, -5.79%] | 77 |
| Read all | -26.09% | [-32.03%, -20.30%] | 79 |
| Region pairs | 50.15% | [44.32%, 55.83%] | 222 |
| One-step value | 16.38% | [13.20%, 19.29%] | 207 |
| Two-step value | 48.45% | [45.77%, 50.74%] | 239 |

Intervals resample randomized blocks. They exclude changes in device, workload and training. The measured per-invocation means below group real paid calls by batch size in the primary base decision runs.

| Paid items per call | Invocations | Mean ms |
| --- | ---: | ---: |
| 1 | 8295 | 0.048 |
| 3 | 66 | 0.118 |
| 4 | 64 | 0.144 |
| 5 | 61 | 0.190 |
| 6 | 65 | 0.225 |

Peak process RSS for the whole run was 112.297 MiB. This includes training and analysis. Energy is unavailable. Setup and training times are separate in the summary. Timing covers one CPU process at concurrency one.

## Planning targets

These descriptive checks do not establish noninferiority. Eligibility here uses observed coverage at least 90% and marginal error at most 5%. Timing comparisons use the base decision controls.

| Target | Observed |
| --- | ---: |
| At least 30% fewer paid items | 8.26% |
| At least 90% coverage | 67.19% |
| Coverage difference at least -2 points | 8.98% |
| At most 5% marginal error | 4.69% |
| Marginal difference at most +1 point | 1.95% |
| At least 20% faster | No eligible live baseline |

## Cases for inspection

- Replay bad with `python -m aletheia replay --run runs/hard-pilot-local --case cd212e4ccdf29532ff9a9e31`.
- Replay loss with `python -m aletheia replay --run runs/hard-pilot-local --case bed11beb1560a5e949ce60ca`.
- Replay paid success with `python -m aletheia replay --run runs/hard-pilot-local --case 3d70fe70d13ef0fdf66ae196`.

Replace the example run directory with the actual directory used. Examples minimize fact count, then world, vertex and edge counts within the primary test cases. Missing example categories had no match. The separate two-fact tied example is available through `demo --fixture overlap`.

## Challenge and leakage audit

These out-of-distribution rows carry no transferred risk guarantee. Paired success requires two correct answers. A wrong relation means no decision change when required or an unexpected change under renaming, among jointly answered pairs.

| Stratum | Policy | N | Price | Coverage | F / N | F / A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| concentrated | pair | 32 | 6.844 | 59.38% | 12.50% | 21.05% |
| concentrated | entropy | 32 | 7.156 | 53.12% | 12.50% | 23.53% |
| concentrated | voi | 32 | 6.875 | 62.50% | 12.50% | 20.00% |
| concentrated | voi2 | 32 | 6.906 | 62.50% | 12.50% | 20.00% |
| concentrated | margin | 32 | 6.438 | 56.25% | 12.50% | 22.22% |
| dense | pair | 32 | 5.438 | 78.12% | 0.00% | 0.00% |
| dense | entropy | 32 | 4.938 | 71.88% | 0.00% | 0.00% |
| dense | voi | 32 | 4.562 | 78.12% | 0.00% | 0.00% |
| dense | voi2 | 32 | 4.562 | 78.12% | 0.00% | 0.00% |
| dense | margin | 32 | 3.969 | 75.00% | 0.00% | 0.00% |
| large | pair | 32 | 6.094 | 65.62% | 6.25% | 9.52% |
| large | entropy | 32 | 6.438 | 59.38% | 6.25% | 10.53% |
| large | voi | 32 | 5.875 | 65.62% | 6.25% | 9.52% |
| large | voi2 | 32 | 5.875 | 65.62% | 6.25% | 9.52% |
| large | margin | 32 | 5.781 | 62.50% | 6.25% | 10.00% |
| mesh | pair | 32 | 10.438 | 34.38% | 12.50% | 36.36% |
| mesh | entropy | 32 | 10.781 | 34.38% | 12.50% | 36.36% |
| mesh | voi | 32 | 10.062 | 37.50% | 12.50% | 33.33% |
| mesh | voi2 | 32 | 10.094 | 37.50% | 12.50% | 33.33% |
| mesh | margin | 32 | 9.312 | 46.88% | 15.62% | 33.33% |
| novel | pair | 32 | 7.938 | 18.75% | 0.00% | 0.00% |
| novel | entropy | 32 | 7.938 | 18.75% | 0.00% | 0.00% |
| novel | voi | 32 | 7.938 | 18.75% | 0.00% | 0.00% |
| novel | voi2 | 32 | 7.938 | 18.75% | 0.00% | 0.00% |
| novel | margin | 32 | 7.938 | 18.75% | 0.00% | 0.00% |

| Pairs | Policy | Groups | Both answered | Both correct | Wrong relation / both |
| --- | ---: | ---: | ---: | ---: | ---: |
| change | pair | 32 | 34.38% | 25.00% | 27.27% |
| change | entropy | 32 | 31.25% | 25.00% | 20.00% |
| change | voi | 32 | 37.50% | 25.00% | 33.33% |
| change | voi2 | 32 | 37.50% | 25.00% | 33.33% |
| change | margin | 32 | 37.50% | 25.00% | 33.33% |
| invariant | pair | 32 | 43.75% | 43.75% | 0.00% |
| invariant | entropy | 32 | 28.12% | 28.12% | 0.00% |
| invariant | voi | 32 | 40.62% | 40.62% | 0.00% |
| invariant | voi2 | 32 | 40.62% | 40.62% | 0.00% |
| invariant | margin | 32 | 34.38% | 34.38% | 0.00% |

The following add-one count probes train on training groups only. Each cell is test accuracy. Word counts may convey genuine label information. A low score does not rule out other shortcuts.

| Probe | Fact bit | Reachable |
| --- | ---: | ---: |
| bag | 67.71% | 30.08% |
| degrees | 50.65% | 69.92% |
| edges | 51.44% | 59.38% |
| format | 49.00% | 39.06% |
| length | 50.30% | 51.17% |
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

Source `b6d84c0f66697607bc6b0b46614cd2a350b3e0a17cc07bde19f8604812875c75`. Semantic digest `94b674d51e61b151c7d89959bb5ab1c590647a3ac6fdbf9c8cfa61a67ac86ac4`. Bundle index `c2f7ac4123f190e5209a5b78cf478edb1857eb7463ad3b064cfa0a2fbee7c487`. Use the separate verify command for a full semantic replay. The report checks file integrity before reading stored summaries.

[All operating points](operating.csv) · [Exact settings](exact.csv) · [Challenges](challenges.csv) · [Timing components](latency.csv) · [Thresholds](thresholds.csv) · [Summary](summary.json)

# Selective reading | simulated | hard-pilot

Exploratory local evidence. Run `hard-pilot-simulated-9e062342614f`, 2026-12-19 UTC. The primary comparison uses seed 11 and 256 held-out groups. Each request counts, including abstentions.

Pair separation spent **1812** acquisition units and entropy spent **1894**. The estimated saving was **4.33%** with a paired 95% interval of [1.02%, 7.54%]. Pair answered 120 requests and got 11 wrong. Entropy answered 83 and got 10 wrong.

![Paid price versus coverage for each policy](cost-coverage.svg)

## Paired primary comparison

Graph-level percentile bootstrap with 2,000 resamples. All intervals condition on the fitted readers, selector and calibration set. Positive savings favor pair. Differences in coverage and bad returns subtract entropy from pair.

| Measure | Estimate | 95% interval | Undefined draws |
| --- | ---: | ---: | ---: |
| Price saved per request | 0.320 | [0.074, 0.570] | 0 |
| Price saved | 4.33% | [1.02%, 7.54%] | 0 |
| Reads saved per request | 0.156 | [0.047, 0.266] | 0 |
| Reads saved | 4.17% | [1.22%, 7.12%] | 0 |
| Coverage difference | 14.45% | [9.38%, 19.53%] | 0 |
| Marginal error difference | 0.39% | [-1.56%, 2.34%] | 0 |

Pair cost less on 40 and more on 18 of 256 requests. Both methods answered 79. On that selection-biased subset the mean prices were 3.696 and 3.835, respectively.

## Operating points

Wilson intervals describe individual rates. The rank argument concerns marginal bad returns across calibration and future episodes. It gives no guarantee for errors among answers, shifted groups or one fitted threshold.

| Policy | A / N | F | Coverage | F / N | F / A | Correct / N | Price | Reads | Paid calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair separation | 120/256 | 11 | 46.88% | 4.30% | 9.17% | 42.58% | 7.078 | 3.590 | 3.590 |
| Entropy / price | 83/256 | 10 | 32.42% | 3.91% | 12.05% | 28.52% | 7.398 | 3.746 | 3.746 |
| One-step value | 84/256 | 8 | 32.81% | 3.12% | 9.52% | 29.69% | 7.375 | 3.707 | 3.707 |
| Two-step value | 83/256 | 10 | 32.42% | 3.91% | 12.05% | 28.52% | 7.434 | 3.738 | 3.738 |
| Expected margin | 83/256 | 10 | 32.42% | 3.91% | 12.05% | 28.52% | 7.266 | 3.625 | 3.625 |
| Path first | 97/256 | 8 | 37.89% | 3.12% | 8.25% | 34.77% | 7.391 | 3.695 | 3.695 |
| Region pairs | 121/256 | 13 | 47.27% | 5.08% | 10.74% | 42.19% | 7.027 | 3.578 | 3.578 |
| Random | 77/256 | 7 | 30.08% | 2.73% | 9.09% | 27.34% | 7.766 | 3.859 | 3.859 |
| MLP ranker | 113/256 | 10 | 44.14% | 3.91% | 8.85% | 40.23% | 7.406 | 3.715 | 3.715 |
| Linear ranker | 98/256 | 9 | 38.28% | 3.52% | 9.18% | 34.77% | 7.691 | 3.852 | 3.852 |
| Read all | 146/256 | 13 | 57.03% | 5.08% | 8.90% | 51.95% | 9.059 | 4.488 | 1.000 |
| Cheap only | 82/256 | 13 | 32.03% | 5.08% | 15.85% | 26.95% | 0.000 | 0.000 | 0.000 |

| Policy | Coverage 95% | Marginal 95% | Conditional 95% | Unavailable | False no-plan | Excess |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair separation | [40.85%, 52.99%] | [2.42%, 7.53%] | [5.20%, 15.67%] | 7 | 3 | 1 |
| Entropy / price | [26.98%, 38.38%] | [2.14%, 7.04%] | [6.68%, 20.78%] | 7 | 3 | 0 |
| Read all | [50.91%, 62.95%] | [2.99%, 8.49%] | [5.28%, 14.64%] | 8 | 4 | 1 |
| Cheap only | [26.62%, 37.98%] | [2.99%, 8.49%] | [9.51%, 25.26%] | 11 | 2 | 0 |

Forced-answer error at the cheap prefix was 26.17%. After all paid readings it was 12.89%. The forced controls do not use a calibrated exit. The CSV retains regret histograms, invalid counts and full accounting.

## Calibration and score controls

The primary cutoff is rank 190 of 199 at nominal risk 0.05. Scores below are fractions of the integer grid. Strict exceedance is required. Each selector has its own trajectory maximum. The world and decision rules both compare the proposal margin to their respective cutoff. The confidence rule checks only a representative world.

| Selector | Rule | Cutoff | Price | Coverage | F / N | F / A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| pair | decision | 0.589387 | 7.078 | 46.88% | 4.30% | 9.17% |
| pair | world | 0.712780 | 8.066 | 16.41% | 0.78% | 4.76% |
| pair | confidence | 0.889720 | 6.469 | 33.59% | 5.08% | 15.12% |
| entropy | decision | 0.650658 | 7.398 | 32.42% | 3.91% | 12.05% |
| entropy | world | 0.733499 | 8.145 | 13.28% | 1.56% | 11.76% |
| entropy | confidence | 0.915874 | 7.348 | 23.83% | 2.73% | 11.48% |

Against its own world rule, pair used fewer reads on 53 cases, more on 0 and returned 78 additional answers. The full calibration trajectories for pair represent 855 paid items and 1732 acquisition units. Offline replay shares predictions. Deployment totals exclude training and calibration. Add the fixed calibration price divided by the intended deployment volume for amortized cost.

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

Artificial errors only. Cheap and paid flip probabilities are 0.20 and 0.08. The correlated stratum adds a shared 0.15 flip event. Timing here measures retrieval and planner work only.

| Seed | Reader | Items | Accuracy | Brier | ECE | Fixes | Breaks | ms / batch |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 11 | cheap | 1149 | 79.90% | 0.174 | 0.098 | n/a | n/a | n/a |
| 11 | paid | 1149 | 91.64% | 0.095 | 0.107 | 215 | 80 | n/a |
| 23 | cheap | 1149 | 79.37% | 0.186 | 0.133 | n/a | n/a | n/a |
| 23 | paid | 1149 | 92.52% | 0.086 | 0.106 | 221 | 70 | n/a |
| 47 | cheap | 1149 | 77.55% | 0.191 | 0.110 | n/a | n/a | n/a |
| 47 | paid | 1149 | 91.47% | 0.097 | 0.112 | 236 | 76 | n/a |

Acquisition training used 11,780 E states and 28,815 actions. 527 states had multiple optimal actions. The linear scorer has 13 parameters and the MLP has 225. Applying these rankers to N is a transfer test. Reader calibration uses ten equal-width probability bins. Fixes and breaks compare every potential paid label to the cheap label, with a positive prediction at 0.5.

## Seed and sensitivity checks

The same groups recur across seeds and variants. Each changed pipeline gets a fresh calibration. Epsilon is in execution credits.

| Seed / variant | Saving | 95% interval | Reads saved | Pair coverage | Pair F / N | Entropy coverage | Entropy F / N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 11/base | 4.33% | [1.02%, 7.54%] | 4.17% | 46.88% | 4.30% | 32.42% | 3.91% |
| 11/epsilon1 | 4.15% | [0.86%, 7.43%] | 3.99% | 47.66% | 4.30% | 33.20% | 3.91% |
| 11/epsilon3 | 5.09% | [1.35%, 8.52%] | 4.47% | 51.56% | 4.30% | 36.72% | 4.30% |
| 11/unit | -1.29% | [-4.79%, 1.99%] | -1.29% | 40.23% | 3.91% | 32.03% | 3.91% |
| 23/base | -3.29% | [-4.94%, -1.79%] | -2.92% | 34.38% | 3.12% | 36.33% | 3.52% |
| 47/base | 6.19% | [2.48%, 10.11%] | 6.15% | 47.27% | 6.64% | 41.41% | 4.69% |

## Additional acquisition comparisons

All methods see the same current estimates. Value uses the largest posterior mass covered by one valid decision. Two-step value prices an optional second query in each outcome. Expected margin simulates replacement of an estimate. Each uses a paid response model fitted on validation groups alone. Thresholds affect only stopping.

Savings are relative to the named alternative. Coverage and error differences subtract that alternative from pair. These comparisons are exploratory, with no multiplicity adjustment.

| Seed / selector | Its cutoff | Pair saving | 95% interval | Coverage Δ | Bad / N Δ | Pair dearer |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 11/base/margin | 0.668139 | 2.58% | [-0.88%, 6.08%] | 14.45% | 0.39% | 29 |
| 11/base/voi | 0.650658 | 4.03% | [1.04%, 6.98%] | 14.06% | 1.17% | 20 |
| 11/base/voi2 | 0.650658 | 4.78% | [1.66%, 8.09%] | 14.45% | 0.39% | 18 |
| 23/base/margin | 0.680277 | -1.18% | [-3.53%, 1.25%] | 5.08% | -1.95% | 29 |
| 23/base/voi | 0.627509 | -4.05% | [-6.07%, -2.24%] | -4.69% | -1.17% | 33 |
| 23/base/voi2 | 0.627509 | -4.22% | [-6.21%, -2.49%] | -4.69% | -1.17% | 33 |
| 47/base/margin | 0.620783 | 3.75% | [-0.06%, 7.82%] | 5.47% | 2.34% | 30 |
| 47/base/voi | 0.559293 | -4.58% | [-7.67%, -1.80%] | -1.95% | 0.78% | 36 |
| 47/base/voi2 | 0.559293 | -2.90% | [-5.28%, -0.66%] | -0.78% | 1.17% | 31 |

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
| novel/binding | 41 | 73.17% | 95.12% | 10 | 1 |
| novel/consensus | 52 | 80.77% | 94.23% | 9 | 2 |
| novel/marked | 54 | 87.04% | 87.04% | 5 | 5 |
| test/binding | 289 | 78.20% | 93.77% | 60 | 15 |
| test/consensus | 420 | 80.95% | 88.57% | 71 | 39 |
| test/marked | 440 | 80.00% | 93.18% | 84 | 26 |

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
| Pair separation | 0.583 | 0.442 | 1.434 | 0.001 | 0.002 | 0.162 | 0.105 | 0.116 | 1715.666 |
| Entropy / price | 0.427 | 0.348 | 0.976 | 0.001 | 0.001 | 0.158 | 0.019 | 0.073 | 2343.286 |
| One-step value | 0.794 | 0.554 | 1.654 | 0.001 | 0.002 | 0.236 | 0.287 | 0.074 | 1259.847 |
| Two-step value | 1.296 | 0.831 | 3.483 | 0.001 | 0.002 | 0.172 | 0.863 | 0.070 | 771.317 |
| Expected margin | 1.446 | 0.794 | 4.083 | 0.001 | 0.002 | 0.151 | 1.044 | 0.069 | 691.596 |
| Path first | 0.473 | 0.373 | 1.080 | 0.001 | 0.001 | 0.161 | 0.040 | 0.085 | 2112.338 |
| Region pairs | 1.344 | 0.610 | 4.935 | 0.001 | 0.002 | 0.161 | 0.824 | 0.158 | 743.958 |
| Random | 0.423 | 0.340 | 1.056 | 0.001 | 0.001 | 0.166 | 0.015 | 0.063 | 2363.213 |
| MLP ranker | 0.719 | 0.612 | 1.687 | 0.001 | 0.002 | 0.165 | 0.249 | 0.100 | 1391.607 |
| Linear ranker | 0.581 | 0.467 | 1.370 | 0.001 | 0.002 | 0.174 | 0.135 | 0.081 | 1721.922 |
| Read all | 0.381 | 0.301 | 0.884 | 0.001 | 0.001 | 0.046 | 0.000 | 0.134 | 2621.317 |
| Cheap only | 0.354 | 0.214 | 0.773 | 0.001 | 0.000 | 0.099 | 0.000 | 0.074 | 2826.856 |

Peak process RSS for the whole run was 105.016 MiB. This includes training and analysis. Energy is unavailable. Setup and training times are separate in the summary. Timing covers one CPU process at concurrency one.

## Planning targets

These descriptive checks do not establish noninferiority. Eligibility here uses observed coverage at least 90% and marginal error at most 5%. Timing comparisons use the base decision controls.

| Target | Observed |
| --- | ---: |
| At least 30% fewer paid items | 4.17% |
| At least 90% coverage | 46.88% |
| Coverage difference at least -2 points | 14.45% |
| At most 5% marginal error | 4.30% |
| Marginal difference at most +1 point | 0.39% |
| At least 20% faster | No eligible live baseline |

## Cases for inspection

- Replay bad with `python -m aletheia replay --run runs/hard-pilot-sim --case 4dbd7b1cfe54fc8578a5af5b`.
- Replay loss with `python -m aletheia replay --run runs/hard-pilot-sim --case c1620c6e8f51a7e391419071`.
- Replay paid success with `python -m aletheia replay --run runs/hard-pilot-sim --case 97903953adc428994ee09d4b`.

Replace the example run directory with the actual directory used. Examples minimize fact count, then world, vertex and edge counts within the primary test cases. Missing example categories had no match. The separate two-fact tied example is available through `demo --fixture overlap`.

## Challenge and leakage audit

These out-of-distribution rows carry no transferred risk guarantee. Paired success requires two correct answers. A wrong relation means no decision change when required or an unexpected change under renaming, among jointly answered pairs.

| Stratum | Policy | N | Price | Coverage | F / N | F / A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| concentrated | pair | 32 | 7.562 | 31.25% | 3.12% | 10.00% |
| concentrated | entropy | 32 | 7.531 | 31.25% | 0.00% | 0.00% |
| concentrated | voi | 32 | 7.750 | 28.12% | 3.12% | 11.11% |
| concentrated | voi2 | 32 | 7.750 | 28.12% | 3.12% | 11.11% |
| concentrated | margin | 32 | 7.594 | 28.12% | 0.00% | 0.00% |
| correlated | pair | 32 | 7.281 | 46.88% | 3.12% | 6.67% |
| correlated | entropy | 32 | 7.531 | 40.62% | 3.12% | 7.69% |
| correlated | voi | 32 | 7.688 | 37.50% | 0.00% | 0.00% |
| correlated | voi2 | 32 | 7.875 | 34.38% | 0.00% | 0.00% |
| correlated | margin | 32 | 7.094 | 46.88% | 0.00% | 0.00% |
| dense | pair | 32 | 5.406 | 53.12% | 6.25% | 11.76% |
| dense | entropy | 32 | 5.906 | 43.75% | 6.25% | 14.29% |
| dense | voi | 32 | 5.719 | 43.75% | 6.25% | 14.29% |
| dense | voi2 | 32 | 5.625 | 46.88% | 6.25% | 13.33% |
| dense | margin | 32 | 5.844 | 46.88% | 6.25% | 13.33% |
| large | pair | 32 | 5.875 | 50.00% | 3.12% | 6.25% |
| large | entropy | 32 | 6.750 | 31.25% | 3.12% | 10.00% |
| large | voi | 32 | 6.656 | 34.38% | 3.12% | 9.09% |
| large | voi2 | 32 | 6.812 | 34.38% | 3.12% | 9.09% |
| large | margin | 32 | 7.062 | 28.12% | 3.12% | 11.11% |
| mesh | pair | 32 | 10.594 | 21.88% | 3.12% | 14.29% |
| mesh | entropy | 32 | 11.406 | 12.50% | 0.00% | 0.00% |
| mesh | voi | 32 | 11.219 | 15.62% | 0.00% | 0.00% |
| mesh | voi2 | 32 | 11.281 | 12.50% | 0.00% | 0.00% |
| mesh | margin | 32 | 11.531 | 9.38% | 0.00% | 0.00% |
| novel | pair | 32 | 6.625 | 50.00% | 3.12% | 6.25% |
| novel | entropy | 32 | 6.719 | 46.88% | 3.12% | 6.67% |
| novel | voi | 32 | 6.938 | 43.75% | 3.12% | 7.14% |
| novel | voi2 | 32 | 7.188 | 40.62% | 3.12% | 7.69% |
| novel | margin | 32 | 6.812 | 50.00% | 3.12% | 6.25% |

| Pairs | Policy | Groups | Both answered | Both correct | Wrong relation / both |
| --- | ---: | ---: | ---: | ---: | ---: |
| change | pair | 32 | 18.75% | 9.38% | 16.67% |
| change | entropy | 32 | 15.62% | 9.38% | 40.00% |
| change | voi | 32 | 12.50% | 9.38% | 25.00% |
| change | voi2 | 32 | 12.50% | 9.38% | 25.00% |
| change | margin | 32 | 12.50% | 9.38% | 25.00% |
| invariant | pair | 32 | 37.50% | 37.50% | 0.00% |
| invariant | entropy | 32 | 34.38% | 31.25% | 0.00% |
| invariant | voi | 32 | 25.00% | 25.00% | 0.00% |
| invariant | voi2 | 32 | 25.00% | 25.00% | 0.00% |
| invariant | margin | 32 | 31.25% | 25.00% | 0.00% |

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

Generated groups total 903. Counts by split are `{"calibration":199,"change":64,"concentrated":32,"correlated":32,"dense":32,"invariant":64,"large":32,"mesh":32,"novel":32,"test":256,"train":128,"validation":64}`. Generator rejections are `{"no_disjoint_one_bit_flip":5}`. Training, validation, calibration and test use 128, 64, 199 and 256 groups respectively.

The bounded audit compared 400 additional graphs and rejected 6,084 altered proofs. Across mixed settings, 24,384 online prefixes matched replay. An internally valid proof can omit the real world. The stopping guarantee assumes exchangeability and a frozen pipeline. The generator and short notices limit external validity. No energy counter, GPU benchmark or external replication is available.

The pilots use overlapping decision regions, established in [Javdani et al.](https://proceedings.mlr.press/v33/javdani14.html), and an episode maximum related to [selection-safe early exits](https://arxiv.org/abs/2610.20773). The pair-cut and path-first selectors are simplified controls. No priority or approximation claim is made.

Source `b6d84c0f66697607bc6b0b46614cd2a350b3e0a17cc07bde19f8604812875c75`. Semantic digest `6fd19922eea0817a0eb409c5d72357b52ef47e8ce7e5e9ddc1c55ddbc77d5172`. Bundle index `b6c1cdb1a50eacccc2dd39f7c3b77c73d9478f9b4fd077f12a23d45ce01bcc9f`. Use the separate verify command for a full semantic replay. The report checks file integrity before reading stored summaries.

[All operating points](operating.csv) · [Exact settings](exact.csv) · [Challenges](challenges.csv) · [Timing components](latency.csv) · [Thresholds](thresholds.csv) · [Summary](summary.json)

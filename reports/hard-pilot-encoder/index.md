# Selective reading | encoder | hard-pilot

Exploratory local evidence. Run `hard-pilot-encoder-18044d5d0832`, 2026-12-19 UTC. The primary comparison uses seed 11 and 256 held-out groups. Each request counts, including abstentions.

Pair separation spent **1387** acquisition units and entropy spent **1384**. The estimated saving was **-0.22%** with a paired 95% interval of [-1.06%, 0.41%]. Pair answered 105 requests and got 15 wrong. Entropy answered 106 and got 15 wrong.

![Paid price versus coverage for each policy](cost-coverage.svg)

## Paired primary comparison

Graph-level percentile bootstrap with 2,000 resamples. All intervals condition on the fitted readers, selector and calibration set. Positive savings favor pair. Differences in coverage and bad returns subtract entropy from pair.

| Measure | Estimate | 95% interval | Undefined draws |
| --- | ---: | ---: | ---: |
| Price saved per request | -0.012 | [-0.059, 0.023] | 0 |
| Price saved | -0.22% | [-1.06%, 0.41%] | 0 |
| Reads saved per request | -0.008 | [-0.035, 0.012] | 0 |
| Reads saved | -0.29% | [-1.28%, 0.41%] | 0 |
| Coverage difference | -0.39% | [-1.17%, 0.00%] | 0 |
| Marginal error difference | 0.00% | [0.00%, 0.00%] | 0 |

Pair cost less on 1 and more on 1 of 256 requests. Both methods answered 105. On that selection-biased subset the mean prices were 0.019 and 0.038, respectively.

## Operating points

Wilson intervals describe individual rates. The rank argument concerns marginal bad returns across calibration and future episodes. It gives no guarantee for errors among answers, shifted groups or one fitted threshold.

| Policy | A / N | F | Coverage | F / N | F / A | Correct / N | Price | Reads | Paid calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair separation | 105/256 | 15 | 41.02% | 5.86% | 14.29% | 35.16% | 5.418 | 2.730 | 2.730 |
| Entropy / price | 106/256 | 15 | 41.41% | 5.86% | 14.15% | 35.55% | 5.406 | 2.723 | 2.723 |
| One-step value | 106/256 | 15 | 41.41% | 5.86% | 14.15% | 35.55% | 5.418 | 2.734 | 2.734 |
| Two-step value | 106/256 | 15 | 41.41% | 5.86% | 14.15% | 35.55% | 5.418 | 2.734 | 2.734 |
| Expected margin | 108/256 | 15 | 42.19% | 5.86% | 13.89% | 36.33% | 5.324 | 2.684 | 2.684 |
| Path first | 105/256 | 15 | 41.02% | 5.86% | 14.29% | 35.16% | 5.414 | 2.727 | 2.727 |
| Region pairs | 105/256 | 15 | 41.02% | 5.86% | 14.29% | 35.16% | 5.418 | 2.730 | 2.730 |
| Random | 107/256 | 15 | 41.80% | 5.86% | 14.02% | 35.94% | 5.371 | 2.703 | 2.703 |
| MLP ranker | 104/256 | 15 | 40.62% | 5.86% | 14.42% | 34.77% | 5.457 | 2.746 | 2.746 |
| Linear ranker | 104/256 | 15 | 40.62% | 5.86% | 14.42% | 34.77% | 5.457 | 2.746 | 2.746 |
| Read all | 47/256 | 11 | 18.36% | 4.30% | 23.40% | 14.06% | 9.059 | 4.488 | 1.000 |
| Cheap only | 104/256 | 15 | 40.62% | 5.86% | 14.42% | 34.77% | 0.000 | 0.000 | 0.000 |

| Policy | Coverage 95% | Marginal 95% | Conditional 95% | Unavailable | False no-plan | Excess |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pair separation | [35.17%, 47.13%] | [3.58%, 9.44%] | [8.85%, 22.24%] | 11 | 3 | 1 |
| Entropy / price | [35.54%, 47.52%] | [3.58%, 9.44%] | [8.77%, 22.04%] | 11 | 3 | 1 |
| Read all | [14.10%, 23.56%] | [2.42%, 7.53%] | [13.60%, 37.22%] | 7 | 1 | 3 |
| Cheap only | [34.79%, 46.74%] | [3.58%, 9.44%] | [8.94%, 22.44%] | 11 | 3 | 1 |

Forced-answer error at the cheap prefix was 36.33%. After all paid readings it was 43.36%. The forced controls do not use a calibrated exit. The CSV retains regret histograms, invalid counts and full accounting.

## Calibration and score controls

The primary cutoff is rank 190 of 199 at nominal risk 0.05. Scores below are fractions of the integer grid. Strict exceedance is required. Each selector has its own trajectory maximum. The world and decision rules both compare the proposal margin to their respective cutoff. The confidence rule checks only a representative world.

| Selector | Rule | Cutoff | Price | Coverage | F / N | F / A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| pair | decision | 0.283477 | 5.418 | 41.02% | 5.86% | 14.29% |
| pair | world | 0.392801 | 7.082 | 21.88% | 0.39% | 1.79% |
| pair | confidence | 0.755601 | 6.348 | 29.69% | 5.47% | 18.42% |
| entropy | decision | 0.284720 | 5.406 | 41.41% | 5.86% | 14.15% |
| entropy | world | 0.392801 | 7.051 | 22.27% | 0.39% | 1.75% |
| entropy | confidence | 0.749368 | 6.328 | 30.08% | 5.47% | 18.18% |

Against its own world rule, pair used fewer reads on 49 cases, more on 0 and returned 49 additional answers. The full calibration trajectories for pair represent 855 paid items and 1732 acquisition units. Offline replay shares predictions. Deployment totals exclude training and calibration. Add the fixed calibration price divided by the intended deployment volume for amortized cost.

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

Frozen Snowflake Arctic Embed XS, revision `d8c86521100d3556476a063fc2342036d45c106f`. The paid estimate compares normalized CLS embeddings to two fixed status sentences. The cheap classifier is locally trained. Repeated seeds share the same frozen weights. This is an embedding experiment.

| Seed | Reader | Items | Accuracy | Brier | ECE | Fixes | Breaks | ms / batch |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 11 | cheap | 1149 | 67.54% | 0.194 | 0.090 | n/a | n/a | 0.144 |
| 11 | paid | 1149 | 57.62% | 0.244 | 0.069 | 109 | 223 | 77.558 |
| 23 | cheap | 1149 | 67.54% | 0.194 | 0.090 | n/a | n/a | 0.173 |
| 23 | paid | 1149 | 57.62% | 0.244 | 0.069 | 109 | 223 | 78.537 |
| 47 | cheap | 1149 | 67.54% | 0.194 | 0.090 | n/a | n/a | 0.125 |
| 47 | paid | 1149 | 57.62% | 0.244 | 0.069 | 109 | 223 | 77.981 |

Acquisition training used 11,780 E states and 28,815 actions. 527 states had multiple optimal actions. The linear scorer has 13 parameters and the MLP has 225. Applying these rankers to N is a transfer test. Reader calibration uses ten equal-width probability bins. Fixes and breaks compare every potential paid label to the cheap label, with a positive prediction at 0.5.

## Seed and sensitivity checks

The same groups recur across seeds and variants. Each changed pipeline gets a fresh calibration. Epsilon is in execution credits.

| Seed / variant | Saving | 95% interval | Reads saved | Pair coverage | Pair F / N | Entropy coverage | Entropy F / N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 11/base | -0.22% | [-1.06%, 0.41%] | -0.29% | 41.02% | 5.86% | 41.41% | 5.86% |
| 11/epsilon1 | 3.11% | [0.55%, 6.20%] | 3.23% | 41.80% | 5.86% | 40.23% | 4.69% |
| 11/epsilon3 | 2.62% | [-0.26%, 5.95%] | 2.60% | 42.97% | 5.47% | 41.80% | 4.69% |
| 11/unit | -2.18% | [-4.47%, -0.44%] | -2.18% | 40.62% | 5.86% | 42.58% | 5.86% |
| 23/base | -0.22% | [-1.06%, 0.41%] | -0.29% | 41.02% | 5.86% | 41.41% | 5.86% |
| 47/base | -0.22% | [-1.06%, 0.41%] | -0.29% | 41.02% | 5.86% | 41.41% | 5.86% |

## Additional acquisition comparisons

All methods see the same current estimates. Value uses the largest posterior mass covered by one valid decision. Two-step value prices an optional second query in each outcome. Expected margin simulates replacement of an estimate. Each uses a paid response model fitted on validation groups alone. Thresholds affect only stopping.

Savings are relative to the named alternative. Coverage and error differences subtract that alternative from pair. These comparisons are exploratory, with no multiplicity adjustment.

| Seed / selector | Its cutoff | Pair saving | 95% interval | Coverage Δ | Bad / N Δ | Pair dearer |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 11/base/margin | 0.287901 | -1.76% | [-4.39%, 0.14%] | -1.17% | 0.00% | 3 |
| 11/base/voi | 0.287901 | 0.00% | [-0.84%, 0.75%] | -0.39% | 0.00% | 1 |
| 11/base/voi2 | 0.287901 | 0.00% | [-0.84%, 0.75%] | -0.39% | 0.00% | 1 |
| 23/base/margin | 0.287901 | -1.76% | [-4.39%, 0.14%] | -1.17% | 0.00% | 3 |
| 23/base/voi | 0.287901 | 0.00% | [-0.84%, 0.75%] | -0.39% | 0.00% | 1 |
| 23/base/voi2 | 0.287901 | 0.00% | [-0.84%, 0.75%] | -0.39% | 0.00% | 1 |
| 47/base/margin | 0.287901 | -1.76% | [-4.39%, 0.14%] | -1.17% | 0.00% | 3 |
| 47/base/voi | 0.287901 | 0.00% | [-0.84%, 0.75%] | -0.39% | 0.00% | 1 |
| 47/base/voi2 | 0.287901 | 0.00% | [-0.84%, 0.75%] | -0.39% | 0.00% | 1 |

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
| novel/binding | 41 | 56.10% | 43.90% | 7 | 12 |
| novel/consensus | 52 | 48.08% | 59.62% | 12 | 6 |
| novel/marked | 54 | 53.70% | 59.26% | 6 | 3 |
| test/binding | 289 | 45.33% | 50.87% | 52 | 36 |
| test/consensus | 420 | 99.76% | 68.57% | 0 | 131 |
| test/marked | 440 | 51.36% | 51.59% | 57 | 56 |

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
| Pair separation | 50.195 | 43.470 | 79.852 | 0.093 | 48.747 | 0.511 | 0.315 | 0.110 | 19.922 |
| Entropy / price | 55.485 | 43.677 | 81.448 | 0.261 | 54.541 | 0.277 | 0.040 | 0.100 | 18.023 |
| One-step value | 39.821 | 41.307 | 84.548 | 0.376 | 38.582 | 0.212 | 0.291 | 0.096 | 25.112 |
| Two-step value | 37.520 | 45.498 | 78.194 | 0.087 | 36.195 | 0.205 | 0.675 | 0.093 | 26.652 |
| Expected margin | 40.219 | 40.303 | 80.532 | 0.119 | 38.678 | 0.192 | 0.860 | 0.119 | 24.864 |
| Path first | 37.802 | 43.282 | 84.721 | 0.120 | 37.020 | 0.203 | 0.064 | 0.100 | 26.454 |
| Region pairs | 39.557 | 45.345 | 82.033 | 0.126 | 37.965 | 0.214 | 0.835 | 0.176 | 25.280 |
| Random | 44.479 | 45.463 | 87.752 | 0.178 | 43.549 | 0.305 | 0.054 | 0.108 | 22.482 |
| MLP ranker | 38.680 | 45.674 | 82.258 | 0.098 | 37.792 | 0.206 | 0.247 | 0.084 | 25.853 |
| Linear ranker | 38.872 | 47.032 | 83.586 | 0.129 | 37.986 | 0.232 | 0.168 | 0.102 | 25.725 |
| Read all | 61.547 | 56.586 | 104.087 | 0.092 | 61.071 | 0.080 | 0.000 | 0.065 | 16.248 |
| Cheap only | 0.412 | 0.344 | 0.939 | 0.078 | 0.000 | 0.050 | 0.000 | 0.086 | 2424.501 |

Pair took 0.82 times the mean full-batch latency. Different coverage and reliability can make a timing comparison unsuitable for deployment.

| Pair versus | Mean time saved | Paired 95% interval | Faster blocks |
| --- | ---: | ---: | ---: |
| Cheap only | -12069.72% | [-20248.45%, -7628.45%] | 52 |
| Entropy / price | 9.53% | [-99.51%, 58.42%] | 131 |
| Linear ranker | -29.13% | [-109.18%, 9.83%] | 134 |
| Expected margin | -24.80% | [-66.93%, 3.07%] | 158 |
| MLP ranker | -29.77% | [-108.95%, 9.22%] | 135 |
| Path first | -32.78% | [-114.81%, 6.54%] | 118 |
| Random | -12.85% | [-104.65%, 36.90%] | 121 |
| Read all | 18.44% | [-32.56%, 46.42%] | 130 |
| Region pairs | -26.89% | [-97.97%, 10.58%] | 159 |
| One-step value | -26.05% | [-85.44%, 6.97%] | 150 |
| Two-step value | -33.78% | [-116.43%, 5.82%] | 159 |

Intervals resample randomized blocks. They exclude changes in device, workload and training. The measured per-invocation means below group real paid calls by batch size in the primary base decision runs.

| Paid items per call | Invocations | Mean ms |
| --- | ---: | ---: |
| 1 | 6978 | 15.080 |
| 3 | 66 | 42.960 |
| 4 | 64 | 52.461 |
| 5 | 61 | 64.569 |
| 6 | 65 | 84.653 |

Peak process RSS for the whole run was 253.344 MiB. This includes training and analysis. Energy is unavailable. Setup and training times are separate in the summary. Timing covers one CPU process at concurrency one.

## Planning targets

These descriptive checks do not establish noninferiority. Eligibility here uses observed coverage at least 90% and marginal error at most 5%. Timing comparisons use the base decision controls.

| Target | Observed |
| --- | ---: |
| At least 30% fewer paid items | -0.29% |
| At least 90% coverage | 41.02% |
| Coverage difference at least -2 points | -0.39% |
| At most 5% marginal error | 5.86% |
| Marginal difference at most +1 point | 0.00% |
| At least 20% faster | No eligible live baseline |

## Cases for inspection

- Replay bad with `python -m aletheia replay --run runs/hard-pilot-encoder --case d46ede703cba0c15ed37725f`.
- Replay loss with `python -m aletheia replay --run runs/hard-pilot-encoder --case 0fa409d92580068a64951501`.
- Replay paid success with `python -m aletheia replay --run runs/hard-pilot-encoder --case 18c296f329848c20ed457a0c`.

Replace the example run directory with the actual directory used. Examples minimize fact count, then world, vertex and edge counts within the primary test cases. Missing example categories had no match. The separate two-fact tied example is available through `demo --fixture overlap`.

## Challenge and leakage audit

These out-of-distribution rows carry no transferred risk guarantee. Paired success requires two correct answers. A wrong relation means no decision change when required or an unexpected change under renaming, among jointly answered pairs.

| Stratum | Policy | N | Price | Coverage | F / N | F / A |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| concentrated | pair | 32 | 6.812 | 28.12% | 3.12% | 11.11% |
| concentrated | entropy | 32 | 6.812 | 28.12% | 3.12% | 11.11% |
| concentrated | voi | 32 | 6.812 | 28.12% | 3.12% | 11.11% |
| concentrated | voi2 | 32 | 6.812 | 28.12% | 3.12% | 11.11% |
| concentrated | margin | 32 | 6.188 | 34.38% | 6.25% | 18.18% |
| dense | pair | 32 | 4.719 | 46.88% | 6.25% | 13.33% |
| dense | entropy | 32 | 4.500 | 50.00% | 3.12% | 6.25% |
| dense | voi | 32 | 4.500 | 50.00% | 3.12% | 6.25% |
| dense | voi2 | 32 | 4.500 | 50.00% | 3.12% | 6.25% |
| dense | margin | 32 | 4.250 | 53.12% | 3.12% | 5.88% |
| large | pair | 32 | 5.438 | 31.25% | 3.12% | 10.00% |
| large | entropy | 32 | 5.281 | 34.38% | 3.12% | 9.09% |
| large | voi | 32 | 5.281 | 34.38% | 3.12% | 9.09% |
| large | voi2 | 32 | 5.281 | 34.38% | 3.12% | 9.09% |
| large | margin | 32 | 5.281 | 34.38% | 3.12% | 9.09% |
| mesh | pair | 32 | 9.875 | 15.62% | 3.12% | 20.00% |
| mesh | entropy | 32 | 9.875 | 15.62% | 3.12% | 20.00% |
| mesh | voi | 32 | 9.875 | 15.62% | 3.12% | 20.00% |
| mesh | voi2 | 32 | 9.875 | 15.62% | 3.12% | 20.00% |
| mesh | margin | 32 | 9.875 | 15.62% | 3.12% | 20.00% |
| novel | pair | 32 | 7.250 | 25.00% | 3.12% | 12.50% |
| novel | entropy | 32 | 7.250 | 25.00% | 3.12% | 12.50% |
| novel | voi | 32 | 7.281 | 25.00% | 3.12% | 12.50% |
| novel | voi2 | 32 | 7.281 | 25.00% | 3.12% | 12.50% |
| novel | margin | 32 | 7.281 | 25.00% | 3.12% | 12.50% |

| Pairs | Policy | Groups | Both answered | Both correct | Wrong relation / both |
| --- | ---: | ---: | ---: | ---: | ---: |
| change | pair | 32 | 6.25% | 0.00% | 100.00% |
| change | entropy | 32 | 6.25% | 0.00% | 100.00% |
| change | voi | 32 | 6.25% | 0.00% | 100.00% |
| change | voi2 | 32 | 6.25% | 0.00% | 100.00% |
| change | margin | 32 | 6.25% | 0.00% | 100.00% |
| invariant | pair | 32 | 25.00% | 18.75% | 0.00% |
| invariant | entropy | 32 | 25.00% | 18.75% | 0.00% |
| invariant | voi | 32 | 25.00% | 18.75% | 0.00% |
| invariant | voi2 | 32 | 25.00% | 18.75% | 0.00% |
| invariant | margin | 32 | 25.00% | 18.75% | 0.00% |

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

The bounded audit compared 400 additional graphs and rejected 6,084 altered proofs. Across mixed settings, 23,328 online prefixes matched replay. An internally valid proof can omit the real world. The stopping guarantee assumes exchangeability and a frozen pipeline. The generator and short notices limit external validity. No energy counter, GPU benchmark or external replication is available.

The pilots use overlapping decision regions, established in [Javdani et al.](https://proceedings.mlr.press/v33/javdani14.html), and an episode maximum related to [selection-safe early exits](https://arxiv.org/abs/2610.20773). The pair-cut and path-first selectors are simplified controls. No priority or approximation claim is made.

Source `b6d84c0f66697607bc6b0b46614cd2a350b3e0a17cc07bde19f8604812875c75`. Semantic digest `39eadea573ced0ae6ebf87af38b0a177f555e0af97d74c1b8c192f95579dca48`. Bundle index `9645aebb21fd4fa1f97c9905043cff0af124e3bf4b83e0b008eb8759e0027da8`. Use the separate verify command for a full semantic replay. The report checks file integrity before reading stored summaries.

[All operating points](operating.csv) · [Exact settings](exact.csv) · [Challenges](challenges.csv) · [Timing components](latency.csv) · [Thresholds](thresholds.csv) · [Summary](summary.json)

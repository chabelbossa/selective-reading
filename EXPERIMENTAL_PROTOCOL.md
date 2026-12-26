# Experimental protocol

**Version 0.1 · prospective pilot design**  
No results exist at design time. The initial run is exploratory. A dated local file or source digest documents provenance. A public preregistration requires an independently verifiable timestamp and the owner's release decision.

## 1. Define the comparison before the run

**Primary question.** On the same independently drawn workflow problems, how much paid reading cost is saved by choosing an uncertain fact that distinguishes good from bad interpretations of a plan, compared with choosing the highest-entropy fact per unit price?

**Primary experiment.** In Track N use the pair-separation selector from [the mathematical note](MATHEMATICAL_FOUNDATIONS.md) versus entropy per cost. Give both the same frozen readers, graphs, costs, permitted checks, candidate rule, nominal risk, maximum budget and evaluation episodes. Calibrate each fixed policy on its own potential trajectories from the same calibration tasks. Use the decision margin for both. Count all tasks, including failures and abstentions.

**Experiments that make the result interpretable**

| ID | Change one factor | Observation that would challenge the hypothesis |
| --- | --- | --- |
| E1 | Compare selectors with exact feedback and identical exact stopping | Entropy, a lazy selector or decision-region baseline already reaches the optimum |
| N1 | Compare pair separation and entropy under fallible feedback | Apparent savings come from missed decisions, worse coverage or more bad returns |
| N2 | Change only calibration from whole world to decision margin on identical traces | The algebraic threshold advantage produces no useful savings |
| N3 | Replace the decision margin with a cheap confidence statistic | A simple score is equally reliable and faster |
| L1 | Replace the analytic selector with a learned selector | Learning adds overhead or fails on held-out graph families |
| S1 | Compare live adaptive inference with batched exhaustive inference | Fewer queries still take longer end to end |

E1, N2, N3, L1 and S1 are diagnostics. A good diagnostic does not rescue a failed primary comparison. For a future confirmatory study, preselect one comparison or correct a declared family of tests.

## 2. Freeze the pilot settings

Use the following defaults to create a small, reproducible run. Change them only with a dated reason and a new manifest. Clearly separate smoke, pilot, stress and confirmatory profiles.

| Setting | Pilot default |
| --- | --- |
| Task family | Small layered DAGs for single-session tool workflows |
| Graph size | 6–12 vertices, including source and sink, with finite positive integer costs |
| Uncertain facts | 3–6 Boolean facts with shared occurrences. Up to 64 worlds before constraints |
| Acquisition prices | Integers 1, 2 or 3, fixed before outcomes. Also run a unit-price sensitivity check |
| Execution tolerance | 0 credits primary, 1 and 3 secondary |
| Exact budget | Permit every fact once. Additional budget sweeps are separate |
| Noisy budget | One paid revisit per fact at most, total price at most the sum of all prices |
| Nominal marginal error | 0.05 per fixed N pipeline |
| Score representation | Clip finite estimates to [0,1], round to integer millionths using an explicit tie convention |
| Pair weighting | Uniform in E. In N use exponential weights with λ = 4 on normalized [0,1] scores |
| Training / validation | 128 / 64 independent latent problems for the first pilot. Increase training only if documented |
| Calibration / in-distribution evaluation | 199 / 256 independent episodes, one per latent group |
| Challenge sets | At least 32 label-changing pairs and 32 label-preserving pairs, outside calibration and primary evaluation |
| Pilot seeds | Dataset root 1729. Model seed 11 and additional 23, 47 for stochastic pilot checks. Keep each result visible |
| Confirmation | New protocol, new split, power calculation, predetermined policy and at least five training seeds if stochastic |

The small run estimates feasibility. It cannot establish that a model is competitive broadly. The 199-point calibration sample gives rank 190 at 5% with the ceiling convention. Smoke runs with very small calibration sets must use the infinite-threshold rule or an explicitly different, clearly labeled test risk.

## 3. Generate data without exposing labels

1. Independently sample a base graph, costs and shared guards. Include meaningful alternatives, an irrelevant branch, occasional contradictory paths, and both reachable and unreachable situations. Measure their frequencies. Keep hand-written cases out of empirical samples.
2. Generate public constraints independently of evaluation predictions. Reject an empty universe before choosing truth. Draw the hidden world uniformly from allowed worlds. Do not filter cases by whether a method wins or by the realized decision.
3. Derive a latent group key from the canonical problem before text rendering. Group all paraphrases, renamings, paired variations, and sibling assignments together. Carry a separate parent lineage key for interventions. Detect identical and isomorphic duplicates on the tiny graphs where feasible. Report residual limits.
4. Assign training and validation groups first. Draw calibration and evaluation from the same remaining population with symmetric sampling and random partition by group. Use one random representative per group in the primary analysis. Related examples belong only in the grouped stress analysis. A hand-crafted distribution shift does not carry the exchangeability guarantee.
5. Render short policy notices only after splitting. Start with version compatibility, account eligibility and format prerequisites. Use explicit assertions, negation, exceptions, reversals and separate distractors. Distinguish deliberately unfamiliar phrasings from routine in-distribution phrasing.
6. Independently randomize display order, fact names and candidate identifiers. Hide IDs, generator branches, seed, expected answers, evaluator text and future readings from selectors. Never encode truth in a public filename, sort order or cost.
7. Generate a fresh set of hidden outcomes for a future confirmatory run. Do not repeatedly adjust the method against the same evaluation set.

Use named deterministic seed streams derived from a cryptographic digest of the master seed, role, group and trial. Avoid process-randomized hash values. Policies must see the same preassigned reader response for a given case and action in paired replay. Maintain a real online path to measure latency and detect accidental lookahead.

## 4. How to acquire evidence

### Track E · exact checks

A query of fact $j$ reveals exactly $w^\star_j$, incurs known price $a_j$ and updates the surviving set. In the unrestricted E1 run, stop at the first shared acceptable answer. All valid selectors must eventually answer with zero errors. An incorrect answer is a test failure. Evaluate every allowed world for each tiny graph when comparing expected cost with the optimal dynamic program. First average uniformly within graph, then equally over graphs.

### Track N · noisy readings

Initialize estimates from one inexpensive pass over each notice. A paid query invokes a different reader on the selected notice and replaces the bit estimate. A reader sees the relevant text and permitted schema only. Its prediction may be wrong. Never reveal the true bit as a fallback, convert a confidence of one into a verified bit or assume the paid reader is better.

- **Controlled replay.** Generate seeded noisy estimates with documented error rates and correlated distractors. Tag results `simulated`. This diagnoses the algorithm independently of language modeling.
- **Local learned readers.** Fit a simple lexical baseline and a contextual reader on training notices. Label the backend used, freeze all parameters before calibration and report each reader's accuracy, calibration and cost separately. Include the number of times a paid read fixes and breaks a cheap prediction.
- **Pretrained-model study.** Add a frozen pretrained reader when a legitimate local artifact is available. Record full model revision, tokenizer, precision, device, prompt and scoring rule. Keep this table distinct from local compact classifiers. No inference cost can be billed as a live LLM measurement unless it actually ran.

Calculate the full potential traces without the deployment threshold on calibration cases. The evaluator joins hidden labels only after proposals and actions have been fixed. At evaluation time use the calibrated threshold for stopping alone. Verify that the online trace agrees with the corresponding replay prefix. Charge only executed actions in the online study, and include initial perception, scheduling and verification in its wall time.

## 5. Mandatory comparators

| Comparator | Definition |
| --- | --- |
| Read all | Acquire every fact once, including irrelevant ones. For N use the same final proposal rule and a separately calibrated final-prefix threshold. Include a real batch-all implementation for S1 |
| Cheap only | Make a prefix-zero decision or abstain with its own calibrated threshold. Also show forced-answer error separately |
| Random | Uniform over available actions under a recorded random stream |
| Entropy per cost | Binary entropy of the surviving bit fraction in E or the current bit probability in N, divided by price. Use zero entropy at 0 and 1 |
| Path-first | Inspect the first informative unknown guard on a cheapest still-possible route. Use a fixed tie rule and entropy fallback. Identify this as a LazySP-inspired variant |
| Decision regions | On tiny cases weight every pair of worlds whose acceptable answer sets are disjoint. Maximize the mass cut by a bit divided by its price. Disclose this as a pairwise proxy for higher-order overlap |
| One-step lookahead | In E maximize the probability of immediate exact resolution per unit price. Use a documented fallback when all scores vanish |
| Proposed | Use the candidate-dependent good-versus-bad separation score. Same verifier and stopping rule as entropy |
| Optimal exact | Dynamic program on small fully enumerable cases with identical priors and observations. E only |
| Learned | Fit a small ranker using E training states and optimal action costs. Compare to analytic policies. Treat application to N as a transfer experiment |

For N3 a reproducible simple confidence control uses the smallest bit confidence on the chosen path, or the minimum over all facts for `NO_PLAN`. For an unguarded path use one. Calibrate the maximum of this confidence over bad proposals exactly as for the decision margin. Record the possibility that high confidence in feasibility ignores a much cheaper competitor.

For eventual larger studies include whole-task prompting, structured extraction plus exact solving, a one-shot cascade, and matched-capacity learned controls. Record any information asymmetry and training costs. A full comparison to published methods requires faithful implementations or justified differences.

## 6. Shortcut and leakage audit

Before interpreting benchmark scores, evaluate simple predictors based only on length, line counts, bag of words, name patterns, edge counts, degrees, node positions, template and formatting. Report their held-out performance relative to class prevalence. Use grouped fitting. Do not fit probes to the final test labels.

Build two kinds of controlled pairs.

- **Decision change.** Exchange two signed constraints or the scope of an exception. Preserve word counts, syntax and graph size as far as the construction permits. Require the exact acceptable answer sets to be disjoint for the selected tolerance.
- **Invariance.** Rename facts consistently, permute statements or exchange irrelevant branches. Verify equivalence of the acceptable answers after applying the known ID map.

Evaluate both items of each pair. Record paired success, both-answered rate, wrong invariance and spurious sensitivity. Treat abstention as failure for strict paired success. Verify intended matching programmatically and report unmet invariants. Do not generalize an audit of one feature class into a claim of shortcut immunity.

Hold out larger graph sizes, new renderers, denser dependencies, concentrated costs and correlated reader errors as separate stress strata. Report changes in error and coverage without transferring the original guarantee.

## 7. Metrics and inference

With $N$ requests, $A$ substantive answers and $F$ unacceptable answers, report the following counts and ratios for every method.

| Measure | Definition |
| --- | --- |
| Coverage | $A/N$ |
| Marginal bad-return rate | $F/N$, counting invalid plans and false claims of no plan |
| Error among answers | $F/A$, undefined if $A=0$ |
| Correct substantive answers per request | $(A-F)/N$ |
| Acquisition | Sum of paid fact prices, count of checked facts, model invocations, batches, tokens, calibration cost and amortization assumptions |
| Plan quality | Feasibility violations, false `NO_PLAN`, feasible regret distribution, excess-tolerance rate. Keep impossible plans separate from finite regret |
| System | End-to-end and component latency, throughput, peak memory where supported, timeouts, cache mode |
| Exact regret of the selector | Mean E cost minus dynamic-programming value under the matched prior |

Primary saving is $1-\overline C_{\rm pair}/\overline C_{\rm entropy}$ over all requested cases, where $C$ here denotes **paid acquisition cost**. A zero comparator mean makes the ratio undefined. Always include the absolute paired difference. Report all abstentions and failures, plus a separate analysis on jointly answered cases labeled as selection-biased.

- For the pilot use paired resampling of independent latent groups, preserving variants and policy pairing. Prefer 2,000 deterministic bootstrap replicates for exploratory 95% intervals. Keep all model seed results and identify intervals conditional on a fixed fitted pipeline and calibration set.
- For independent, one-per-group Bernoulli endpoints, report Wilson or exact binomial intervals, including zero events. Do not treat repeated variants, sampled worlds or model seeds as independent requests. A pointwise binomial interval for a fixed calibration fit does not prove a marginal theorem.
- In confirmation, size the experiment using the pilot variance, desired detectable change, noninferiority margins, power and error budget. Account for fitting and calibration variation by an appropriate repeated or hierarchical design. Freeze all choices before evaluation. If testing several methods, define the primary comparison and apply a stated correction such as Holm for a family of confirmatory tests.
- Time paired, randomized blocks on the same device. Separate first load from warm steady state, synchronize accelerators around timings, compare batch sizes and include CPU solver cost. Record raw samples and concurrency. Suppress unstable extreme percentiles at small sample sizes, particularly P99 below 1,000 independent measurements. Mark unsupported energy or memory counters as unavailable.

## 8. Decision rules

These are planning targets. A pilot result does not authorize publication claims.

| Target | Proposed interpretation |
| --- | --- |
| ≥30% reduction in paid reads | Report separately from weighted acquisition savings. A method meeting only one target must say which |
| ≥20% lower end-to-end latency | Compare with the fastest eligible baseline under the same workload, including full batching |
| ≤5% marginal bad returns | Track N under the stated calibration assumptions. Show uncertainty and conditional error |
| ≥90% coverage | Also target a coverage loss of at most two percentage points versus entropy |
| Reliability comparison | Target at most one percentage point more marginal error versus entropy. A future noninferiority claim needs the appropriate upper confidence bound |
| Exact correctness | Full agreement on bounded checker fixtures, no accepted invalid E certificate, no logical disagreement with exhaustive verification |

If a comparator has poor coverage, show the full risk–coverage–cost table and its failure. Never declare victory by selective refusal. If strong baselines dominate, preserve the full result and isolate the smallest failing instance. If noisy readings provide little information, report that as the limiting factor. Keep all seeds and failed configurations in the ledger.

## 9. Evidence and repeatability

Before measuring, write an immutable run manifest with config, data partition hashes, seed streams, backend, source content hash, Git state if present, dependency lock digest, environment, UTC clock, and comparison IDs. Record every attempt, timeout and exclusion. A seed or hash alone is insufficient to reproduce a missing input. Retain deterministic generators, schemas, model preparation steps, test cases, raw trajectories, calibrated thresholds and scoring code.

A second clean run must reproduce semantic decisions and deterministic tables. Keep wall times and device-specific fluctuations outside the exact comparison. Report numerical tolerances for stochastic training and accelerator settings. Write a separate limitations section for unavailable components, deviations and remaining validation work.

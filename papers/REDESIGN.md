# Does a better choice of reading survive a change in language?

**Research note · 19 December 2026 UTC · Exploratory**

[First pilot](../reports/pilot-local/index.md) · [Prospective amendment](../experiments/REDESIGN.md) · [Evidence and commands](../reports/redesign/index.md) · [Interactive cases](https://chabelbossa.github.io/selective-reading/explorer.html)

## Finding

The first experiment rewarded a planner for deciding which short notice to read again. Its paid reader made no bit errors on the main test set. On a fresh sample using the same generator, this happened again. The result changed once two sources could disagree and the reader had to establish which one governed a decision.

On the new local test, choosing a fact that separated supporting from rejecting worlds saved 9.84% of the reading price relative to entropy. The same policy answered just 172 of 256 workflows. It made 12 errors, five more than entropy. A one-step value rule spent 39 fewer credits, answered one more workflow and made one fewer error than pair separation. That small advantage was sensitive to the fitted model. With these compact classifiers, buying all the readings in a single batch was faster than the adaptive policies.

The strongest evidence for the cause of failure comes from two controls. Reusing familiar layouts with the same models led to **more** reader errors than the held-out layouts. In a separate diagnostic, changing which source was authoritative changed the paid reader's prediction in only 22 of 289 unmarked conflicts. These results point to a specific difficulty in connecting a rule to a report.

## What changed

The [original report](../reports/pilot-local/index.md) remains a historical comparison. New experiments used dataset root 724631 and kept the original training, validation, calibration and test sizes of 128, 64, 199 and 256 workflows. The graph generator, budgets, primary score, costs, rank and model seeds stayed fixed for the primary contrast. The [group audit](../reports/redesign/checks/language.json) found no reused parent among the old runs or development groups. It compared signed incidence signatures, which deliberately group some nonisomorphic graphs together.

Each of the following local experiments has 1,149 test notices. The two conflict experiments share every learned parameter, graph, hidden assignment, price, source identity, status word pair and report order. Their evaluation layouts and calibration scores may differ. The original-generator arm uses the same new graphs and hidden assignments, with new fits on its own shorter texts.

| Language on the fresh graph sample | Paid bit errors | Pair price | Pair answers | Pair errors | Entropy price |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Original generator](../reports/bridge-pilot-local/index.md) | 0 | 934 | 256 | 9 | 1,265 |
| [Conflicting sources, reused layouts](../reports/familiar-pilot-local/index.md) | 169 | 1,925 | 140 | 15 | 1,877 |
| [Conflicting sources, unseen layouts](../reports/hard-pilot-local/index.md) | 139 | 1,558 | 172 | 12 | 1,728 |

On the original root the corresponding pair and entropy totals were 966 and 1,264. There were 1,171 test notices and 47 repeated a training string. Those workflows have no one-to-one match with the new test.

### How much language was held out?

A notice contains a precedence rule and two reports. In a consensus notice both reports agree. In a marked conflict one report carries a current label, the other an outdated label. In an unmarked conflict the reader must connect a source name in the rule to the corresponding report. For example, one actual test notice reads as follows.

> It is marked blocked on the memo. Its status in the list is allowed. Prefer the list to the memo when checking the snow format.

The answer is enabled because the list prevails. A system that merely finds both status words cannot choose between them.

Training, validation and pooled evaluation used different sentence frames. The unseen test has 1,149 distinct layouts even after removing names, subject nouns, polarity, time markers, punctuation and case. No complete test layout occurred in training, validation or calibration. None of the 25 stripped sentence frames in test occurred in training or validation. All 25 did occur in calibration. Calibration and test need to represent the same population. Combinations were assigned without replacement independently of their random partition.

The test shares 50 of its 100 word types and 619 of its 2,099 trigram types with training. The main comparison permits familiar vocabulary. A separate lexical challenge also withholds the ordinary status words. All sentences are synthetic. No claim is possible about what the pretrained encoder saw before this experiment.

### What the matched control resolves

In the familiar control, all 496 distinct test layouts came from training. On seed 11, the unfamiliar layouts reduced the paid error rate by 2.61 percentage points relative to that control. A descriptive paired 95% interval for the reduction was 0.58 to 4.53 points. Pair coverage increased by 12.50 points [5.47, 19.53] and price fell by 1.434 credits per request [1.051, 1.801]. The [paired calculation](../reports/redesign/checks/paired.json) resampled whole workflows, preserving all notices within a workflow. It held the fits and cutoffs fixed.

The direction of the bit difference persisted at seeds 23 and 47, with 152 versus 163 and 145 versus 158 errors. The same test workflows appear in every seed. The control changes both surface wording and the distribution of features the classifier recognizes. It does not show that unfamiliar language is generally beneficial. The sharper conclusion is that these models struggle even when the syntax is familiar.

## Why the new baselines matter

A world specifies the value of every shared Boolean fact. For any decision $y$, including `NO_PLAN`, let $A_y$ contain all allowed worlds in which it is feasible and within the execution tolerance. An answer can be acceptable without being the canonical cheapest answer in any one world. The new [acquisition implementation](../src/aletheia/acquisition.py) considers every nondominated acceptance set. Removing a set contained in another preserves the largest covered mass because all weights are nonnegative.

For possibly unnormalized world weights $m$, write

$$
V(m) = \max_y \sum_{w \in A_y} m(w).
$$

For a candidate query $j$, let $m_b(w) = m(w) P(B_j=b\mid w_j)$ be the mass assigned to branch $b$. One-step value chooses the largest

$$
\frac{V(m_0)+V(m_1)-V(m)}{a_j \sum_w m(w)}.
$$

Here $a_j$ is the reading price. The numerator is nonnegative because the original answer remains available on both branches. Two-step value may select a different second query on each branch or none. It maximizes the expected gain per expected total price over these plans, executes just the first action and replans. The [hand example](../benchmarks/lookahead.json) needs this extra step to see a useful question. Immediate gain is zero for every query, yet the price-optimal policy checks a prerequisite and conditionally checks a second.

Exact observations use uniform mass on surviving worlds. In the noisy study the proxy mass multiplies current bit estimates clipped to [0.001, 0.999] and restricts them to the public constraints. A validation-only model estimates the sign of a paid response given the true bit and the cheap estimate's bin. The expected-margin rule replaces one estimate with each possible representative paid response and measures its effect on the actual proposal margin. The rules never receive the true bit, the next response or a cutoff. The validation fit summarizes other groups. All policies use their own calibrated threshold only for stopping.

These are small-world heuristics. Product weights and conditionally independent paid responses can both be inaccurate. Even a good action under the proxy objective need not improve a calibrated minimax decision. The method builds on the [overlapping decision-region formulation](https://proceedings.mlr.press/v33/javdani14.html). See the [prior work note](../LITERATURE_REVIEW.md) for the distinction between these controls and published algorithms.

### Exact results

The solver checked all 6,262 valid assignments on the 256 primary graphs. Each graph has equal weight after averaging over its assignments. The 32 mesh challenges each have 27 syntactic routes and six facts. They remain outside the primary analysis. Execution tolerance is zero throughout this table.

| Mean acquisition price | Primary | Mesh |
| --- | ---: | ---: |
| Optimal dynamic program | 3.241 | 5.304 |
| Two-step value | 3.322 | 5.609 |
| One-step value | 3.457 | 5.744 |
| One-step probability of exact resolution | 3.437 | 5.984 |
| Learned MLP ranker | 3.413 | 6.308 |
| Pair separation | 3.919 | 6.310 |
| Entropy per price | 5.246 | 7.442 |

Two-step value came closest to optimal on both samples. Pair's relative saving against two-step value was −17.98% [−20.88%, −15.08%] on the primary graphs. The larger search horizon still lost to one-step value on individual graphs. On `7f636dfe5eec4a125461c5c5`, for example, the ten-world mean was 2.0 for two-step value and 1.9 for one-step value and the optimum. The [exact table](../reports/hard-pilot-local/exact.csv) also covers the unit-price and relaxed-tolerance settings. An [independent path enumeration](../reports/redesign/checks/exact-choices.json) reproduced both value rules, pair, entropy and optimal search at every paid step across all 1,056 primary-seed settings.

### Noisy results

At the primary fit, one-step and two-step value each answered 173 workflows with 11 errors. Pair cost 2.57% more than one-step value and 2.50% more than two-step value. The paired saving intervals were [−5.35%, 0.13%] and [−5.34%, 0.07%] respectively. Pair cost less than either rule at seed 23, then more at seed 47. There is no stable winner among the three on reading price. Two-step value changed the first purchase on 27 of the 237 test trajectories that had a potential purchase. These are potential choices before applying a cutoff. A deployment may stop earlier.

Against entropy, pair increased coverage by 8.98 percentage points [5.47, 12.89] while increasing wrong returns per request by 1.95 points [0.39, 3.91]. Pair's marginal error was 12/256 or 4.69%. Among the 172 answered workflows the observed error was 6.98% with Wilson interval [4.04%, 11.80%]. Coverage was 67.19% [61.22%, 72.65%]. It missed both the 90% coverage target and the 30% paid-item reduction target. Adjusting the tolerance to 1 or 3 reduced the observed price advantage against entropy to 0.96% and 2.05% respectively.

The paid model fixed 272 wrong cheap classifications and broke 38 correct ones. The simpler bigram classifier was less accurate on isolated bits, with 149 errors against 139, yet its separately calibrated pair pipeline answered 187 workflows, made 10 errors and spent 1,329 credits. A better bit classifier can give a worse operating point once its probabilities are used to set the cutoff. The bigram experiment involves a different reader, so it cannot settle the comparison of selectors under fixed readings.

Each pipeline uses its own rank-190 threshold over 199 complete calibration traces. On identical pair trajectories, replacing the whole-world score by the decision margin lowered the cutoff from 0.711316 to 0.530606. It reduced purchases on 98 workflows and increased answers from 109 to 172. Wrong returns went from 3 to 12. A proof can hold in a restricted set of worlds while excluding reality. The [walkthrough](../WALKTHROUGH.md#reconstruct-a-bad-noisy-return) shows this for a route that incorrectly requires the snow format to be disabled.

### Did the added rules actually change the purchases?

A [post-pilot audit](CHOICE_DIAGNOSTIC.md) examined only the steps that incurred a charge. When at least two unread facts remained, one-step value selected a different fact from entropy at 233 of 675 states, two-step value at 253 of 676 and expected margin at 330 of 671. This compares choices at the same state. The methods encountered different states because earlier purchases could differ.

At 287 of those 676 two-step states, the best estimated gain was zero and the rule fell back to entropy. With the frozen encoder, that happened in 425 of 550 states. Consequently the value rules sometimes behave like the simpler baseline even when more than one candidate remains.

On the hard local sample, two-step value disagreed with a one-step choice on 47 of its 676 states with alternatives. Comparing the actual purchases of the two policies across all 256 requests, 44 sequences differed but only 17 sets of facts changed. Two-step value cost less on seven requests and more on nine. All 256 final returns, including abstentions, agreed exactly. The [complete counts](../reports/redesign/checks/choices.json) show a different pattern on the simulation, where four returns changed. Additional lookahead had a clearer benefit in the exact study than in this noisy one.

### Simulation and the frozen reader

In the [simulation](../reports/hard-pilot-sim/index.md), paid bits were 91.64% accurate. Pair spent 1,812 credits against 1,894 for entropy, saving 4.33% [1.02%, 7.54%]. It answered 120 workflows with 11 errors. Entropy answered 83 with 10 errors. Pair's saving changed to −3.29% and 6.19% on the two other noise seeds. This experiment uses a lookup for the simulated readings. Its timings cannot answer an inference question.

The [frozen encoder](../reports/hard-pilot-encoder/index.md) was less accurate than its cheap input classifier, 57.62% versus 67.54%. It fixed 109 mistakes but broke 223 correct classifications, missing 487 of the 1,149 bits. Pair cost 1,387 against 1,384 for entropy, a saving of −0.22% [−1.06%, 0.41%]. Pair answered 105 workflows and entropy answered 106. Both made 15 mistakes. Pair's observed error was 5.86% across requests and 14.29% among answers. Reusing the same frozen encoder across seeds supplies no extra independent evidence. A [second input construction](../reports/redesign/checks/encoder.json) scored all 3,701 non-training items individually. All 11,103 recorded batch scores across the three seeds agreed on the stored grid, including their token counts.

With the encoder, pair averaged 50.195 ms and batch-all 61.547 ms. Two delays of more than three seconds prompted a [separate timing repeat](../reports/redesign/index.md#how-stable-was-the-encoder-timing) on all test inputs. Pair took 49.050 ms and batch-all 78.142 ms in that repeat. The first paired interval for time saved included zero, while the second did not. Both estimates include every test observation. The methods also answered different numbers of workflows. These local measurements cannot establish a speedup at comparable quality.

## Why the source relation matters

The paid reader classified all 420 agreements correctly and missed 6 of 440 marked conflicts. In the remaining 289 conflicts it made 133 errors, giving 53.98% accuracy. A constant disabled answer would be right on 147 of those 289 notices. On the lexical stress set the reader made 82 errors in 147 items. Flipping the unknown polarity words left the fitted trigram features unchanged on all 147. The pair system answered just 6 of those 32 workflows and made no wrong returns. That count illustrates how abstention can obscure a reader failure.

A [separate diagnostic](BINDING_DIAGNOSTIC.md) was designed after observing the results. On each unmarked conflict, swap the two source names in the directive while leaving both reports unchanged. The right answer must switch. Then, starting from the original notice, swap the same two names everywhere. The right answer must stay fixed.

| Seed 11 paid reader | Unseen | Reused |
| --- | ---: | ---: |
| Correct original answers | 156 | 138 |
| Predictions changed after reversing authority | 22 | 43 |
| Original and reversed answers both correct | 16 | 15 |
| Predictions changed after consistent renaming | 38 | 67 |
| Correct on the original and both edits | 1 | 3 |

Results are counts out of 289 related notices from 179 test workflows. In the unseen arm 263 directive reversals retained every word count. Of those 263, the paid classifier still changed its binary prediction only 22 times. The fitted vector did change on 240, so identical inputs cannot alone explain the insensitivity. These edited readings have no workflow-level interpretation. They were never used in calibration, fitting or policy comparison. The [complete diagnostic](../reports/redesign/checks/binding.json) retains both other seeds and the simpler controls.

## Implications for the next experiment

The exact study supports using two-step value as a demanding benchmark when the graph fits in memory. It does not establish a runtime advantage. On live local calls, pair averaged 0.875 ms, one-step value 1.047 ms, two-step value 1.698 ms and exhaustive batching 0.694 ms. A clean repeat gave 1.213 ms for pair and 0.960 ms for batching, again about 26% slower for pair. One invocation can process many items. The price schedule is synthetic and cannot establish a deployment saving.

The next useful test is whether a reader can follow a changed authority rule while staying invariant to a harmless rename. Keep both tests on separately authored text, freeze the model before calibration, and retain the bigram control. Carry one-step and two-step value into a new split with the same readings. Reconsider scaling only if coverage and error meet the declared targets and a live matched comparison improves on the strongest eligible baseline. The present results support neither a general advantage for pair separation nor a publication claim.

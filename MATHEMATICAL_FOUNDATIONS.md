# Mathematical foundations

**Design note v0.1** · Results below are elementary deductions under stated assumptions. Their novelty has not been established. They specify the behavior against which an implementation can be falsified. The statistical result is a split-conformal construction, following the research summarized in [the literature review](LITERATURE_REVIEW.md).

## 1. Finite model

Let $G=(V,E)$ be a directed acyclic graph with distinct source $s$ and goal $g$. Each edge $e$ has a unique ID, a positive integer execution cost $c_e$ and a Boolean guard $h_e$. For the pilot a guard is a conjunction of signed literals. An empty conjunction is true. Parallel edges are allowed and paths are sequences of **edge IDs**.

There are $d$ Boolean facts. A public formula $F$ in conjunctive normal form defines the nonempty universe

$$
W=\{w\in\{0,1\}^d:F(w)=1\}.
$$

An empty list of clauses is true. The hidden interpretation $w^\star$ is in $W$. It is available to the evaluator. Only the exact query service may reveal authorized individual bits. One assignment governs the entire workflow, so guards at different edges cannot silently choose different versions of the same fact.

For a path $P$, write $C(P)=\sum_{e\in P}c_e$ and $P\in\mathcal P(w)$ if it is a valid source-to-goal path with all guards true at $w$. Let $D(w)$ be the minimum feasible cost, with $D(w)=+\infty$ for an unreachable goal.

For a fixed tolerance $\varepsilon\geq0$, the acceptable answers are

$$
A_\varepsilon(w)=
\begin{cases}
\{\text{NO\_PLAN}\} & D(w)=+\infty,\\
\{P\in\mathcal P(w):C(P)\leq D(w)+\varepsilon\} & \text{otherwise}.
\end{cases}
$$

The bad-decision indicator is $B(y,w)=\mathbf 1[y\notin A_\varepsilon(w)]$ for a substantive answer. Abstention is counted separately. Use set membership when scoring ties. Never subtract two infinities.

A single answer must work across the worlds being certified. Allowing a different path in each world solves a weaker problem.

## 2. An exact certificate for a nonempty set

Let $S\subseteq W$, $S\ne\varnothing$. Let $G_\cap(S)$ keep exactly the edges whose guards are true in every $w\in S$. Define

$$
L(S)=\min_{w\in S}D(w),\qquad
U(S)=\operatorname{dist}_{G_\cap(S)}(s,g).
$$

These definitions exploit fixed edge costs. Computing a shortest path over the union of possible edges may mix contradictory facts and underestimate $L$. Use per-world distances or an equivalent exact joint solver.

### Proposition 1. Common-answer test

1. If $L=+\infty$, return `NO_PLAN`.
2. If $L$ is finite, an acceptable shared path exists exactly when $U$ is finite and $U-L\leq\varepsilon$. A shortest path of $G_\cap(S)$ is then a witness.
3. Otherwise no single answer works for all of $S$. This calls for acquisition or abstention. It does not establish infeasibility of the true task.

**Proof.** When all distances are infinite, all worlds accept `NO_PLAN`. Otherwise some world has a path and rules out that answer. Every shared feasible path belongs to the intersection graph and has cost at least $U$. In the world attaining $L$, its cost must be at most $L+\varepsilon$. Conversely a shortest intersection path of cost at most $L+\varepsilon$ is feasible in every world and has cost at most $D(w)+\varepsilon$ for every $w$. If some worlds have no path and others do, the intersection has no path. This covers the mixed case. $\square$

For an arbitrary proposed path, verify its own cost and guards. The existence of a better shared path does not validate a submitted path.

### Producing counterexamples

For a candidate $y$, find a world where it fails. The reason is one of the following.

- `UNAVAILABLE` with a failed edge and signed literal.
- `REGRET` with a feasible cheaper path and a strictly positive excess beyond the allowed tolerance.
- `FALSE_NO_PLAN` with a feasible path.

A malformed path is an implementation failure. Reject it before statistical scoring and count it as a bad return if actually emitted. Prefer the lowest-scored disqualifying world and break exact ties deterministically. Missing worlds or a solver timeout cannot establish correctness.

### Cost and limits

Let $M=|W|\leq2^d$, $H$ be the total guard size, and $n=|V|$, $m=|E|$. After world generation and topological sorting, all per-world distances can be computed in $O(M(n+m+H))$ time. A full edge mask cache costs $O(Mm)$ bits when packed, in addition to distances and world IDs. A streamed implementation may trade time for memory. Explicit enumeration is exponential in $d$. State the actual caps and profile before extending them.

## 3. Exact queries and the price of information

In Track E, acquiring bit $j$ costs $a_j>0$. The consistent set is filtered to $S_{j,b}=\{w\in S:w_j=b\}$ after observing $b$. The true world always survives a correct exact query. Only consider a split if both children are nonempty.

With the pilot's uniform prior over valid worlds and no budget limit, the minimum expected remaining acquisition cost is

$$
V(S)=
\begin{cases}
0 & \bigcap_{w\in S} A_\varepsilon(w)\ne\varnothing,\\
\displaystyle\min_{j}\left[a_j+\sum_{b=0}^{1}
\frac{|S_{j,b}|}{|S|}V(S_{j,b})\right] & \text{otherwise}.
\end{cases}
$$

**Justification.** The first action incurs its known cost and partitions the posterior. Conditional on the result, the optimal continuation has the value of that child. Every informative action reduces set size, and singleton sets admit a correct answer. Induction proves the recurrence. A memoized solver can use consistent-world bit masks. Each fact is unobserved, false or true, hence at most $3^d$ observation patterns, often fewer. Restrict this reference to small cases.

This is an optimum for **expected** acquisition cost under the specified prior, exact responses, full coverage, zero errors and unrestricted total budget. A heuristic can cost less on a single realized world. Compare expected values under the same uniform prior. A noisy, abstaining or budget-limited policy has a different objective.

### Worked example

Use the four workflows in [README.md](README.md) with $W=\{0,1\}^2$ and bit order $(v,b)$. The distance vector in lexicographic order is $(8,5,8,5)$. The intersection path C costs 8. The apparent cost-3 route cannot exist. Thus $L=5$, $U=8$ and the exact tolerance boundary is 3.

For $\varepsilon=0$, one query of $b$ suffices. No zero-query decision is valid. For unit prices $V(W)=1$. Starting with $v$ requires a second check of $b$ in either branch. At $\varepsilon=3$, $V(W)=0$. These are hand calculations, not experimental results.

## 4. Fallible readings and decision margins

Track N keeps the full valid universe. A paid model output changes scores, with no deletion of a world based solely on a prediction. Each prefix $t$ has a current probability estimate $p_{tj}$ for each bit. Start with inexpensive readings. A paid reading replaces the estimate for its bit in the first design. Additional fusion rules are separate ablations.

Define local incompatibility $\ell_{tj}(1)=1-p_{tj}$ and $\ell_{tj}(0)=p_{tj}$. Use a normalized world score

$$
r_t(w)=\max_j\ell_{tj}(w_j),\qquad
s_t(w)=r_t(w)-\min_{u\in W} r_t(u).
$$

For zero facts use $r_t=0$. Larger scores indicate less plausible worlds. The normalization ensures $S_t(q)=\{w:s_t(w)\leq q\}$ is nonempty for $q\geq0$. No probabilistic independence of facts is needed. Scores are rankings, not calibrated joint probabilities. Freeze the score definition before calibration.

For any candidate answer define

$$
m_t(y)=\min_{w\in W:\ B(y,w)=1} s_t(w),
\qquad \min\varnothing=+\infty .
$$

For finite $q\geq0$, $m_t(y)>q$ exactly when $y$ is acceptable throughout $S_t(q)$. Equality must reject. A witness with score equal to the threshold belongs to the set.

### Exact choice of a candidate independent of the deployment threshold

Sort the distinct scores and group ties. Add complete groups in increasing order. Test the common-answer condition of Proposition 1 on each prefix. Once the test fails, no superset can restore a common answer, since adding worlds only removes acceptable answers.

- If all groups pass, choose the common solution for $W$ and set its margin to $+\infty$.
- Otherwise choose the deterministic common solution from the last passing group. Its margin equals the first failing score. No candidate can have a larger margin.
- If the first tied group fails, that score is zero. Choose a deterministic optimum in the first lexicographic minimum-score world, using `NO_PLAN` if needed. All candidates have margin zero. The stopping rule will keep checking or abstain.

**Proof.** Any answer with margin strictly greater than the first failing score would solve the whole failing prefix, contradicting the test. An answer from the previous prefix has no violation below that score. In the initial-tie case every candidate fails in the zero group. $\square$

Implement this by enumerating worlds, preprocessing distances and maintaining an intersection edge mask and running minimum distance. At most $M$ DAG shortest-path updates follow the $O(M\log M)$ sort. Equal scores must enter together. A tiny exhaustive path enumerator should cross-check every returned optimum margin. Quantize score inputs to a documented integer grid for reproducible tie handling.

## 5. Calibrating a complete trajectory

Fix the reader, scheduling policy, weights, scoring convention, randomization law, budget and proposal rule using training and validation only. For each calibration problem simulate the entire potential trajectory through horizon $T_i$, **without consulting the threshold being calibrated**. Prefix zero counts. The order can depend on readings already observed. A policy-independent resource limit, no remaining actions, or an exact all-world solution can terminate the trajectory.

Let $y_{it}$ be the chosen candidate. For each fully labeled calibration episode define

$$
Z_i=\max\left(\{0\}\cup
\{m_{it}(y_{it}): 0\leq t\leq T_i,\ B(y_{it},w_i^\star)=1\}\right).
$$

An incorrect proposal cannot have infinite margin under a valid world model. Such a trace signals a bug. For $n_c$ calibration episodes, let $k=\lceil(n_c+1)(1-\alpha)\rceil$. Use the $k$-th order statistic of the calibration scores, indexing from one. If $k>n_c$, take $q=+\infty$ and abstain in the calibrated mode. No interpolation.

At test time, replay the same policy online and stop at the first prefix with $m_t(y_t)>q$. Otherwise abstain at the limit. The threshold only controls stopping. Reusing it to choose the next action or recompute a new candidate outside the calibrated trajectory invalidates this construction.

### Proposition 2. Marginal bad-return control

Under exchangeability of the full calibration and future episodes, including the randomization used to construct potential trajectories, and the fixed pipeline above,

$$
\Pr(\text{return a substantive answer and it is unacceptable})\leq\alpha.
$$

**Proof.** A bad return implies that at some visited prefix a bad candidate had margin strictly exceeding $q$. Consequently $Z_{\rm new}>q$. By exchangeability the rank of the new score among $n_c+1$ scores, breaking ties randomly, is uniform. Strict exceedance gives probability at most $(n_c+1-k)/(n_c+1)\leq\alpha$ when $k\leq n_c$. An infinite threshold gives zero bad returns by abstention. $\square$

This is a marginal statement across calibration and future draws. It gives neither a guarantee conditional on a particular fitted threshold nor a bound of $\alpha$ among returned decisions. It does not extend automatically to new domains, changed readers, changed budgets, omitted worlds or post-selection across policies. Report empirical conditional error and coverage separately. Calibrate each policy independently and designate the primary policy before looking at calibration performance.

### A directly comparable control

On the **same** potential trajectories, define $Z_i^{\rm world}=\max_t s_{it}(w_i^\star)$. Every incorrect proposal has $m_{it}(y_{it})\leq s_{it}(w_i^\star)$. Hence $Z_i\leq Z_i^{\rm world}$ pointwise, so $q_{\rm decision}\leq q_{\rm world}$ for the same rank. With the same candidates and stopping rules, the decision threshold stops no later whenever the world threshold returns. It may also return when the world rule abstains.

This ordering follows algebraically. A strict or useful saving, low conditional error, or faster execution does not follow. The world rule can also be more accurate by abstaining more often. Pre-register an ablation against a simpler candidate confidence score calibrated with the same trajectory maximum.

## 6. Which fact should be checked?

Given the current candidate $y$, partition the current worlds into $G_y$ accepting it and $B_y$ rejecting it. In E use the surviving set and uniform weights. In N use $W$ and positive normalized weights proportional to $\exp(-\lambda s_t(w))$, with $\lambda$ frozen on validation. These weights guide acquisition only.

For a checkable fact $j$ and bit $b$ define $g_{jb}$ and $b_{jb}$ as total weights of accepting and rejecting worlds respectively with value $b$. One heuristic is

$$
J(j)=\frac{g_{j0}b_{j1}+g_{j1}b_{j0}}{a_j}.
$$

This is the weighted mass of accepting–rejecting pairs separated by $j$ per unit cost. It can be computed in $O(dM)$ without explicitly forming pairs. In E use the optimum path of a minimum-distance world as the provisional candidate when unresolved. In N use the margin-maximizing proposal. Choose the largest score, then lower price, then canonical fact ID. If all scores vanish, use the entropy-per-cost rule on available facts, or abstain if exhausted.

This score resembles decision-region active learning. It is a heuristic, especially for noisy readers. Candidate regions can overlap, current answers may change and the check may be wrong. No greedy approximation ratio is assumed. Use the exact dynamic program, one-step lookahead and an independent uncertainty-only policy as controls.

## 7. Open proof obligations

1. Characterize families where shared facts give a strict acquisition saving, and construct a family where pair separation is worse than a simpler selector.
2. Determine whether an incremental solver or provably conservative relaxation can scale beyond explicit worlds without false certification.
3. Bound or measure the penalty of paying for a batch before observing the first result.
4. Study calibration under changes of task mix with fresh assumptions and data. Treat shifted tests as empirical stress tests until then.

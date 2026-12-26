# Replaying a decision

[Open the explorer](https://chabelbossa.github.io/selective-reading/explorer.html#examples) or [generate the primary run](README.md#reproduce-the-study) to replay the cases in the terminal. In the browser, compare the same case under three wordings. The true assignment is hidden until you select the evaluator checkbox.

## Try an exact two-step purchase

```sh
python -m aletheia demo --fixture lookahead --track exact
```

The [three-fact example](benchmarks/lookahead.json) has one path. It needs both `a` and `b`. Either costs 2 to read. An unrelated `c` costs 1. With uniform independent facts, `NO_PLAN` is correct in six of eight worlds. Reading `a` alone gives four worlds where no plan is possible and four where the result is tied. The best answer still covers six worlds on average. Every one-step gain is zero, so the fallback reads `c` first.

With two steps, read `a` and buy `b` only if `a` holds. The expected bill is `2 + 0.5 × 2 = 3`. Covered probability rises by 0.25 for a gain per credit of 1/12. The dynamic program agrees on price 3. Entropy and one-step value both cost 4. This hand case isolates complementarity. The empirical results use separate workflows. Run `python -S papers/check_exact_choices.py runs/hard-pilot-local` to reproduce the optimal costs and the two value policies independently across the exact pilot, including the route mesh and sensitivity settings.

## Reconstruct a bad noisy return

```sh
python -m aletheia replay --run runs/hard-pilot-local --case bad
python -m aletheia replay --run runs/hard-pilot-local --case bad --system 11/base/entropy
python -m aletheia replay --run runs/hard-pilot-local --case bad --method world
python -m aletheia replay --run runs/hard-pilot-local --case bad --json
```

Inspect `cd212e4ccdf29532ff9a9e31`. In order, the facts are indigo, silver and snow. Read this third notice before revealing the evaluator in the offline replay.

> It is marked blocked on the memo. Its status in the list is allowed. Prefer the list to the memo when checking the snow format.

The list wins. Snow is enabled. The initial estimate gives it only 18.94% and the paid reader lowers that to 12.00%. The log also overrides the file on indigo. Both readers incorrectly put indigo above 50%. The true world is `011`.

| Prefix | Newly paid item | Cumulative price | Margin | Pair decision |
| --- | --- | ---: | ---: | --- |
| 0 | None | 0 | 0.237256 | Continue |
| 1 | Snow | 1 | 0.237256 | Continue |
| 2 | Indigo | 3 | 0.470944 | Continue |
| 3 | Silver | 6 | 0.558442 | Return |

Pair's threshold is 0.530606, the 190th of 199 calibration scores. The first strict crossing leaves only `110` in scope. Its verified route `e037 → e290 → e072` needs snow disabled. The actual world has score 0.659252 and rejects that route. The correct route `e238 → e130` needs silver enabled and indigo disabled. Its execution cost is 3. The certificate passes, and the return counts as an error. Entropy spends the same 6 acquisition credits but abstains at its own cutoff of 0.592856.

## Verify a success and an avoidable expense

```sh
python -m aletheia replay --run runs/hard-pilot-local --case paid_success
python -m aletheia replay --run runs/hard-pilot-local --case loss
python -m aletheia replay --run runs/hard-pilot-local --case loss --system 11/base/entropy
python -m aletheia replay --run runs/hard-pilot-local --case loss --system 11/base/margin
```

- In `3d70fe70d13ef0fdf66ae196`, buying navy and jade costs 3. The margin rises from 0 to 0.297175 to 0.607611. The returned two-edge path covers `010`, `100` and `110`, including the real `010`. Teal remains unread by the paid model.
- In `bed11beb1560a5e949ce60ca`, pair reads blue for 3 while entropy reads teal for 2. Both stop after one purchase and return `e006 → e131` correctly. The expected-margin rule also spends 2. The workflow shows why a useful question can still be overpriced.

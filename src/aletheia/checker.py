"""Bounded proof checker, independent of production graph and query code."""

from __future__ import annotations

from typing import Literal, NamedTuple

from .records import Observation, Rule
from .reference import Oracle
from .schema import (
    GRID,
    Row,
    SolverLimit,
    Workflow,
    answer,
    decision,
    digest,
    dumps,
    integer,
    require,
)


class Verdict(NamedTuple):
    status: Literal["VERIFIED", "REJECTED", "UNVERIFIED"]
    reason: str


def check(
    g: Workflow,
    proof: Row,
    obs: tuple[Observation, ...],
    initial: tuple[int, ...] | None = None,
    rule: Rule | None = None,
    oracle: Oracle | None = None,
) -> Verdict:
    """Supply trusted input, transcript and rule separately from the untrusted proof."""
    try:
        ref = oracle or Oracle(g)
        require(ref.graph == g, "oracle conflict")
        # Reconstruct the prefix independently of the production replay helper.
        prices = dict(zip(g.facts, g.prices, strict=True))
        require(len({o.fact for o in obs}) == len(obs), "repeated observation")
        require(sum(integer(o.price, 1) for o in obs) <= g.budget, "overspent prefix")
        for step, o in enumerate(obs, 1):
            require(integer(o.step) == step and prices[o.fact] == o.price, "step or price mismatch")
            require(isinstance(o.reader, str) and bool(o.reader), "invalid reader")
            if initial is None:
                require(o.mode == "exact" and o.reader == "exact", "expected an exact reading")
                integer(o.value, 0, 1)
            else:
                require(o.mode == "noisy" and o.reader != "exact", "expected a fallible reading")
                integer(o.value, 0, GRID)
        values = None
        if initial is not None:
            estimates = dict(zip(g.facts, (integer(v, 0, GRID) for v in initial), strict=True))
            estimates.update((o.fact, o.value) for o in obs)
            values = tuple(estimates[f] for f in g.facts)
        y = answer(proof["decision"])
        require(y != "ABSTAIN", "abstention cannot be certified")
        score: int | float | None = None
        if values is None:
            require(rule is None, "inapplicable threshold")
            scope = "exact-prefix"
            ws = tuple(
                w for w in ref.worlds if all(ref.truth[w][o.fact] == bool(o.value) for o in obs)
            )
        else:
            require(rule is not None, "missing calibration")
            assert rule is not None
            choice, margin, scores, confidence, _ = ref.proposal(values)
            require(y == choice, "wrong proposal")
            if rule.method == "confidence":
                scope = "one-minimum-world-only"
                ws = (min(w for w, s in scores.items() if s == 0),)
                score = confidence
            else:
                scope = "score-at-most-threshold"
                ws = tuple(w for w, s in scores.items() if s <= rule.threshold)
                score = margin
            require(score > rule.threshold, "non-strict stop")
        lower, upper, _ = ref.bounds(ws)
        require(all(y in ref.valid[w] for w in ws), "invalid on certified scope")
        expected = {
            "schema": "proof.v1",
            "input": digest(g.public()),
            "epsilon": g.epsilon,
            "observations": [o.row() for o in obs],
            "initial": initial,
            "scope": scope,
            "rule": rule.row() if rule else None,
            "score": score,
            "worlds": ws,
            "count": len(ws),
            "lower": lower,
            "upper": upper,
            "decision": decision(y),
            "credits": ref.costs[y] if isinstance(y, tuple) else None,
        }
        require(dumps(expected) == dumps(proof), "inconsistent or missing evidence fields")
        return Verdict("VERIFIED", scope)
    except SolverLimit as e:
        return Verdict("UNVERIFIED", str(e))
    except (KeyError, ValueError, TypeError, AttributeError, IndexError, RecursionError) as e:
        return Verdict("REJECTED", str(e))

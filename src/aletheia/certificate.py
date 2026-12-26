"""Produce evidence. The independent acceptance logic lives in checker.py."""

from __future__ import annotations

from .records import Observation, Rule, replay
from .schema import Answer, Row, decision, digest, portable, require
from .solver import Space, indices


def issue(
    space: Space,
    y: Answer,
    obs: tuple[Observation, ...],
    initial: tuple[int, ...] | None = None,
    rule: Rule | None = None,
) -> Row:
    g = space.graph
    require(y != "ABSTAIN", "abstention makes no claim")
    subset = space.full
    values = replay(g, obs, initial)
    score: int | float | None = None
    kind = "exact-prefix"
    if values is None:
        require(rule is None, "unexpected rule")
        for o in obs:
            ones = space.ones[g.facts.index(o.fact)]
            subset &= ones if o.value else ~ones
    else:
        require(rule is not None, "missing stopping rule")
        assert rule is not None
        proposal = space.propose(values)
        require(y == proposal.answer, "answer differs from fixed proposal")
        if rule.method == "confidence":
            kind = "one-minimum-world-only"
            score = proposal.confidence
            subset = 1 << proposal.scores.index(0)
        else:
            kind = "score-at-most-threshold"
            score = proposal.margin
            subset = sum(1 << i for i, r in enumerate(proposal.scores) if r <= rule.threshold)
        require(score > rule.threshold, "stop is not licensed")
    lower, upper, _ = space.bounds(subset)
    require(space.accepting(y) & subset == subset, "unsupported answer")
    worlds = [space.worlds[i] for i in indices(subset)]
    return dict(
        portable(
            {
                "schema": "proof.v1",
                "input": digest(g.public()),
                "epsilon": g.epsilon,
                "observations": [o.row() for o in obs],
                "initial": initial,
                "scope": kind,
                "rule": rule.row() if rule else None,
                "score": score,
                "worlds": worlds,
                "count": len(worlds),
                "lower": lower,
                "upper": upper,
                "decision": decision(y),
                "credits": sum(e.cost for e in space.path(y)) if isinstance(y, tuple) else None,
            }
        )
    )

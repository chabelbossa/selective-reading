"""Evaluator side only. Join reference labels after fixing the complete trajectory."""

from __future__ import annotations

import math
from collections.abc import Sequence
from fractions import Fraction
from typing import Literal

from .records import Rule
from .reference import Oracle
from .schema import GRID, INF, Number, Row, digest, integer, portable, require
from .trajectory import Trace

type Method = Literal["decision", "world", "confidence"]
METHODS: tuple[Method, ...] = ("decision", "world", "confidence")


def order_statistic(values: Sequence[int], alpha: str | float) -> tuple[int, Number]:
    level = Fraction(str(alpha))
    require(0 < level < 1, "alpha must be in (0,1)")
    numbers = sorted(integer(v, 0, GRID) for v in values)
    k = math.ceil((len(numbers) + 1) * (1 - level))
    return k, numbers[k - 1] if k <= len(numbers) else INF


def label(trace: Trace, ref: Oracle, truth: str) -> Row:
    result = {"decision": 0, "world": 0, "confidence": 0}
    i = ref.worlds.index(truth)
    for t, point in enumerate(trace.points):
        if not trace.eligible(t):
            continue
        p = point.proposal
        result["world"] = max(result["world"], p.scores[i])
        if p.answer not in ref.valid[truth]:
            require(
                p.margin != INF and p.margin <= p.scores[i], "impossible margin for a bad proposal"
            )
            result["decision"] = max(result["decision"], int(p.margin))
            result["confidence"] = max(result["confidence"], p.confidence)
    return result


def calibrate(pipeline: Row, entries: Sequence[Row], alpha: str) -> Row:
    require(pipeline.get("risk", alpha) == alpha, "pipeline risk mismatch")
    require(len({e["group"] for e in entries}) == len(entries), "duplicate calibration group")
    require(all(e["decision"] <= e["world"] for e in entries), "violated score ordering")
    ranks = {method: order_statistic([e[method] for e in entries], alpha) for method in METHODS}
    require(ranks["decision"][1] <= ranks["world"][1], "invalid cutoff order")
    data = portable(
        {
            "pipeline": pipeline,
            "fingerprint": digest(pipeline),
            "n": len(entries),
            "alpha": alpha,
            "scores": entries,
            "rank": ranks["decision"][0],
            "thresholds": {k: v[1] for k, v in ranks.items()},
        }
    )
    return {**data, "digest": digest(data)}


def bind(record: Row, pipeline: Row, method: Method) -> Rule:
    """Bind once per frozen pipeline. No fitting, threshold search or mutation here."""
    require(record["fingerprint"] == digest(pipeline), "pipeline fingerprint mismatch")
    expected = calibrate(pipeline, record["scores"], record["alpha"])
    require(digest(record) == digest(expected), "calibration integrity failure")
    raw = record["thresholds"][method]
    return Rule(
        method, INF if raw == {"infinity": True} else integer(raw, 0, GRID), record["digest"]
    )

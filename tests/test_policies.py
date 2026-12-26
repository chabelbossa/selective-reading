import random
from dataclasses import replace
from fractions import Fraction
from functools import cache
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from aletheia.checker import check
from aletheia.exact import run_exact
from aletheia.generator import build, config, generate_graph, renamed, signature
from aletheia.learning import fit_rankers, restore_rankers, training_states
from aletheia.policies import EXACT, Selector
from aletheia.reference import Oracle
from aletheia.schema import InvalidInput, parse, read
from aletheia.solver import Space


def fixture():
    return parse(read(Path("benchmarks/export.json")))


def test_optimum():
    g = fixture()
    s = Space(g)
    dp = Selector(s).program()
    assert dp.value(s.full) == 1
    assert dp.optimal(s.full) == (1,)
    assert dp.costs[s.full][0] == 8
    assert Selector(Space(replace(g, epsilon=3))).program().value(s.full) == 0
    r = run_exact(Selector(s), "optimal", lambda f: int(f == "b"))
    assert r.answer == ("b1", "b2") and r.cost == 1


def test_zero_budget_and_no_repeats():
    g = replace(fixture(), budget=0)
    for eps, y in [(0, "ABSTAIN"), (3, ("c1", "c2"))]:
        r = run_exact(Selector(Space(replace(g, epsilon=eps))), "pair", lambda f: pytest.fail(f))
        assert r.answer == y and not r.history
    s = Space(fixture())
    p = Selector(s)
    p.choose = lambda *args: 0
    with pytest.raises(InvalidInput, match="forbidden action"):
        run_exact(p, "pair", lambda _: 0)


def test_answers_and_idempotent_generation():
    cases, a = build(config("smoke"), "simulated")
    assert (cases, a) == build(config("smoke"), "simulated")
    assert len({c.group for c in cases}) == a["groups"]
    train = [c for c in cases if c.split == "train"]
    with pytest.raises(InvalidInput):
        training_states(cases)
    learned = fit_rankers(training_states(train), 11)
    rankers = restore_rankers({k: v.row() for k, v in learned.items()})
    for c in cases:
        if c.split != "test":
            continue
        assert signature(renamed(c, 23).graph) == c.group
        s = Space(c.graph)
        p = Selector(s, rankers)
        ref = Oracle(c.graph)
        for name in EXACT:
            total = 0
            for w in s.worlds:
                result = run_exact(
                    p,
                    name,
                    lambda f, w=w, facts=c.graph.facts: int(w[facts.index(f)]),
                    random.Random(10).randrange,
                )
                assert result.answer in ref.valid[w]
                assert check(c.graph, result.proof, result.history, oracle=ref).status == "VERIFIED"
                total += result.cost
            assert total >= p.program().solve(s.full)
            if name == "optimal":
                assert total == p.program().solve(s.full)


@given(st.integers(0, 100000), st.integers(0, 3))
@settings(max_examples=40, deadline=None)
def test_independent_dp(trial, eps):
    g = replace(generate_graph(510, "base", trial), epsilon=eps)
    oracle = Oracle(g)

    @cache
    def value(ws):
        if set.intersection(*(oracle.valid[w] for w in ws)):
            return Fraction(0)
        outcomes = []
        for j, price in enumerate(g.prices):
            children = [tuple(w for w in ws if w[j] == b) for b in "01"]
            if all(children):
                outcomes.append(price + sum(Fraction(len(c), len(ws)) * value(c) for c in children))
        return min(outcomes)

    space = Space(g)
    assert value(oracle.worlds) == Fraction(
        Selector(space).program().solve(space.full), len(space.worlds)
    )

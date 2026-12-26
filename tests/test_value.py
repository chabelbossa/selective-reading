"""Independent fractional policy checks against exhaustive decision and observation trees."""

from dataclasses import replace
from fractions import Fraction as F
from itertools import product
from math import prod
from pathlib import Path

import pytest

from aletheia.acquisition import Channel, Planner, Signal, regions, stratum
from aletheia.exact import run_exact
from aletheia.generator import build, config, generate_graph
from aletheia.perception import fit_channel
from aletheia.policies import Selector, State, available
from aletheia.reference import Oracle
from aletheia.schema import GRID, INF, InvalidInput, parse, read
from aletheia.solver import Space
from aletheia.trajectory import walk

CHANNEL = Channel(
    (
        Signal((1, 7), 10, (120000, 730000)),
        Signal((3, 9), 11, (75000, 810000)),
        Signal((1, 8), 9, (100000, 910000)),
    )
)


def initial(s, estimates=()):
    actions, budget = available(s, s.full, (), not estimates)
    p = s.propose(estimates) if estimates else None
    return State(
        s.full,
        (),
        actions,
        budget,
        p.answer if p else s.optimistic(s.full),
        estimates,
        p.scores if p else (),
    )


def independent(ref, state, depth):
    """Direct enumeration over world strings and all plans including both second actions."""
    actions = state.available
    prices = ref.graph.prices
    estimates = [min(999000, max(1000, v)) for v in state.estimates]
    weights = {
        w: prod(F(p if b == "1" else GRID - p, GRID) for b, p in zip(w, estimates, strict=False))
        for i, w in enumerate(ref.worlds)
        if (1 << i) & state.subset
    }
    total = sum(weights.values())
    decisions = set.union(*ref.valid.values())

    def best(ws):
        return max(sum(m for w, m in ws.items() if y in ref.valid[w]) for y in decisions)

    def chance(w, j, y):
        if not estimates:
            return int(w[j]) == y
        signal = CHANNEL.bins[stratum(estimates[j])]
        p = F(signal.numerators[int(w[j])], signal.denominator)
        return p if y else 1 - p

    scores = {}
    for j in actions:
        choices = [None] + [
            k for k in actions if depth == 2 and k != j and prices[k] + prices[j] <= state.remaining
        ]
        candidates = []
        for plan in product(choices, repeat=2):
            value = 0
            price = prices[j] * total
            for y, k in enumerate(plan):
                m = {w: v * chance(w, j, y) for w, v in weights.items()}
                if k is None:
                    value += best(m)
                else:
                    price += prices[k] * sum(m.values())
                    for z in (0, 1):
                        value += best({w: v * chance(w, k, z) for w, v in m.items()})
            candidates.append(F(value - best(weights), price))
        scores[j] = max(candidates)
    return scores


@pytest.mark.parametrize("noisy", [False, True])
@pytest.mark.parametrize("epsilon", [0, 1, 3])
def test_expected_values_against_all_plans(noisy, epsilon):
    graphs = [
        parse(read(Path(f"benchmarks/{key}.json"))) for key in ("overlap", "export", "lookahead")
    ] + [generate_graph(37, "base", k) for k in range(4)]
    for g in graphs:
        g = replace(g, epsilon=epsilon)
        ref = Oracle(g)
        s = Space(g)
        estimates = (0, 950000, 400000, 500000, 1000000, 270000)[: len(g.facts)] if noisy else ()
        st = initial(s, estimates)
        planner = Planner(s, CHANNEL if noisy else None)
        for depth, policy in enumerate(("voi", "voi2"), 1):
            assert planner.scores(policy, st) == independent(ref, st, depth)
        if noisy and (margin := ref.proposal(estimates).margin) != INF:
            scores = planner.scores("margin", st)
            for j in st.available:
                ps = [F(min(999000, max(1000, p)), GRID) for p in estimates]
                m = {
                    w: prod(p if b == "1" else 1 - p for p, b in zip(ps, w, strict=True))
                    for w in ref.worlds
                }
                signal = CHANNEL.bins[stratum(estimates[j])]
                q = sum(
                    m[w] * F(signal.numerators[int(w[j])], signal.denominator) for w in ref.worlds
                ) / sum(m.values())
                gaps = [
                    ref.proposal((*estimates[:j], v, *estimates[j + 1 :])).margin
                    for v in signal.estimates
                ]
                assert scores[j] == max(0, ((1 - q) * gaps[0] + q * gaps[1] - margin) / g.prices[j])


def test_no_myopic_value_but_useful_conditional_second_action():
    g = parse(read(Path("benchmarks/lookahead.json")))
    s = Space(g)
    planner = Planner(s, None)
    state = initial(s)
    assert planner.scores("voi", state) == {0: 0, 1: 0, 2: 0}
    assert planner.scores("voi2", state) == {0: F(1, 12), 1: F(1, 12), 2: 0}
    assert planner.scores("voi2", replace(state, remaining=3)) == {0: 0, 1: 0, 2: 0}
    selector = Selector(s)
    assert selector.choose("voi", state) == 2
    assert selector.choose("voi2", state) == 0
    for name, expected in (("voi", 4), ("voi2", 3), ("optimal", 3)):
        total = sum(
            run_exact(selector, name, dict(zip(g.facts, map(int, w), strict=True)).__getitem__).cost
            for w in s.worlds
        )
        assert total == expected * len(s.worlds)
    # Conditioning changes both the surviving mass and the set of feasible tests.
    mask = s.ones[0]
    conditioned = replace(state, subset=mask, remaining=3, available=(1, 2))
    assert planner.scores("voi2", conditioned) == independent(Oracle(g), conditioned, 2)


def test_noncanonical_common_route_is_counted():
    graph = read(Path("benchmarks/overlap.json"))
    graph["edges"] = [["A", "s", "t", 1, ["a"]], ["B", "s", "t", 1, ["-a"]], ["Z", "s", "t", 1, []]]
    s = Space(parse(graph))
    assert ("Z",) not in {y for _, y in s.best}
    assert regions(s) == (tuple(range(len(s.worlds))),)
    assert not any(Planner(s, None).scores("voi", initial(s)).values())


def test_response_fit_is_validation_only_and_smoothed():
    cases, _ = build(config("hard-smoke"), "simulated")
    c = next(c for c in cases if c.split == "validation")
    c = replace(c, truth="0011")
    table = {
        (11, c.key): {
            "values": {
                "cheap": [250000, 250000, 500000, 749999],
                "paid": [0, 500000, 900000, 900001],
            }
        }
    }
    fitted = fit_channel([c], table, 11)
    channel = Channel.load(fitted)
    assert channel.bins[0] == channel.bins[2] == Signal((2, 2), 4, (250000, 750000))
    assert channel.bins[1] == Signal((8, 12), 16, (0, 766667))
    assert [stratum(p) for p in [249999, 250000, 749999, 750000]] == [0, 1, 1, 2]
    for split in ("train", "calibration", "test", "large", "change"):
        with pytest.raises(InvalidInput, match="only validation"):
            fit_channel([replace(c, split=split)], table, 11)
    with pytest.raises(InvalidInput):
        Channel.load({"bins": [[4, 1, 2, 0, GRID]] * 3})


@pytest.mark.parametrize("name", ["voi", "voi2", "margin"])
def test_noisy_lookahead_has_no_access_to_unpaid_predictions(name):
    s = Space(parse(read(Path("benchmarks/lookahead.json"))))

    def first(outcome):
        paid = []

        def read_one(facts):
            paid.extend(facts)
            return (outcome,)

        full = walk(Selector(s, channel=CHANNEL), name, (500000,) * 3, read_one, "paid")
        assert len(set(paid)) == len(paid) == len(full.points) - 1 == 3
        return paid[0]

    assert first(0) == first(GRID)
    with pytest.raises(ValueError, match="validation response model"):
        walk(Selector(s), name, (500000,) * 3, lambda _: (GRID,), "paid")

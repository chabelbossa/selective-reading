import copy
from dataclasses import replace
from itertools import product
from pathlib import Path

import pytest

from aletheia.calibration import METHODS, bind, calibrate, label, order_statistic
from aletheia.certificate import issue
from aletheia.checker import check
from aletheia.generator import build, config, rng
from aletheia.policies import NOISY, Selector
from aletheia.readers import LocalReader, reader_scores, simulate, train_readers
from aletheia.records import Rule
from aletheia.reference import Oracle
from aletheia.schema import GRID, INF, InvalidInput, parse, read
from aletheia.solver import Space
from aletheia.trajectory import walk


def test_ranks_and_strict():
    values = [0, 200000, 200000, 700000]
    assert order_statistic(values, 0.4) == (3, 200000)
    assert order_statistic(values, 0.05) == (5, INF)
    assert order_statistic([], 0.05) == (1, INF)
    assert order_statistic(list(range(199)), 0.05) == (190, 189)
    for alpha in (0, 1, -0.1, 2):
        with pytest.raises(ValueError):
            order_statistic([], alpha)
    with pytest.raises(InvalidInput):
        order_statistic([INF], 0.5)
    s = Space(parse(read(Path("benchmarks/export.json"))))
    rule = Rule("decision", 200000, "f" * 64)
    for p, expected in [(700000, None), (700001, 0)]:
        tr = walk(Selector(s), "cheap", (500000, p), lambda f: pytest.fail(str(f)), "paid")
        assert tr.stop(rule) == expected
    sure = Space(replace(s.graph, epsilon=3))
    tr = walk(Selector(sure), "pair", (0, GRID), lambda f: pytest.fail(str(f)), "paid")
    assert tr.stop(replace(rule, threshold=INF)) is None


def test_capability_and_no_future():
    s = Space(parse(read(Path("benchmarks/export.json"))))
    initial = (500000, 500000)
    visible = []

    class Spy(Selector):
        def choose(self, name, state, draw=None):
            visible.append(state)
            assert not hasattr(state, "truth") and not hasattr(state, "seed")
            assert not hasattr(self, "paid")
            return super().choose(name, state, draw)

    def run(truth, future):
        seen = []

        def paid(facts):
            seen.extend(facts)
            return tuple(future[f] for f in facts)

        tr = walk(Spy(s), "pair", initial, paid, "paid", stop=Rule("decision", 1, "1" * 64))
        label(tr, Oracle(s.graph), truth)
        return tr, seen

    a, seen = run("00", {"b": GRID, "v": 300000})
    b, other = run("11", {"b": 0, "v": 900000})
    assert seen == other == ["b"] and visible[0] == visible[1]
    assert a.points[-1].proposal.answer != b.points[-1].proposal.answer
    assert a.points[-1].proposal.scores == (500000, 0, 500000, 0)
    with pytest.raises(InvalidInput):
        walk(Selector(s), "pair", initial, lambda f: (0,), "exact")
    with pytest.raises(InvalidInput):
        walk(Selector(s), "pair", initial, lambda f: (), "paid")


def test_whole_trace_max_and_fingerprints():
    s = Space(parse(read(Path("benchmarks/export.json"))))
    tr = walk(Selector(s), "pair", (500000, 900000), lambda facts: (0,), "paid")
    stats = label(tr, Oracle(s.graph), "00")
    assert stats == {"decision": 400000, "world": 400000, "confidence": 900000}
    assert tr.points[-1].proposal.answer == ("c1", "c2")
    pipeline = {"policy": "pair", "model": "A", "budget": "sum", "score": "v1", "data": "r1"}
    entries = [stats | {"group": str(i)} for i in range(19)]
    fitted = calibrate(pipeline, entries, "0.05")
    assert bind(fitted, pipeline, "decision").threshold == 400000
    for k in pipeline:
        with pytest.raises(InvalidInput):
            bind(fitted, pipeline | {k: "changed"}, "decision")
    wrong = copy.deepcopy(fitted)
    wrong["thresholds"]["decision"] -= 1
    with pytest.raises(InvalidInput):
        bind(wrong, pipeline, "decision")
    with pytest.raises(InvalidInput):
        calibrate(pipeline, [*entries, entries[0]], "0.05")


def test_online_and_controls():
    cases, _ = build(config("smoke"), "simulated")
    for c in cases:
        if c.split != "test":
            continue
        s = Space(c.graph)
        ref = Oracle(c.graph)
        obs = simulate(c, 2579, 11)

        def paid(names, table=obs["paid"], facts=c.graph.facts):
            return tuple(table[facts.index(f)] for f in names)

        for name in set(NOISY) - {"linear", "mlp"}:

            def execute(rule=None, n=name, sp=s, initial=obs["cheap"], read=paid):
                return walk(
                    Selector(sp), n, initial, read, "paid", rng(2, "random").randrange, rule
                )

            full = execute()
            scores = label(full, ref, c.truth)
            assert scores["decision"] <= scores["world"]
            for q, method in product((0, 100000, 450000, INF), METHODS):
                rule = Rule(method, q, "0" * 64)
                live = execute(rule)
                at = full.stop(rule)
                assert (
                    live.points == full.points[: at + 1]
                    if at is not None
                    else live.points == full.points
                )
                if at is not None:
                    y = live.points[-1].proposal.answer
                    history = live.prefix(at)
                    proof = issue(s, y, history, obs["cheap"], rule)
                    assert check(s.graph, proof, history, obs["cheap"], rule).status == "VERIFIED"
                    if y not in ref.valid[c.truth]:
                        assert scores[method] > q


def test_readers_train_only():
    cases, _ = build(config("smoke"), "local")
    records = train_readers(cases[:12], cases[12:18], 11)
    with pytest.raises(InvalidInput):
        train_readers(cases[:12], cases[12:19], 11)
    with pytest.raises(InvalidInput):
        train_readers(cases[1:13], cases[12:18], 11)
    for params in records.values():
        reader = LocalReader(params)
        texts = cases[30].texts
        assert reader.predict(texts) == tuple(reader.predict([t])[0] for t in texts)
    assert reader_scores([1, 0], [0, 0], [GRID, GRID])["breaks"] == 1
    assert reader_scores([1, 0], [0, 0], [GRID, GRID])["fixes"] == 1

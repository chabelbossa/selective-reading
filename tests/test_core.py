"""Run without any dependencies with python -m unittest discover -s tests -p test_core.py."""

import copy
import itertools
import unittest
from dataclasses import replace
from pathlib import Path

from aletheia.certificate import issue
from aletheia.checker import check
from aletheia.records import Observation, Rule
from aletheia.reference import Oracle
from aletheia.schema import (
    GRID,
    INF,
    InvalidInput,
    SolverLimit,
    dumps,
    loads,
    parse,
    quantize,
    read,
)
from aletheia.solver import Space

FIXTURE = Path("benchmarks/export.json")


class Core(unittest.TestCase):
    def setUp(self):
        self.raw = read(FIXTURE)
        self.g = parse(self.raw)
        self.s = Space(self.g)

    def test_shared(self):
        s = self.s
        self.assertEqual([d for d, _ in s.best], [8, 5, 8, 5])
        self.assertEqual(s.bounds(s.full), (5, 8, None))
        self.assertEqual(s.bounds(s.ones[1]), (5, 5, ("b1", "b2")))
        self.assertEqual(s.bounds(s.full ^ s.ones[1]), (8, 8, ("c1", "c2")))
        for eps, expected in [(2, None), (3, ("c1", "c2"))]:
            self.assertEqual(Space(replace(self.g, epsilon=eps)).bounds(s.full).solution, expected)
        self.assertEqual(parse(self.g.public()), self.g)

    def test_impossible_and_mixed(self):
        none = Space(replace(self.g, edges=self.g.edges[:2]))
        self.assertEqual(none.bounds(none.full), (INF, INF, "NO_PLAN"))
        proof = issue(none, "NO_PLAN", ())
        self.assertEqual(check(none.graph, proof, ()).status, "VERIFIED")
        self.assertIn('"infinity":true', dumps(proof))
        mixed = Space(replace(self.g, edges=self.g.edges[2:4]))
        self.assertEqual(mixed.bounds(mixed.full), (5, INF, None))
        self.assertEqual(mixed.witness("NO_PLAN", mixed.full)["reason"], "FALSE_NO_PLAN")
        self.assertRaises(InvalidInput, issue, mixed, "NO_PLAN", ())

    def test_ties(self):
        self.raw["edges"][4][3] = 2
        self.raw["edges"][5][3] = 3
        s = Space(parse(self.raw))
        self.assertEqual(s.bounds(s.full), (5, 5, ("c1", "c2")))
        self.assertEqual(Oracle(s.graph).valid["11"], {("c1", "c2"), ("b1", "b2")})
        self.assertEqual(self.s.propose((500000, 500000)).margin, 0)

    def test_zero_facts_and_parallel_paths(self):
        g = parse(
            self.raw | {"edges": [["b", "s", "t", 1, []], ["a", "s", "t", 1, []]], "facts": []}
        )
        s = Space(g)
        self.assertEqual(s.worlds, ("",))
        self.assertEqual(s.propose(()).answer, ("a",))
        self.assertEqual(s.propose(()).margin, INF)
        self.assertEqual(check(g, issue(s, ("b",), ()), ()).status, "VERIFIED")

    def test_constraints(self):
        s = Space(parse(self.raw | {"cnf": [["v", "-b"], ["-v", "b"]]}))
        self.assertEqual(s.worlds, ("00", "11"))
        self.assertEqual(s.bounds(s.ones[0]).solution, ("b1", "b2"))
        for p in itertools.product((0, 10, 500000, GRID), repeat=2):
            self.assertEqual(s.propose(p).margin, Oracle(s.graph).proposal(p).margin)

    def test_invalid(self):
        for patch in (
            {"cnf": [[]]},
            {"cnf": [["v"], ["-v"]]},
            {"cnf": [["bad"]]},
            {"edges": [["e", "t", "s", 1, []], *self.raw["edges"]]},
            {"edges": self.raw["edges"] * 2},
            {"edges": [["x", "s", "t", True, []]]},
            {"facts": [{"id": "bad", "price": 0}]},
            {"epsilon": 0.1},
            {"budget": -1},
            {"edges": [["e", "s", "t", 1, ["--b"]]]},
            {"schema": "v0"},
            {"true": "00"},
        ):
            with self.subTest(patch=patch):
                self.assertRaises(InvalidInput, parse, self.raw | patch)
        self.assertRaises(InvalidInput, loads, '{"a":0,"a":1}')
        self.assertRaises(InvalidInput, loads, '{"a":NaN}')
        self.assertRaises(InvalidInput, self.s.bounds, 0)
        self.assertRaises(InvalidInput, self.s.accepting, ("a1", "b2"))
        self.assertRaises(InvalidInput, self.s.propose, (0, GRID + 1))

    def test_grid(self):
        self.assertEqual(quantize(0.0000005), 1)
        self.assertEqual(quantize(-1), 0)
        self.assertEqual(quantize(2), GRID)
        for v in (INF, -INF, float("nan"), True):
            self.assertRaises(InvalidInput, quantize, v)

    def test_tampering_exact(self):
        obs = (Observation(1, "b", 1, 1, "exact", "exact"),)
        proof = issue(self.s, ("b1", "b2"), obs)
        self.assertEqual(check(self.g, proof, obs).status, "VERIFIED")
        for patch in (
            {"worlds": ["01"]},
            {"count": True},
            {"credits": 4},
            {"upper": 7},
            {"decision": {"kind": "PATH", "path": ["a1"]}},
            {"observations": []},
            {"unknown": 0},
            {"decision": {"kind": "NO_PLAN"}},
        ):
            self.assertEqual(check(self.g, proof | patch, obs).status, "REJECTED")
        for col, edit in ((3, 4), (4, ["-b"])):
            raw = copy.deepcopy(self.raw)
            raw["edges"][2][col] = edit
            self.assertEqual(check(parse(raw), proof, obs).status, "REJECTED")
        self.assertEqual(check(self.g, proof, ()).status, "REJECTED")
        self.assertRaises(InvalidInput, issue, self.s, ("d1", "d2"), obs)
        self.assertRaises(InvalidInput, issue, self.s, ("b1", "b2"), obs + obs)

    def test_noisy(self):
        ps = (500000, 900000)
        prop = self.s.propose(ps)
        self.assertEqual(prop.scores, (400000, 0, 400000, 0))
        self.assertEqual(prop.margin, 400000)
        self.assertEqual(prop.witness["literal"], "b")
        self.assertEqual(self.s.witness(("c1", "c2"), self.s.full)["excess"], 3)
        rule = Rule("decision", 390000, "a" * 64)
        proof = issue(self.s, prop.answer, (), ps, rule)
        self.assertEqual(check(self.g, proof, (), ps, rule).status, "VERIFIED")
        self.assertEqual(check(self.g, proof | {"score": 1}, (), ps, rule).status, "REJECTED")
        for q in (400000, INF):
            changed = replace(rule, threshold=q)
            self.assertRaises(InvalidInput, issue, self.s, prop.answer, (), ps, changed)
            self.assertEqual(check(self.g, proof, (), ps, changed).status, "REJECTED")
        self.assertEqual(
            check(self.g, proof, (), ps, replace(rule, calibration="b" * 64)).status, "REJECTED"
        )

    def test_unverified_limit(self):
        bigger = self.raw | {
            "facts": self.raw["facts"] + [{"id": f"x{i}", "price": 1} for i in range(7)]
        }
        self.assertEqual(check(parse(bigger), {}, ()).status, "UNVERIFIED")
        self.assertRaises(SolverLimit, parse, bigger | {"facts": bigger["facts"] * 2})

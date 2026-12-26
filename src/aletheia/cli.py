"""Command line for local, side-effect-free studies."""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from pathlib import Path

from .certificate import issue
from .checker import check
from .exact import run_exact
from .generator import PROFILES
from .policies import Selector
from .records import Rule
from .schema import Row, SolverLimit, decision, dumps, integer, parse, read
from .solver import Space


def demo(args: argparse.Namespace) -> None:
    if args.fixture == "overlap":
        from .audit import overlap

        if args.track != "exact" or args.epsilon != 0:
            raise ValueError("overlap demo uses exact feedback and epsilon zero")
        print(dumps(overlap()))
        return
    if args.fixture == "lookahead":
        if args.track != "exact" or args.epsilon:
            raise ValueError("lookahead demo uses exact feedback and epsilon zero")
        graph = parse(read(Path("benchmarks/lookahead.json")))
        s = Space(graph)
        for name in ("entropy", "voi", "voi2", "optimal"):
            selector = Selector(s)
            costs = []
            for w in s.worlds:
                query = dict(zip(graph.facts, map(int, w), strict=True)).__getitem__
                result = run_exact(selector, name, query)
                assert (
                    result.proof and check(graph, result.proof, result.history).status == "VERIFIED"
                )
                costs.append(result.cost)
            print(
                dumps(
                    {
                        "policy": name,
                        "first": result.history[0].fact,
                        "by_world": costs,
                        "mean_price": sum(costs) / len(costs),
                    }
                )
            )
        return
    graph = parse(read(Path("benchmarks/export.json")))
    graph = replace(graph, epsilon=integer(args.epsilon))
    s = Space(graph)
    lo, hi, y = s.bounds(s.full)
    print(
        dumps(
            {
                "worlds": s.worlds,
                "costs": [c for c, _ in s.best],
                "lower": lo,
                "upper": hi,
                "shared": decision(y) if y else None,
                "epsilon": graph.epsilon,
            }
        )
    )
    if args.track == "exact":
        selector = Selector(s)
        dp = selector.program()
        print(
            dumps(
                {
                    "optimal_expected": dp.value(s.full),
                    "optimal_first": [graph.facts[j] for j in dp.optimal(s.full)],
                }
            )
        )
        for bit in (0, 1):
            hidden = {"v": 0, "b": bit}
            result = run_exact(selector, "optimal", hidden.__getitem__)
            assert result.proof is not None
            print(
                dumps(
                    {
                        "trace": result.trace,
                        "proof": result.proof,
                        "check": check(graph, result.proof, result.history).status,
                    }
                )
            )
            if y:
                break
    else:
        initial = (500000, 900000)
        p = s.propose(initial)
        for q in (400000, 390000):
            rule = Rule("decision", q, "0" * 64)
            row: Row = {
                "illustrative_q": q,
                "margin": p.margin,
                "witness": p.witness,
                "scores": p.scores,
                "stop": p.margin > q,
                "candidate": decision(p.answer),
            }
            if p.margin > q:
                proof = issue(s, p.answer, (), initial, rule)
                row.update({"proof": proof, "check": check(graph, proof, (), initial, rule).status})
            print(dumps(row))


def audit_command(args: argparse.Namespace) -> None:
    from .audit import suite
    from .generator import config

    print(dumps(suite(config(args.profile))))


def run_command(args: argparse.Namespace) -> None:
    from .runner import run

    print(
        dumps(run(args.profile, args.backend, args.out, args.model, args.tokenizer, args.revision))
    )


def verify_command(args: argparse.Namespace) -> None:
    from .verification import verify

    print(dumps(verify(args.run)))


def report_command(args: argparse.Namespace) -> None:
    from .reporting import report

    print(dumps(report(args.run, args.out)))


def replay_command(args: argparse.Namespace) -> None:
    from .replay import replay_case, show

    case = replay_case(args.run, args.case, args.system, args.method)
    print(dumps(case) if args.json else show(case))


def main() -> int:
    parser = argparse.ArgumentParser(prog="aletheia", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("demo", help="work through a public hand case")
    p.add_argument("--fixture", choices=["export", "overlap", "lookahead"], default="export")
    p.add_argument("--track", choices=["exact", "noisy"], default="exact")
    p.add_argument("--epsilon", type=int, default=0)
    p.set_defaults(func=demo)
    p = commands.add_parser(
        "audit", help="compare independent bounded solvers and run grouped probes"
    )
    p.add_argument("--profile", choices=PROFILES, default="smoke")
    p.set_defaults(func=audit_command)
    p = commands.add_parser("run", help="write a new immutable local experiment")
    p.add_argument("--profile", choices=PROFILES, required=True)
    p.add_argument("--backend", choices=["simulated", "local", "encoder", "causal"], required=True)
    p.add_argument("--out", type=Path, required=True, help="new run directory")
    p.add_argument("--model", type=Path, help="optional offline model directory")
    p.add_argument("--tokenizer", type=Path, help="optional offline tokenizer directory")
    p.add_argument("--revision", help="public revision identifier for an offline artifact")
    p.set_defaults(func=run_command)
    p = commands.add_parser("verify", help="rebuild evidence without external packages")
    p.add_argument("--run", type=Path, required=True)
    p.set_defaults(func=verify_command)
    p = commands.add_parser("report", help="write Markdown, SVG and CSV from a sealed run")
    p.add_argument("--run", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True, help="new report directory")
    p.set_defaults(func=report_command)
    p = commands.add_parser("replay", help="check and display one noisy episode")
    p.add_argument("--run", type=Path, required=True)
    p.add_argument("--case", required=True, help="case key or loss, bad, paid_success")
    p.add_argument("--system", default="11/base/pair", help="seed/scenario/selector")
    p.add_argument("--method", choices=["decision", "world", "confidence"], default="decision")
    p.add_argument(
        "--json", action="store_true", help="also include workflow, texts and full certificate"
    )
    p.set_defaults(func=replay_command)
    args = parser.parse_args()
    try:
        args.func(args)
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        SolverLimit,
        ImportError,
        RuntimeError,
    ) as exc:
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    return 0

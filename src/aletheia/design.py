"""Frozen factorial design and accounting conventions shared by runner and verifier."""

from __future__ import annotations

from dataclasses import dataclass, replace

from .acquisition import ADDITIONAL, VALUE
from .calibration import METHODS, Method
from .generator import Case
from .policies import EXACT, NOISY
from .schema import Row, Workflow, digest, require


def modify(g: Workflow, scenario: str) -> Workflow:
    if scenario == "unit":
        return replace(g, prices=(1,) * len(g.facts), budget=len(g.facts))
    if scenario in ("epsilon1", "epsilon3"):
        return replace(g, epsilon=int(scenario[-1]))
    require(scenario in ("base", "bigram", "mesh"), "unknown scenario")
    return g


@dataclass(frozen=True, slots=True)
class System:
    seed: int
    scenario: str
    policy: str

    @property
    def key(self) -> str:
        return f"{self.seed}/{self.scenario}/{self.policy}"

    @property
    def paid(self) -> str:
        return "bigram" if self.scenario == "bigram" else "paid"

    @property
    def methods(self) -> tuple[Method, ...]:
        if self.scenario == "base" and self.policy in ("pair", "entropy"):
            return METHODS
        return ("decision",)

    def includes(self, c: Case) -> bool:
        return c.split in ("calibration", "test") or (
            self.scenario == "base"
            and self.policy in ("pair", "entropy", "cheap", "read_all", *ADDITIONAL)
            and c.split not in ("train", "validation")
        )

    def fingerprint(self, meta: Row, models: Row) -> Row:
        cfg = meta["config"]
        return {
            "policy": self.policy,
            "scenario": self.scenario,
            "seed": self.seed,
            "backend": meta["backend"],
            "model": digest(models[str(self.seed)]),
            "source": meta["source_digest"],
            "data": meta["partition_hashes"],
            "profile": digest(cfg),
            "risk": cfg["alpha"],
            "price_budget": "sum-once",
            "proposal": "minimax.v1",
            "score": "half-up-1e6.max-minus-min.v1",
            "paid": self.paid,
            "weight_lambda": cfg["lambda"],
            "rule": "first-strict-eligible.v1",
        }


def systems(meta: Row) -> tuple[System, ...]:
    cfg = meta["config"]
    policies = NOISY + ADDITIONAL if cfg.get("design") == 2 else NOISY
    settings = [System(seed, "base", p) for seed in cfg["model_seeds"] for p in policies]
    variants = list(cfg["sensitivity"])
    if meta["backend"] == "local":
        variants.append("bigram")
    for scenario in variants:
        for p in ("pair", "entropy", "read_all") if scenario == "bigram" else ("pair", "entropy"):
            settings.append(System(cfg["model_seeds"][0], scenario, p))
    return tuple(settings)


def exact_grid(cfg: Row) -> list[tuple[int, str, tuple[str, ...]]]:
    primary = cfg["model_seeds"][0]
    policies = EXACT + VALUE if cfg.get("design") == 2 else EXACT
    result: list[tuple[int, str, tuple[str, ...]]] = [
        (primary, v, policies) for v in ["base", *cfg["sensitivity"]]
    ]
    result.extend((seed, "base", ("random", "mlp")) for seed in cfg["model_seeds"][1:])
    return result


def charges(
    graph: Workflow, reader_data: Row, selected: list[str], reader: str, batch: bool
) -> Row:
    prices = dict(zip(graph.facts, graph.prices, strict=True))
    paid_calls = int(bool(selected)) if batch else len(selected)
    lengths = reader_data["lengths"]
    tokens = (
        None
        if lengths is None
        else sum(lengths["cheap"]) + sum(lengths[reader][graph.facts.index(k)] for k in selected)
    )
    return {
        "price": sum(prices[f] for f in selected),
        "reads": len(selected),
        "cheap_items": len(graph.facts),
        "cheap_calls": int(bool(graph.facts)),
        "paid_calls": paid_calls,
        "calls": paid_calls + int(bool(graph.facts)),
        "tokens": tokens,
    }

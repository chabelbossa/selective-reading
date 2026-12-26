"""Deterministic evaluator-side generation. Render only after allocating whole groups."""

from __future__ import annotations

import random
import re
from collections import Counter
from dataclasses import dataclass, replace
from pathlib import Path

from .language import NAMES, TERMS, assignments, audit_language, compose
from .reference import Oracle
from .schema import InvalidInput, Row, Workflow, digest, parse, read, require

FAMILIES = ("large", "novel", "dense", "concentrated", "correlated")
PROFILES = (
    "smoke",
    "pilot",
    "hard-smoke",
    "hard-pilot",
    "bridge-smoke",
    "bridge-pilot",
    "familiar-smoke",
    "familiar-pilot",
)


def rng(root: int, role: str, *parts: object) -> random.Random:
    return random.Random(int(digest([root, role, *parts]), 16))


def config(profile: str) -> Row:
    require(profile in PROFILES, "unknown profile")
    return dict(read(Path("experiments") / f"{profile}.json"))


def words(text: str) -> list[str]:
    return re.findall("[a-z]+", text.lower())


@dataclass(frozen=True, slots=True)
class Case:
    group: str
    split: str
    variant: str
    trial: int
    graph: Workflow
    truth: str
    texts: tuple[str, ...]
    templates: tuple[str, ...]
    edge_map: tuple[tuple[str, str], ...] = ()

    @property
    def key(self) -> str:
        return digest([self.group, self.variant])[:24]

    def row(self) -> Row:
        return {
            "key": self.key,
            "parent": self.group,
            "lineage": digest(["parent", self.group, self.trial]),
            "split": self.split,
            "variant": self.variant,
            "trial": self.trial,
            "workflow": self.graph.public(),
            "truth": self.truth,
            "texts": self.texts,
            "templates": self.templates,
            "edge_map": self.edge_map,
        }


def signature(g: Workflow) -> str:
    """Color refinement on signed incidence, including public costs.

    Isomorphisms preserve every round. Equal color histograms are rejected
    even if non-isomorphic graphs collide. This intentionally over-groups.
    """
    colors: dict[str, str] = {}
    links: dict[str, list[tuple[str, str]]] = {}

    def vertex(k: str, label: str) -> None:
        colors[k] = label
        links[k] = []

    def connect(x: str, name: str, y: str) -> None:
        links[x].append((name, y))
        links[y].append(("reverse" + name, x))

    for n in g.nodes:
        vertex("n" + n, "source" if n == g.source else "goal" if n == g.goal else "node")
    for f, p in zip(g.facts, g.prices, strict=True):
        vertex("f" + f, f"price{p}")

    def signed(v: str, xs: tuple[str, ...]) -> None:
        for x in xs:
            connect(v, "negative" if x.startswith("-") else "positive", "f" + x.removeprefix("-"))

    for e in g.edges:
        v = "e" + e.id
        vertex(v, f"cost{e.cost}")
        connect("n" + e.src, "tail", v)
        connect(v, "head", "n" + e.dst)
        signed(v, e.guard)
    for i, c in enumerate(g.cnf):
        vertex(f"c{i}", "clause")
        signed(f"c{i}", c)
    for _ in range(4):
        colors = {
            v: digest([color, sorted((t, colors[k]) for t, k in links[v])])
            for v, color in colors.items()
        }
    return digest([sorted(colors.values()), g.budget, g.epsilon])


def mesh(root: int, trial: int) -> Workflow:
    """Three fully connected interior layers. No label- or outcome-based filtering."""
    r = rng(root, "structure", "mesh", trial)
    display = rng(root, "display", "mesh", trial)
    facts = display.sample(NAMES, 6)
    nodes = display.sample([f"n{i:03}" for i in range(200)], 11)
    levels = [nodes[:1], nodes[1:4], nodes[4:7], nodes[7:10], nodes[10:]]
    ids = display.sample([f"e{i:03}" for i in range(300)], 24)

    def guards(size: int) -> list[str]:
        return [r.choice(["", "-"]) + f for f in r.sample(facts, size)]

    edges = []
    for prev, nxt in zip(levels[:-1], levels[1:], strict=True):
        for u in prev:
            for v in nxt:
                tags = guards(r.choice([0, 1, 1, 1, 2]))
                edges.append([ids.pop(), u, v, r.choice([1, 1, 2, 3]), tags])
    return parse(
        {
            "schema": "workflow.v1",
            "source": nodes[0],
            "goal": nodes[-1],
            "nodes": display.sample(nodes, len(nodes)),
            "facts": [{"id": f, "price": r.randint(1, 3)} for f in facts],
            "cnf": [guards(2) for _ in range(r.randint(1, 3))],
            "epsilon": 0,
            "edges": display.sample(edges, len(edges)),
        }
    )


def generate_graph(root: int, family: str, trial: int) -> Workflow:
    if family == "mesh":
        return mesh(root, trial)
    r = rng(root, "structure", family, trial)
    names = rng(root, "display", family, trial)
    d = r.randint(3, 6)
    n = r.randint(13, 16) if family == "large" else r.randint(6, 12)
    width = r.randint(3, min(n - 2, 5))
    facts = names.sample(NAMES, d)
    nodes = names.sample([f"n{i:03}" for i in range(200)], n)
    s, t = nodes[0], nodes[-1]
    chains = [[x] for x in nodes[1 : 1 + width]]
    for u in nodes[1 + width : -1]:
        r.choice(chains).append(u)

    def sign(f: str) -> str:
        return r.choice(["", "-"]) + f

    def flip(x: str) -> str:
        return x[1:] if x.startswith("-") else "-" + x

    guards: list[list[list[str]]] = []
    shared = sign(r.choice(facts))
    for a, chain in enumerate(chains[:-1]):
        guard = [[] for _ in range(len(chain) + 1)]  # type: list[list[str]]
        count = r.choices([0, 1, 2, 3], [1, 5, 3, 1])[0]
        if family == "dense":
            count = r.randint(2, d)
        chosen = [sign(f) for f in r.sample(facts, count)]
        if a == 0:
            chosen = [shared, *[x for x in chosen if x.strip("-") != shared.strip("-")]]
        elif a == 1 and r.random() < 0.65:
            chosen = [flip(shared), *[x for x in chosen if x.strip("-") != shared.strip("-")]]
        for lit in chosen:
            r.choice(guard).append(lit)
        if a == 0 and r.random() < 0.28:
            other = next(i for i, ls in enumerate(guard) if shared in ls)
            guard[(other + 1) % len(guard)].append(flip(shared))
        guards.append(guard)
    # This isolated route is dominated by its parent whenever it is available.
    guards.append([[x for xs in guards[1] for x in xs]] + [[] for _ in chains[-1]])
    rows: list[list[object]] = []
    for a, chain in enumerate(chains):
        for src, dst, ls in zip([s, *chain], [*chain, t], guards[a], strict=True):
            cost = r.randint(1, 5) if family != "concentrated" else r.choice([1, 1, 1, 1, 15])
            if a == width - 1:
                cost = 100
            rows.append([src, dst, cost, ls])
    if r.random() < 0.4:
        # The edge only goes to a later parallel chain, preserving acyclicity.
        a, b = sorted(r.sample(range(width - 1), 2))
        rows.append(
            [r.choice(chains[a]), r.choice(chains[b]), r.randint(1, 4), [sign(r.choice(facts))]]
        )
    edge_ids = names.sample([f"e{i:03}" for i in range(300)], len(rows))
    edges = [[eid, *row] for eid, row in zip(edge_ids, rows, strict=True)]
    cnf = []
    for _ in range(d + 1 if family == "dense" else r.choice([0, 0, 1, 1, 2])):
        a1, a2 = r.sample(facts, 2)
        cnf.append([sign(a1), sign(a2)])
    prices = [{"id": f, "price": r.randint(1, 3)} for f in facts]
    for seq in (nodes, edges, prices, cnf):
        names.shuffle(seq)
    return parse(
        {
            "schema": "workflow.v1",
            "source": s,
            "goal": t,
            "nodes": nodes,
            "facts": prices,
            "cnf": cnf,
            "epsilon": 0,
            "edges": edges,
        }
    )


def render(
    root: int, group: str, facts: tuple[str, ...], truth: str, style: str
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    notices = []
    kinds = []
    for j, (name, b) in enumerate(zip(facts, truth, strict=True)):
        r = rng(root, "notice", group, j)
        term = r.choice(TERMS)
        target = f"{name} {term}"
        yes, no = ("enabled", "disabled") if b == "1" else ("disabled", "enabled")
        distractor = f"The {r.choice(TERMS)} preview is {r.choice(['enabled', 'disabled'])}."
        templates = {
            "direct": f"The {target} is {yes}.",
            "negation": f"The {target} is not {no}.",
            "revision": f"The {target} was {no}. It is now {yes}.",
            "override": f"For {target}, current status {yes} replaces {no}.",
            "exception": f"All accounts are {no} except {target}, which is {yes}.",
            "precedence": f"Final status for {target} is {yes}. Ignore the draft marked {no}.",
            "reversal": f"Do not use {no} for {target}. Use {yes}.",
        }
        kind = r.choice(list(templates))
        text = templates[kind]
        if style == "novel":
            kind = "novel"
            text = f"{target} remains {'operative' if b == '1' else 'inoperative'} until further notice."
        if style == "change":
            kind = r.choice(["revision", "override", "exception", "precedence", "reversal"])
            text = templates[kind]
        if r.random() < 0.72:
            sep = r.choice([" ", "\n"])
            text = sep.join([text, distractor] if r.random() < 0.5 else [distractor, text])
        notices.append(text)
        kinds.append(kind)
    return tuple(notices), tuple(kinds)


def renamed(case: Case, root: int) -> Case:
    g = case.graph
    r = rng(root, "rename", case.group)
    names = r.sample([f for f in NAMES if f not in g.facts], len(g.facts))
    trans = dict(zip(g.facts, names, strict=True))
    ids = r.sample([f"z{i:03}" for i in range(200)], len(g.edges))
    mapping = {e.id: eid for e, eid in zip(g.edges, ids, strict=True)}

    def rename(xs: tuple[str, ...]) -> tuple[str, ...]:
        return tuple(("-" if x.startswith("-") else "") + trans[x.strip("-")] for x in xs)

    order = list(range(len(names)))
    r.shuffle(order)
    edges = tuple(
        sorted(
            (replace(e, id=mapping[e.id], guard=rename(e.guard)) for e in g.edges),
            key=lambda e: e.id,
        )
    )
    new = replace(
        g,
        edges=edges,
        cnf=tuple(map(rename, g.cnf)),
        facts=tuple(names[i] for i in order),
        prices=tuple(g.prices[i] for i in order),
    )
    return replace(
        case,
        variant="renamed",
        graph=new,
        truth="".join(case.truth[i] for i in order),
        texts=tuple(case.texts[i].replace(g.facts[i], names[i]) for i in order),
        templates=tuple(case.templates[i] for i in order),
        edge_map=tuple(mapping.items()),
    )


def build(config: Row, backend: str) -> tuple[list[Case], Row]:
    if config.get("design") == 2:
        require(
            config.get("language") in ("hard", "bridge", "familiar")
            and config["profile"] in PROFILES
            and config["profile"].split("-")[0] == config["language"],
            "unknown redesign language",
        )
    root = config["root"]
    seen: set[str] = set()
    rejects: Counter[str] = Counter()
    trials: Counter[str] = Counter()

    def allocate(family: str) -> tuple[str, int, Workflow]:
        while True:
            trial = trials[family]
            trials[family] += 1
            if trial > 100000:
                raise RuntimeError("generation exhausted")
            try:
                graph = generate_graph(root, family, trial)
            except InvalidInput as exc:
                if str(exc) != "empty public universe":
                    raise
                rejects["empty"] += 1
                continue
            group = signature(graph)
            if group in seen:
                rejects["duplicate"] += 1
                continue
            seen.add(group)
            return group, trial, graph

    splits: dict[str, list[tuple[str, int, Workflow]]] = {}
    for label in ("train", "validation"):
        splits[label] = [allocate("base") for _ in range(config[label])]
    pool = [allocate("base") for _ in range(config["calibration"] + config["test"])]
    rng(root, "partition").shuffle(pool)
    splits["calibration"] = pool[: config["calibration"]]
    splits["test"] = pool[config["calibration"] :]
    families = (*FAMILIES, "mesh") if config.get("design") == 2 else FAMILIES
    for label in families:
        if label != "correlated" or backend == "simulated":
            splits[label] = [allocate(label) for _ in range(config["stress_per_type"])]
    result: list[Case] = []

    def make(label: str, group: str, trial: int, g: Workflow) -> Case:
        truth = rng(root, "assignment", group).choice(g.worlds())
        texts, kinds = render(root, group, g.facts, truth, label)
        return Case(group, label, "base", trial, g, truth, texts, kinds)

    for label, items in splits.items():
        result.extend(make(label, *item) for item in items)
    for label in ("change", "invariant"):
        accepted = 0
        while accepted < config["pairs_per_type"]:
            case = make(label, *allocate(label))
            if label == "change":
                ref = Oracle(case.graph)
                flips = [
                    w
                    for w in ref.worlds
                    if sum(a != b for a, b in zip(w, case.truth, strict=True)) == 1
                    and ref.valid[w].isdisjoint(ref.valid[case.truth])
                ]
                if not flips:
                    rejects["no_disjoint_one_bit_flip"] += 1
                    continue
                truth = rng(root, "intervention", case.group).choice(flips)
                texts, _ = render(root, case.group, case.graph.facts, truth, label)
                twin = replace(case, variant="flipped", truth=truth, texts=texts)
            else:
                twin = renamed(case, root)
            result.extend([case, twin])
            accepted += 1
    stats: Row = {}
    if config.get("language") in ("hard", "familiar"):
        result = rerender(result, config)
        stats["wording"] = audit_language(result, config["language"] == "familiar")
    audit_pairs(result)
    return result, {
        **stats,
        "trials": dict(trials),
        "rejections": dict(rejects),
        "counts": dict(Counter(c.split for c in result)),
        "groups": len({c.group for c in result}),
    }


def rerender(cases: list[Case], cfg: Row) -> list[Case]:
    """Assign language after final parent selection, then reconstruct paired siblings."""
    layouts = assignments(cases, cfg)
    out: list[Case] = []
    for c in cases:
        if c.variant == "renamed":
            require(out[-1].group == c.group, "renaming without a parent")
            out.append(renamed(out[-1], cfg["root"]))
            continue
        notices = [
            compose(frame, cfg["root"], c.group, j, c.split, c.graph.facts[j], c.truth[j])
            for j, frame in enumerate(layouts[c.group])
        ]
        out.append(
            replace(c, texts=tuple(t for t, _ in notices), templates=tuple(k for _, k in notices))
        )
    return out


def audit_pairs(cases: list[Case]) -> None:
    parents: dict[str, Case] = {}
    paired = set()
    for c in cases:
        if c.variant == "base":
            require(c.group not in parents, "duplicate group or split leakage")
            parents[c.group] = c
            continue
        a = parents[c.group]
        require(a.split == c.split and c.group not in paired, "split crossing or repeated sibling")
        paired.add(c.group)
        first = Oracle(a.graph).valid[a.truth]
        second = Oracle(c.graph).valid[c.truth]
        if c.split == "change":
            require(first.isdisjoint(second) and a.graph == c.graph, "decision did not change")
            require(
                all(
                    Counter(words(u)) == Counter(words(v)) and len(u) == len(v)
                    for u, v in zip(a.texts, c.texts, strict=True)
                ),
                "pair wording mismatch",
            )
        else:
            mapping = dict(c.edge_map)
            require(
                c.split == "invariant"
                and {tuple(mapping[k] for k in y) if isinstance(y, tuple) else y for y in first}
                == second,
                "answer set changed under renaming",
            )
            require(signature(c.graph) == c.group, "isomorphic group mismatch")
    require(
        paired == {k for k, c in parents.items() if c.split in ("change", "invariant")},
        "missing pair",
    )

"""Evaluator-side source precedence language. No IDs, padding or truth-dependent layouts."""

from __future__ import annotations

import random
import re
from collections import Counter
from dataclasses import dataclass
from itertools import combinations, permutations, product
from typing import TYPE_CHECKING

from .schema import Row, digest, require

if TYPE_CHECKING:
    from .generator import Case

TERMS = ("version", "account", "format", "access", "export", "profile", "archive", "workspace")
NAMES = (
    "jade",
    "ochre",
    "indigo",
    "teal",
    "silver",
    "plum",
    "amber",
    "lime",
    "coral",
    "blue",
    "navy",
    "snow",
    "olive",
    "rose",
    "mint",
    "cyan",
)


SOURCES = ("card", "memo", "letter", "log", "file", "form", "list", "note")
ORDINARY = (("disabled", "enabled"), ("blocked", "allowed"))
LEXICAL = (("forbidden", "permitted"), ("denied", "granted"))
CUES = ("outdated", "current")

# The two sources are distinct. Every rule identifies {a} as authoritative,
# regardless of mention order. Reports use an independent permutation.
RULES = {
    "fit": (
        "For the {item}, trust the {a} over the {b}",
        "The {b} yields to the {a} for the {item}",
        "Use the {a}, ignoring the {b}, for the {item}",
        "On the {item}, the {a} overrides the {b}",
        "For the {item}, discard the {b} and follow the {a}",
        "Read the {b} only if the {a} is missing for the {item}",
    ),
    "validation": (
        "On the {item}, the {a} outranks the {b}",
        "The {b} ranks below the {a} for the {item}",
        "For the {item}, rely on the {a} instead of the {b}",
        "Ignore the {b} in favor of the {a} for the {item}",
        "The {item} takes its status from the {a}, never the {b}",
    ),
    "pool": (
        "For the {item}, the {a} takes precedence over the {b}",
        "Between the {b} and the {a}, choose the latter for the {item}",
        "Between the {a} and the {b}, choose the former for the {item}",
        "The {b} defers to the {a} on the {item}",
        "If the {b} and the {a} differ, the {a} decides the {item}",
        "Let the {a} settle any dispute with the {b} over the {item}",
        "The {item} follows the {a} even when the {b} disagrees",
        "Give the {b} lower priority than the {a} for the {item}",
        "The {a} has final say over the {b} on the {item}",
        "A claim in the {b} cannot overrule the {a} for the {item}",
        "Prefer the {a} to the {b} when checking the {item}",
        "Whatever the {b} says, the {a} governs the {item}",
    ),
    "lexical": (
        "The {a} supersedes the {b} regarding the {item}",
        "Should the {b} contradict the {a}, the {a} determines the {item}",
        "In a dispute about the {item}, the {a} defeats the {b}",
        "Set aside the {b} and consult the {a} about the {item}",
    ),
}

REPORTS = {
    "fit": (
        "The {s} says it is {p}",
        "The {s} marks it as {p}",
        "According to the {s}, it is {p}",
        "The {s} reports it as {p}",
        "The {s} calls it {p}",
        "The {s} lists it as {p}",
        "In the {s} it appears as {p}",
        "The {s} states it is {p}",
    ),
    "validation": (
        "The {s} has it down as {p}",
        "It is {p} per the {s}",
        "The {s} describes it as {p}",
        "The {s} labels it {p}",
        "On the {s} it shows as {p}",
        "The {s} gives its status as {p}",
        "The entry in the {s} is {p}",
    ),
    "pool": (
        "The {s} puts it down as {p}",
        "It reads {p} in the {s}",
        "It is shown as {p} in the {s}",
        "The {s} carries the label {p}",
        "The {s} indicates it is {p}",
        "The {s} identifies it as {p}",
        "The {s} shows a status of {p}",
        "Its status in the {s} is {p}",
        "The {s} records it as {p}",
        "The {s} classifies it as {p}",
        "It is marked {p} on the {s}",
        "The {s} puts its status at {p}",
        "The wording in the {s} is {p}",
    ),
    "lexical": (
        "The {s} declares it {p}",
        "It stands as {p} in the {s}",
        "The {s} designates it as {p}",
        "The verdict in the {s} is {p}",
        "The {s} assigns it the status {p}",
        "The {s} characterizes it as {p}",
    ),
}


def bank(split: str) -> str:
    return {"train": "fit", "validation": "validation", "novel": "lexical"}.get(split, "pool")


@dataclass(frozen=True, slots=True)
class Layout:
    rule: str
    first: str
    second: str
    position: int


def catalog(name: str, smoke: bool) -> list[Layout]:
    layouts = [
        Layout(rule, a, b, pos)
        for rule, (a, b), pos in product(RULES[name], permutations(REPORTS[name], 2), range(3))
    ]
    # Reserve disjoint combinations for smoke. The root still randomizes their
    # assignment to notices. No dependence on partition labels within the pool.
    random.Random(int(digest(["language.v2", name]), 16)).shuffle(layouts)
    reserve = {"fit": 72, "validation": 36, "pool": 300, "lexical": 12}[name]
    return layouts[:reserve] if smoke else layouts[reserve:]


def assignments(cases: list[Case], cfg: Row) -> dict[str, list[Layout]]:
    result: dict[str, list[Layout]] = {}
    for label in RULES:
        source = catalog(label, cfg["profile"].endswith("-smoke"))
        rng = random.Random(int(digest([cfg["root"], "layout", label]), 16))
        rng.shuffle(source)
        parents = [c for c in cases if c.variant == "base" and bank(c.split) == label]
        # Correlated is simulation only. Appending it must not move common inputs.
        parents.sort(key=lambda c: (c.split == "correlated", c.group))
        if cfg["language"] == "familiar" and label == "pool":
            seen = [x for c in cases if c.split == "train" for x in result[c.group]]
            for c in parents:
                result[c.group] = rng.choices(seen, k=len(c.truth))
            continue
        for c in parents:
            require(len(source) >= len(c.truth), "layout inventory exhausted")
            result[c.group] = [source.pop() for _ in c.truth]
    return result


def compose(
    layout: Layout, root: int, group: str, j: int, split: str, fact: str, bit: str
) -> tuple[str, str]:
    rng = random.Random(int(digest([root, "brief", group, j]), 16))
    item = f"{fact} {rng.choice(TERMS)}"
    a, b = rng.sample(SOURCES, 2)
    sources = [a, b]
    rng.shuffle(sources)
    kind = rng.choices(["consensus", "marked", "binding"], weights=[35, 40, 25])[0]
    if split == "change":
        kind = rng.choice(("marked", "binding"))
    polarity = rng.choice(LEXICAL if split == "novel" else ORDINARY)
    sentences = []
    for source, frame in zip(sources, (layout.first, layout.second), strict=True):
        value = int(bit) ^ int(source == b and kind != "consensus")
        cue = f" ({CUES[int(source == a)]})" if kind == "marked" else ""
        sentences.append(frame.format(s=source, p=polarity[value] + cue))
    sentences.insert(layout.position, layout.rule.format(a=a, b=b, item=item))
    return ". ".join(sentences) + ".", kind


def masked(text: str) -> str:
    """Mask realized sentences, not renderer IDs. Only word order and fixed words survive."""
    slots = {
        word: label
        for label, vocab in (
            ("ENTITY", NAMES),
            ("TERM", TERMS),
            ("SOURCE", SOURCES),
            ("STATUS", [w for pair in ORDINARY + LEXICAL for w in pair]),
        )
        for word in vocab
    }
    return " ".join(slots.get(w, w) for w in re.findall("[a-z]+", text.lower()) if w not in CUES)


def audit_language(cases: list[Case], familiar: bool) -> Row:
    owners: dict[str, str] = {}
    parts: dict[str, set[str]] = {}
    counts: dict[str, Counter[str]] = {}
    raw: dict[str, set[str]] = {}
    shapes: dict[str, set[str]] = {}
    for c in cases:
        if c.variant != "base":
            continue
        name = bank(c.split)
        if familiar and name == "pool":
            name = "fit"
        for text, kind in zip(c.texts, c.templates, strict=True):
            shape = masked(text)
            if name != "fit" or not familiar or c.split == "train":
                require(shape not in owners, "masked layout reused across notices")
                owners[shape] = c.group
            else:
                require(shape in shapes["train"], "unseen layout in familiar control")
            sentences = [masked(x) for x in text.split(".") if x.strip()]
            require(len(sentences) == 3, "incomplete report")
            parts.setdefault(name, set()).update(sentences)
            raw.setdefault(c.split, set()).add(text)
            shapes.setdefault(c.split, set()).add(shape)
            counts.setdefault(c.split, Counter())[kind] += 1
    for left, right in combinations(parts, 2):
        require(parts[left].isdisjoint(parts[right]), "sentence family overlap")
    return {
        "types": {k: dict(v) for k, v in counts.items()},
        "sentences": {k: len(v) for k, v in parts.items()},
        "layouts": {k: len(v) for k, v in shapes.items()},
        "pairwise": {
            f"{a}/{b}": {"verbatim": len(raw[a] & raw[b]), "masked": len(shapes[a] & shapes[b])}
            for a, b in combinations(raw, 2)
        },
    }

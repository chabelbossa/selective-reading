"""Audit the saved benchmark using only raw strings, not the renderer.

The independent rules below are a post-design consistency check. No policy or
model can invoke this file. Run it on already verified local bundles.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from check_totals import check, lines, read

DOCUMENTS = set("memo card file list note letter form log".split())
NOUNS = set("account version format workspace access export archive profile".split())
POSITIVE = set("enabled allowed granted permitted".split())
NEGATIVE = set("disabled blocked denied forbidden".split())
POLARITY = POSITIVE | NEGATIVE
LEXICAL = set("permitted forbidden granted denied".split())
TIME = {"current", "outdated"}
# Which *mentioned* source should the reader trust? Match English cues in the
# saved directive. Do not depend on template names, renderer code or order.
FIRST = (
    "trust ",
    "ignoring ",
    " overrides ",
    " outranks ",
    "rely on ",
    "takes its status",
    "takes precedence",
    "the former",
    " settle ",
    " follows ",
    "final say",
    "prefer ",
    " supersedes ",
    " defeats ",
)
SECOND = (
    "yields to",
    "discard ",
    "only if",
    "ranks below",
    "in favor",
    "the latter",
    "defers to",
    " decides ",
    "lower priority",
    "cannot overrule",
    " governs ",
    " determines ",
    "set aside ",
)


def tokens(text):
    return re.findall("[a-z]+", text.lower())


def decode(text, fact):
    parts = [s.strip().lower() for s in text.split(".") if s.strip()]
    rules = [s for s in parts if fact in tokens(s)]
    check(len(parts) == 3 and len(rules) == 1, "missing or repeated target")
    rule = rules[0]
    nouns = set(tokens(rule)) & NOUNS
    check(len(nouns) == 1, "ambiguous item")
    sources = [w for w in tokens(rule) if w in DOCUMENTS]
    winner = [
        i for i, choices in enumerate((FIRST, SECOND)) for trigger in choices if trigger in rule
    ]
    check(
        len(winner) == 1 and len(set(sources)) == 2 and sources[0] != sources[1],
        "ambiguous directive",
    )
    authority = sources[winner[0]]
    reports = []
    for sentence in parts:
        if sentence == rule:
            continue
        seq = tokens(sentence)
        (doc,) = [w for w in seq if w in DOCUMENTS]
        (claim,) = [w for w in seq if w in POLARITY]
        marker = set(seq) & TIME
        check(
            not marker or marker == ({"current"} if doc == authority else {"outdated"}),
            "conflicting time markers",
        )
        reports.append((doc, claim, tuple(sorted(marker))))
    check(set(sources) == {r[0] for r in reports}, "different documents")
    check(bool(reports[0][2]) == bool(reports[1][2]), "partial time annotation")
    agree = reports[0][1] == reports[1][1]
    check(not (agree and reports[0][2]), "marked consensus")
    status = next(w for d, w, _ in reports if d == authority)
    tag = "consensus" if agree else "marked" if reports[0][2] else "binding"
    return str(int(status in POSITIVE)), tag, (fact, nouns.pop(), authority, reports)


def strip_slots(text, fact):
    # Stronger than replacing slots by types. Remove the slots entirely.
    omit = {fact} | DOCUMENTS | NOUNS | POLARITY | TIME
    return " ".join(w for w in tokens(text) if w not in omit)


def index(path):
    return {r["key"]: r for r in lines(path / "cases.jsonl")}


def skeleton(row):
    return {k: v for k, v in row.items() if k not in ("texts", "templates")}


def ngrams(texts, n):
    return {
        tuple(seq[i : i + n]) for t in texts for seq in [tokens(t)] for i in range(len(seq) - n + 1)
    }


def audit(root, stage, legacy_root):
    hard = root / f"hard-{stage}-local"
    familiar = root / f"familiar-{stage}-local"
    bridge = root / f"bridge-{stage}-local"
    sim = root / f"hard-{stage}-sim"
    legacy = index(legacy_root / "pilot-local")
    old = {
        r["parent"]
        for folder in ("pilot-sim", "smoke-sim")
        for r in index(legacy_root / folder).values()
    }
    dev = (
        {r["parent"] for r in index(root / "hard-smoke-sim").values()}
        if stage == "pilot"
        else set()
    )
    data, matched, original, synthetic = map(index, (hard, familiar, bridge, sim))
    parents = {r["parent"] for r in synthetic.values()}
    check(parents.isdisjoint(old | dev), "seen parent")
    check(data.keys() == matched.keys() == original.keys(), "unmatched parent inputs")
    check(
        data == {k: r for k, r in synthetic.items() if r["split"] != "correlated"},
        "cross-backend inputs",
    )
    encoder = root / f"hard-{stage}-encoder"
    if (encoder / "COMPLETE.json").exists():
        check(index(encoder) == data, "encoder inputs")
    for file in ("models.json", "exact.jsonl.gz"):
        check(
            read(hard / "index.json")[file] == read(familiar / "index.json")[file],
            "model or exact result changed",
        )
    check(
        read(hard / "index.json")["exact.jsonl.gz"]
        == read(bridge / "index.json")["exact.jsonl.gz"],
        "exact ledger changed",
    )
    texts = defaultdict(list)
    shapes = defaultdict(set)
    familiar_shapes = defaultdict(set)
    sentences = defaultdict(set)
    groups = defaultdict(set)
    counts = Counter()
    checks = 0
    for k, r in synthetic.items():
        split = r["split"]
        if k in data:
            check(
                skeleton(r) == skeleton(matched[k]) == skeleton(original[k]), "graph/world mismatch"
            )
            if split in ("train", "validation", "novel"):
                check(r == matched[k], "control changed shared inputs")
        else:
            check(split == "correlated", "missing common case")
        groups[split].add(r["parent"])
        for i, (text, b, kind, f) in enumerate(
            zip(r["texts"], r["truth"], r["templates"], r["workflow"]["facts"], strict=True)
        ):
            fact = f["id"]
            label, decoded, details = decode(text, fact)
            check(label == b and decoded == kind, "source precedence or cue mismatch")
            check(
                bool(set(tokens(text)) & LEXICAL) == (split == "novel"), "lexical stress spillover"
            )
            if k in data:
                alt = matched[k]["texts"][i]
                check(
                    decode(alt, fact) == (label, decoded, details),
                    "different facts or source bindings in familiar control",
                )
                familiar_shapes[split].add(strip_slots(alt, fact))
            checks += 1
            if r["variant"] != "base":
                continue
            texts[split].append(text)
            shape = strip_slots(text, fact)
            check(shape not in shapes[split], "repeated stripped notice in a split")
            shapes[split].add(shape)
            for part in text.split("."):
                if part.strip():
                    sentences[split].add(strip_slots(part, fact))
            if split == "test":
                counts[kind] += 1
    intersections = {}
    for a, b in combinations(texts, 2):
        check(groups[a].isdisjoint(groups[b]), "mixed parent")
        check(
            shapes[a].isdisjoint(shapes[b]) and set(texts[a]).isdisjoint(texts[b]), "shared wording"
        )
        shared = sentences[a] & sentences[b]
        if {a, b} & {"train", "validation", "novel"}:
            check(not shared, "sentence family leak")
        if {a, b} <= {"train", "validation", "calibration", "test"}:
            intersections[f"{a}/{b}"] = {
                "notices": 0,
                "stripped_notices": 0,
                "stripped_sentences": len(shared),
            }
    check(familiar_shapes["test"] <= familiar_shapes["train"], "unfamiliar control layout")
    legacy_texts = {x for r in legacy.values() if r["split"] == "train" for x in r["texts"]}
    legacy_shapes = {
        strip_slots(x, f["id"])
        for r in legacy.values()
        if r["split"] == "train"
        for x, f in zip(r["texts"], r["workflow"]["facts"], strict=True)
    }
    check(
        set(texts["test"]).isdisjoint(legacy_texts) and shapes["test"].isdisjoint(legacy_shapes),
        "legacy text overlap",
    )
    ngram_totals = {}
    for width in (1, 2, 3, 5, 8):
        train = ngrams(texts["train"], width)
        test = ngrams(texts["test"], width)
        ngram_totals[width] = {"test_types": len(test), "seen_in_train": len(train & test)}
    return {
        "profile": stage,
        "verified_new_groups": len(parents),
        "overlap_legacy_or_smoke": len(parents & (old | dev)),
        "legacy_train_test_raw_or_stripped_overlap": 0,
        "authority_and_truth_checked_including_twins": checks,
        "matched_case_rows": len(data),
        "same_fitted_models_hard_familiar": True,
        "encoder_cases_matched": (encoder / "COMPLETE.json").exists(),
        "test_notices": len(texts["test"]),
        "test_kinds": dict(counts),
        "test_word_ngrams": ngram_totals,
        "test_distinct_stripped_notices": len(shapes["test"]),
        "familiar_test_distinct_stripped_notices_all_seen": len(familiar_shapes["test"]),
        "intersections": intersections,
        "ordinary_test_sentences": len(sentences["test"]),
        "unique_parents_by_split": {k: len(v) for k, v in groups.items()},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("runs"))
    parser.add_argument("--legacy-root", type=Path, default=Path("runs"))
    parser.add_argument("--stage", choices=["pilot", "smoke"], default="pilot")
    args = parser.parse_args()
    print(json.dumps(audit(args.root, args.stage, args.legacy_root), indent=2, sort_keys=True))

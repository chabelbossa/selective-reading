"""Synthetic language split and intervention contracts."""

import re
from collections import Counter
from dataclasses import replace
from itertools import combinations

import pytest

from aletheia.generator import audit_pairs, build, config, words
from aletheia.language import (
    CUES,
    LEXICAL,
    ORDINARY,
    RULES,
    SOURCES,
    audit_language,
    bank,
    catalog,
    compose,
    masked,
)
from aletheia.schema import InvalidInput


def test_smoke_partitions_and_frozen_controls():
    hard, stats = build(config("hard-smoke"), "local")
    same, _ = build(config("hard-smoke"), "simulated")
    familiar, fstats = build(config("familiar-smoke"), "local")
    bridge, _ = build(config("bridge-smoke"), "local")
    old, _ = build(config("smoke"), "simulated")
    assert [c for c in same if c.split != "correlated"] == hard
    assert {c.group for c in hard}.isdisjoint(c.group for c in old)
    assert stats["wording"]["layouts"]["test"] == sum(
        len(c.truth) for c in hard if c.split == "test"
    )
    assert all(row == {"masked": 0, "verbatim": 0} for row in stats["wording"]["pairwise"].values())
    assert (
        fstats["wording"]["pairwise"]["train/test"]["masked"]
        == fstats["wording"]["layouts"]["test"]
    )
    for c, f, b in zip(hard, familiar, bridge, strict=True):
        assert c == replace(f, texts=c.texts) == replace(b, texts=c.texts, templates=c.templates)
        if c.split in ("train", "validation", "novel"):
            assert c == f
        else:
            assert c.texts != f.texts
        for x, y in zip(c.texts, f.texts, strict=True):
            assert re.findall(
                "enabled|disabled|blocked|allowed|denied|granted|permitted|forbidden", x
            ) == re.findall(
                "enabled|disabled|blocked|allowed|denied|granted|permitted|forbidden", y
            )
            assert set(words(x)) & set(SOURCES) == set(words(y)) & set(SOURCES)
        if c.split == "mesh":
            assert len(c.graph.facts) == 6 and len(c.graph.edges) == 24


def test_all_combinations_mask_to_unique_layouts_and_disjoint_sentence_banks():
    families = {}
    shapes = set()
    for name in RULES:
        parts = set()
        split = {"fit": "train", "validation": "validation", "pool": "test", "lexical": "novel"}[
            name
        ]
        assert bank(split) == name
        for is_smoke in (True, False):
            for j, layout in enumerate(catalog(name, is_smoke)):
                first, kind = compose(layout, 42, "example", j, split, "teal", "1")
                second, other = compose(layout, 42, "example", j, split, "jade", "0")
                assert kind == other and masked(first) == masked(second)
                assert masked(first) not in shapes
                shapes.add(masked(first))
                sentences = first.split(". ")
                parts.update(map(masked, sentences))
                assert len(sentences) == 3
                status = set(sum(LEXICAL if split == "novel" else ORDINARY, ()))
                a = [w for w in words(first) if w in status]
                b = [w for w in words(second) if w in status]
                assert len(a) == len(b) == 2 and a != b
                assert (a[0] == a[1]) == (kind == "consensus")
                assert (set(CUES) <= set(words(first))) == (kind == "marked")
                if kind != "consensus":
                    assert a == b[::-1]
        families[name] = parts
    for a, b in combinations(families.values(), 2):
        assert a.isdisjoint(b)


def test_reused_layout_cannot_hide_behind_names_or_punctuation():
    cases, _ = build(config("hard-smoke"), "local")
    a = cases[0]
    idx = next(i for i, c in enumerate(cases) if c.split == "test")
    b = cases[idx]
    changed = a.texts[0].replace(a.graph.facts[0], b.graph.facts[0]).upper().replace(" ", "  ")
    assert changed != a.texts[0] and masked(changed) == masked(a.texts[0])
    cases[idx] = replace(b, texts=(changed, *b.texts[1:]))
    with pytest.raises(InvalidInput, match="layout reused"):
        audit_language(cases, False)


def test_change_pairs_swap_status_bindings_without_changing_word_bags():
    cases, _ = build(config("hard-smoke"), "simulated")
    seen = 0
    for i, c in enumerate(cases):
        if c.variant != "flipped":
            continue
        parent = cases[i - 1]
        changed = [j for j, (a, b) in enumerate(zip(parent.texts, c.texts, strict=True)) if a != b]
        assert len(changed) == 1
        j = changed[0]
        assert c.truth[j] != parent.truth[j]
        assert Counter(words(c.texts[j])) == Counter(words(parent.texts[j]))
        assert c.templates[j] in ("binding", "marked")
        assert masked(c.texts[j]) == masked(parent.texts[j])
        seen += 1
    assert seen == 2
    audit_pairs(cases)


def test_profile_is_an_allowlist():
    for key in ("../hard-pilot", "pilot.json", "unknown", "../../.env"):
        with pytest.raises(InvalidInput, match="profile"):
            config(key)

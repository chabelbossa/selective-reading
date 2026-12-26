"""Post-pilot notice-only interventions. See BINDING_DIAGNOSTIC.md for scope."""

import argparse
import json
import math
import re
from collections import Counter, defaultdict
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from check_language import DOCUMENTS, decode, tokens
from check_totals import check, lines, read


def edits(text, fact, label):
    before, kind, details = decode(text, fact)
    check(before == label and kind == "binding", "not a conflict")
    a, b = sorted(set(tokens(text)) & DOCUMENTS)
    pattern = re.compile(r"\b(" + a + "|" + b + r")\b")

    def swap(sentence):
        return pattern.sub(lambda m: b if m[0] == a else a, sentence)

    contrast = ".".join(swap(s) if fact in tokens(s) else s for s in text.split("."))
    renamed = swap(text)
    flipped, mode, other = decode(contrast, fact)
    check(
        flipped != before and mode == kind and other[3] == details[3] and other[2] != details[2],
        "directive edit",
    )
    check(decode(renamed, fact)[:2] == (before, kind), "renaming changed the label")
    return (text, contrast, renamed), Counter(tokens(text)) == Counter(tokens(contrast))


def predict(params, vocab, text):
    words = tokens(text)
    counts = Counter(
        vocab[phrase]
        for size in range(1, params["order"] + 1)
        for start in range(len(words) - size + 1)
        if (phrase := " ".join(words[start : start + size])) in vocab
    )
    weights, bias, *head = params["layers"]
    features = [
        math.fsum([b] + [weights[i][j] * n for i, n in counts.items()]) for j, b in enumerate(bias)
    ]
    value = features[0]
    if head:
        value = math.fsum(
            [head[1][0]] + [w[0] * math.tanh(x) for w, x in zip(head[0], features, strict=True)]
        )
    p = 1 / (1 + math.exp(-value / params["temperature"]))
    return int((Decimal(str(p)) * 1000000).quantize(Decimal(1), rounding=ROUND_HALF_UP)), counts


def accumulate(stats, label, outputs):
    original, flip, renamed = outputs
    a, b, c = [int(p >= 500000) for p, _ in outputs]
    stats["items"] += 1
    stats["original_right"] += a == label
    stats["priority_changed_class"] += a != b
    stats["priority_both_correct"] += a == label and b != label
    stats["priority_both_wrong"] += a != label and b == label
    stats["priority_features_identical"] += original[1] == flip[1]
    stats["priority_grid_identical"] += original[0] == flip[0]
    stats["priority_abs_change"] += abs(original[0] - flip[0])
    stats["renaming_changed_class"] += a != c
    stats["renaming_both_correct"] += a == label and c == label
    stats["renaming_both_wrong"] += a != label and c != label
    stats["renaming_features_identical"] += original[1] == renamed[1]
    stats["renaming_grid_identical"] += original[0] == renamed[0]
    stats["renaming_abs_change"] += abs(original[0] - renamed[0])
    stats["both_edits_correct"] += a == label and b != label and c == label


def study(run):
    cfg = read(run / "config.json")
    data = [r for r in lines(run / "cases.jsonl") if r["split"] == "test"]
    check(len(data) == cfg["test"] == 256, "full test set required")
    actual = {(r["seed"], r["key"]): r["values"] for r in lines(run / "readings.jsonl")}
    examples = {}
    for c in data:
        for j, tag in enumerate(c["templates"]):
            if tag == "binding":
                fact = c["workflow"]["facts"][j]["id"]
                y = c["truth"][j]
                edited, balanced = edits(c["texts"][j], fact, y)
                examples[c["key"], j] = (edited, balanced, int(y))
    results = {}
    for seed, model in read(run / "models.json").items():
        for name, params in model["readers"].items():
            vocab = {word: i for i, word in enumerate(params["vocabulary"])}
            stats = defaultdict(Counter)
            for (key, j), (edited, balanced, label) in examples.items():
                outputs = [predict(params, vocab, t) for t in edited]
                check(
                    outputs[0][0] == actual[int(seed), key][name][j], "original prediction mismatch"
                )
                accumulate(stats["all"], label, outputs)
                if balanced:
                    accumulate(stats["same_word_counts"], label, outputs)
            for bucket in stats.values():
                for prefix in ("priority", "renaming"):
                    bucket[prefix + "_mean_absolute_probability_change"] = bucket.pop(
                        prefix + "_abs_change"
                    ) / (1000000 * bucket["items"])
            results[seed + "/" + name] = stats
    return {
        "run": read(run / "manifest.json")["id"],
        "items": len(examples),
        "groups": len({key for key, _ in examples}),
        "results": results,
    }, set(examples)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("runs"))
    args = parser.parse_args()
    a, keys = study(args.root / "hard-pilot-local")
    b, matched = study(args.root / "familiar-pilot-local")
    check(keys == matched, "different binding cases")
    print(json.dumps({"hard": a, "familiar": b}, indent=2, sort_keys=True))

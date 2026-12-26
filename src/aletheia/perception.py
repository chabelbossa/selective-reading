"""Fit on separate training and validation groups, then freeze and replay."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from time import perf_counter_ns

from .acquisition import Channel, stratum
from .frozen import LABELS, PROMPT, CausalReader, Encoder, TorchScorer, describe, label_sequences
from .generator import Case, words
from .learning import fit_rankers, training_states
from .readers import SIMULATION, LocalReader, Reader, simulate, train_readers
from .schema import GRID, Row, require

type Readers = dict[str, Reader]


def model_recipe(
    backend: str, model: Path | None, tokenizer: Path | None, revision: str | None
) -> Row:
    if backend == "simulated":
        return SIMULATION
    local = {
        "cheap": "unigram-nb",
        "paid": "trigram-mlp",
        "control": "bigram-logistic",
        "device": "CPU",
        "precision": "float64",
    }
    if backend == "local":
        return local
    if model is None or tokenizer is None or revision is None:
        raise ValueError("frozen backend requires --model, --tokenizer and --revision")
    return describe(backend, model, tokenizer, revision) | {"cheap": local["cheap"]}


def train(
    cases: list[Case], meta: Row, model: Path | None, tokenizer: Path | None, clock: Row
) -> tuple[Row, dict[int, Readers]]:
    train = [c for c in cases if c.split == "train"]
    validation = [c for c in cases if c.split == "validation"]
    backend = meta["backend"]
    outputs: Row = {}
    live: dict[int, Readers] = {}
    t = perf_counter_ns()
    examples = training_states(train)
    clock["training_states_ns"] = perf_counter_ns() - t
    frozen: Reader | None = None
    if backend in ("encoder", "causal"):
        assert model and tokenizer
        t = perf_counter_ns()
        revision = meta["model_recipe"]["revision"]
        frozen = (
            Encoder(model, tokenizer, revision)
            if backend == "encoder"
            else CausalReader(TorchScorer(model, tokenizer, revision))
        )
        clock["frozen_load_ns"] = perf_counter_ns() - t
    for seed in meta["config"]["model_seeds"]:
        t = perf_counter_ns()
        ranks = fit_rankers(examples, seed)
        clock[f"rankers_{seed}_ns"] = perf_counter_ns() - t
        readers: Readers = {}
        parameters: Row = {}
        if backend != "simulated":
            t = perf_counter_ns()
            learned = train_readers(train, validation, seed)
            clock[f"reader_train_{seed}_ns"] = perf_counter_ns() - t
            t = perf_counter_ns()
            if frozen:
                readers = {"cheap": LocalReader(learned["cheap"]), "paid": frozen}
                parameters = {"cheap": learned["cheap"], "paid": meta["model_recipe"]}
            else:
                readers = {k: LocalReader(v) for k, v in learned.items()}
                parameters = learned
            clock[f"reader_load_{seed}_ns"] = perf_counter_ns() - t
        outputs[str(seed)] = {
            "rankers": {k: r.row() for k, r in ranks.items()},
            "examples": examples[2],
            "readers": parameters or SIMULATION,
        }
        live[seed] = readers
    return outputs, live


def reading(c: Case, root: int, seed: int, readers: Readers, measure: Callable[[Row], None]) -> Row:
    if not readers:
        return {"key": c.key, "seed": seed, "values": simulate(c, root, seed), "lengths": None}
    lengths: Row = {}
    predictions: Row = {}
    for name, reader in readers.items():
        t = perf_counter_ns()
        predicted = reader.predict(c.texts)
        ns = perf_counter_ns() - t
        require(len(predicted) == len(c.texts), "misaligned reader outputs")
        predictions[name] = predicted
        measure(
            {
                "key": c.key,
                "seed": seed,
                "reader": name,
                "ns": ns,
                "items": len(c.texts),
                "calls": 1,
            }
        )
        if isinstance(reader, Encoder):
            lengths[name] = [sum(reader.tokenizer.encode(x).attention_mask) for x in c.texts]
        elif isinstance(reader, CausalReader) and isinstance(reader.scorer, TorchScorer):
            lengths[name] = [
                sum(
                    len(seq)
                    for seq, _ in label_sequences(
                        reader.scorer.tokenizer, [PROMPT.format(notice=x)], LABELS
                    )
                )
                for x in c.texts
            ]
        else:
            lengths[name] = [len(words(x)) for x in c.texts]
    return {"key": c.key, "seed": seed, "values": predictions, "lengths": lengths}


def fit_channel(validation: list[Case], tables: dict[tuple[int, str], Row], seed: int) -> Row:
    """Compress validation predictions to three immutable response distributions."""
    require(
        bool(validation)
        and all(c.split == "validation" and c.variant == "base" for c in validation),
        "only validation groups can fit the response model",
    )
    events = [
        (stratum(cheap), int(bit), paid)
        for case in validation
        for values in [tables[seed, case.key]["values"]]
        for bit, cheap, paid in zip(case.truth, values["cheap"], values["paid"], strict=True)
    ]
    bins = []
    for k in range(3):
        pairs = [(bit, p) for bucket, bit, p in events if bucket == k]
        counts = [sum(b == bit for b, _ in pairs) + 2 for bit in (0, 1)]
        yes = [sum(b == bit and p >= GRID // 2 for b, p in pairs) + 1 for bit in (0, 1)]
        means = []
        for sign, default in enumerate((GRID // 4, 3 * GRID // 4)):
            selected = [p for _, p in pairs if (p >= GRID // 2) == sign]
            n = len(selected)
            means.append((2 * sum(selected) + n) // (2 * n) if n else default)
        bins.append([yes[0] * counts[1], yes[1] * counts[0], counts[0] * counts[1], *means])
    return {
        "version": "validation.v1",
        "groups": len(validation),
        "items": len(events),
        "bins": bins,
    }


def channels(models: Row) -> dict[int, Channel | None]:
    return {
        int(seed): Channel.load(model["channel"]) if "channel" in model else None
        for seed, model in models.items()
    }

import math
from pathlib import Path

import pytest

from aletheia.frozen import LABELS, CausalReader, describe, label_sequences
from aletheia.schema import InvalidInput


class MockTokenizer:
    """Fixture only. This vocabulary has two pieces per answer."""

    def encode(self, text, add_special_tokens):
        return [1, 2, 3] if add_special_tokens else [4, 5 + LABELS.index(text)]


class MockScorer:
    def scores(self, prompts, labels):
        assert labels == LABELS and "Ignore preview" in prompts[0]
        assert label_sequences(MockTokenizer(), prompts, labels) == [
            ([1, 2, 3, 4, 5], 3),
            ([1, 2, 3, 4, 6], 3),
        ]
        return [(-1000.0, -1000.0 + math.log(3))]


def test_multitoken_fixture():
    assert CausalReader(MockScorer()).predict(["Example."]) == (750000,)


def test_reject_nonlocal():
    with pytest.raises(InvalidInput):
        describe("causal", Path("not-a-directory"), Path("unknown"), "abc")

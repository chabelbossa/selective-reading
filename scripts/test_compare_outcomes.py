"""Exercise the release comparison separately from the frozen experiment source."""

import gzip
import tempfile
import unittest
from pathlib import Path

from compare_outcomes import calibration_outputs, compare, outcomes

from aletheia.calibration import calibrate
from aletheia.evidence import SEMANTIC
from aletheia.schema import InvalidInput, digest, dumps


def calibration(model: str, score: int = 7) -> dict:
    return calibrate(
        {"model": digest(model), "policy": "pair"},
        [{"group": "example", "decision": score, "world": 9, "confidence": 8}],
        "0.5",
    )


class OutcomeComparison(unittest.TestCase):
    """Small projections for a pre-verified bundle. These fixtures are not valid pilots."""

    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.folder = Path(directory.name)
        for name in SEMANTIC:
            path = self.folder / name
            if name.endswith(".gz"):
                path.write_bytes(gzip.compress(b'{"route":1}\n', mtime=0))
            else:
                path.write_text("{}\n")
        self.write("a")
        self.baseline = outcomes(self.folder)

    def write(self, model: str, score: int = 7, updates: dict[str, object] | None = None) -> None:
        record = calibration(model, score)
        entry = {
            "system": "pair",
            "proof": {"rule": {"calibration": record["digest"]}},
            "decision": {"kind": "PATH", "path": ["a"]},
            "price": 3,
            **(updates or {}),
        }
        (self.folder / "models.json").write_text(dumps({"weights": model}))
        (self.folder / "calibration.json").write_text(dumps({"pair": record}))
        (self.folder / "episodes.jsonl.gz").write_bytes(
            gzip.compress((dumps(entry) + "\n").encode(), mtime=0)
        )
        (self.folder / "failures.jsonl").write_text(dumps(entry) + "\n")

    def test_only_fit_identity_and_compression_can_differ(self) -> None:
        self.write("b")
        path = self.folder / "exact.jsonl.gz"
        before = path.read_bytes()
        path.write_bytes(gzip.compress(gzip.decompress(before), mtime=1500))
        self.assertNotEqual(path.read_bytes(), before)
        self.assertEqual(set(self.baseline), set(SEMANTIC) - {"models.json"})
        compare(self.baseline, outcomes(self.folder))

    def test_changed_score_with_recomputed_links(self) -> None:
        self.write("b", score=8)
        with self.assertRaisesRegex(InvalidInput, "calibration.json"):
            compare(self.baseline, outcomes(self.folder))

    def test_corrupt_record_or_reference(self) -> None:
        with self.assertRaisesRegex(InvalidInput, "invalid calibration"):
            calibration_outputs({"pair": {**calibration("a"), "digest": digest(0)}})
        self.write("b", updates={"proof": {"rule": {"calibration": calibration("a")["digest"]}}})
        with self.assertRaisesRegex(InvalidInput, "incorrect calibration link"):
            outcomes(self.folder)

    def test_wrong_answer_charges_and_abstention(self) -> None:
        variants: list[dict[str, object]] = [
            {"decision": {"kind": "NO_PLAN"}},
            {"price": 2},
            {"decision": {"kind": "ABSTAIN"}, "proof": None},
        ]
        for changes in variants:
            with self.subTest(changes=changes):
                self.write("b", updates=changes)
                with self.assertRaisesRegex(InvalidInput, "episodes.jsonl.gz, failures.jsonl"):
                    compare(self.baseline, outcomes(self.folder))

    def test_other_changes_stay_visible(self) -> None:
        for name in ("readings.jsonl", "metrics.json", "exact.jsonl.gz", "trajectories.jsonl.gz"):
            with self.subTest(name=name):
                path = self.folder / name
                old = path.read_bytes()
                path.write_bytes(gzip.compress(b"{}\n") if name.endswith(".gz") else b"[]\n")
                with self.assertRaisesRegex(InvalidInput, name):
                    compare(self.baseline, outcomes(self.folder))
                path.write_bytes(old)
        with self.assertRaisesRegex(InvalidInput, "extra"):
            compare({**self.baseline, "extra": None}, self.baseline)


if __name__ == "__main__":
    unittest.main()

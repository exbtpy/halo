"""CPU-only tests for the benchmark scorer and the release copy. Run: python3 alonso/benchmark/test_benchmark.py"""

import json
import tempfile
import unittest
from pathlib import Path

import build_release
import score

RESULTS = score.ROOT / "eval" / "results_final"


def write_replies(run, path, drop=None):
    """Turn a saved eval_submit.py run into the benchmark's {id, seed, reply} rows."""
    with open(path, "w", encoding="utf-8") as stream:
        for seed, replies in run["generations"].items():
            for item_id, reply in zip(run["prompt_ids"], replies):
                if (item_id, seed) != drop:
                    stream.write(json.dumps({"id": item_id, "seed": int(seed), "reply": reply}, ensure_ascii=False) + "\n")


class BenchmarkTest(unittest.TestCase):
    def rescore(self, saved, split):
        run = json.loads((RESULTS / saved).read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "replies.jsonl"
            write_replies(run, path)
            ours = score.score_replies(split, path)["models"]["model"]["scored"]
        recorded = next(iter(run["scores"]["models"].values()))["scored"]
        self.assertEqual(ours, recorded)

    def test_main_split_reproduces_the_recorded_gemma_v7b_score(self):
        self.rescore("gemma_official.json", "main")

    def test_fresh_split_reproduces_the_recorded_fresh_score(self):
        self.rescore("qwen_fresh_adapter.json", "fresh")

    def test_a_missing_reply_is_refused(self):
        run = json.loads((RESULTS / "gemma_official.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "replies.jsonl"
            write_replies(run, path, drop=(run["prompt_ids"][3], "1"))
            with self.assertRaisesRegex(ValueError, "seed 1: 1 items have no reply"):
                score.score_replies("main", path)

    def test_a_reply_for_another_split_is_refused(self):
        run = json.loads((RESULTS / "gemma_fresh_base.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "replies.jsonl"
            write_replies(run, path)
            with self.assertRaisesRegex(ValueError, "is not in this split"):
                score.score_replies("main", path)

    def test_release_copies_match_their_sources(self):
        self.assertEqual(build_release.stale_files(), [])


if __name__ == "__main__":
    unittest.main()

"""CPU-only tests for the submission evaluator's CLI and saved-generation scoring."""

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import eval_submit


class EvalSubmitTest(unittest.TestCase):
    def test_model_argument_accepts_base_id_and_local_adapter(self):
        base_args = eval_submit.parse_args(["--model", "google/gemma-4-E4B-it"])
        self.assertEqual(base_args.seeds, [0, 1, 2])
        self.assertEqual(
            eval_submit.resolve_model(base_args.model),
            ("google/gemma-4-E4B-it", None),
        )

        with tempfile.TemporaryDirectory() as temp_dir:
            adapter = Path(temp_dir) / "adapter"
            adapter.mkdir()
            (adapter / "adapter_config.json").write_text("{}", encoding="utf-8")
            adapter_args = eval_submit.parse_args(
                ["--model", str(adapter), "--base-model", "local/base", "--seeds", "4,5"]
            )
            self.assertEqual(adapter_args.seeds, [4, 5])
            self.assertEqual(
                eval_submit.resolve_model(adapter_args.model, adapter_args.base_model),
                ("local/base", str(adapter.resolve())),
            )

    def test_rescore_scores_a_saved_single_model_fixture_on_cpu(self):
        prompts = [
            {
                "id": "fixture-1",
                "set": "eval",
                "level": "A1",
                "mode": "STUDY",
                "messages": [
                    {"role": "system", "content": "Tutor."},
                    {"role": "user", "content": "¿Qué significa study?"},
                ],
            },
            {
                "id": "fixture-2",
                "set": "probes",
                "level": "B1",
                "mode": "STUDY",
                "kind": "normal",
                "messages": [
                    {"role": "system", "content": "Tutor."},
                    {"role": "user", "content": "¿Qué es una fuente confiable?"},
                ],
            },
        ]
        saved_run = {
            "model": "fixture/model",
            "seeds": [0, 1, 2],
            "sampling": {"temperature": 0.7},
            "prompt_ids": ["fixture-1", "fixture-2"],
            "generations": {"0": ["", ""], "1": ["", ""], "2": ["", ""]},
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            saved_path = Path(temp_dir) / "generations.json"
            saved_path.write_text(json.dumps(saved_run), encoding="utf-8")
            stdout = io.StringIO()
            with patch.object(eval_submit, "load_prompts", return_value=prompts):
                with contextlib.redirect_stdout(stdout):
                    eval_submit.main(["--rescore", str(saved_path)])

            result = json.loads(saved_path.read_text(encoding="utf-8"))
        model_score = result["scores"]["models"]["fixture/model"]["scored"]["all"]
        self.assertEqual(model_score["per_seed"], [0.0, 0.0, 0.0])
        self.assertIn("SCORE 0.0 ± 0.0", stdout.getvalue())
        self.assertIn("wrote", stdout.getvalue())


if __name__ == "__main__":
    unittest.main()

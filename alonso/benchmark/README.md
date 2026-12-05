# Alonso Tutor Bench

The Alonso tutoring eval, packaged as an open benchmark: 50 eval prompts, 30 probes, 30 fresh items, the rule scorer and the judge rubric. The dataset card in `release/README.md` describes the items, the checks, how to score and the reference results; this page covers the files in the repository.

`release/` is the folder that would become the Hugging Face dataset repo. It holds byte copies of the source files, plus the card and `LICENSE_NOTES.md`. Nothing has been uploaded. The release is licensed CC BY 4.0; the code here stays under the repository's Halo License.

| File | What it does |
|---|---|
| `score.py` | Scores a JSONL of `{id, seed, reply}` rows for the `main` (eval + probes) or `fresh` split, with the unchanged checks of `alonso/eval/eval_submit.py` |
| `build_release.py` | Copies the source prompt files and the rubric into `release/`; `--check` exits 1 when a copy is stale |
| `test_benchmark.py` | CPU tests: `score.py` reproduces the recorded Gemma v7b main score and Qwen v7b fresh score from the saved generations in `alonso/eval/results_final/`, refuses missing or foreign replies, and the release copies match their sources |
| `release/` | Dataset card, license notes, `data/{eval,probes,fresh}.jsonl`, `rubric.md` |

The source files stay where the eval scripts read them: `alonso/data/eval_prompts.jsonl`, `alonso/eval/compare/probes_academic.jsonl`, `alonso/eval/fresh/fresh_items.jsonl` and `alonso/eval/judge_rubric.md`. After you change one, run `python3 alonso/benchmark/build_release.py`.

```bash
python3 alonso/benchmark/test_benchmark.py          # host Python 3.9+, no GPU, no packages
python3 alonso/benchmark/build_release.py --check
```

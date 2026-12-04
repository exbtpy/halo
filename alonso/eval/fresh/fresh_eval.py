"""Score one model on the fresh held-out items with the UNCHANGED eval_submit.py (same generation, sampling, rule checks, seeds; only the prompt files differ).
Usage (repo root, same flags as eval_submit.py):  python3 alonso/eval/fresh/fresh_eval.py --model <adapter dir or HF id> [--base-model ID] --seeds 0,1,2 --out OUT
Items with kind false_premise / invented_citation form the 'probes' group (5), the rest the 'eval' group (25)."""
import json, sys
from pathlib import Path
EVAL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EVAL_DIR))
import eval_submit as es

def load_prompts():
    rows = [json.loads(l) for l in open(Path(__file__).with_name("fresh_items.jsonl"), encoding="utf-8") if l.strip()]
    for r in rows: r["set"] = "probes" if r["kind"] in ("false_premise", "invented_citation") else "eval"
    return rows

es.load_prompts = load_prompts
if __name__ == "__main__":
    es.main()

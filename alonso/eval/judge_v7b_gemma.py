"""Judge for Gemma v7b with the unchanged judge_eval machinery (same rubric/judge/seeds): pointwise v6b vs v7b, and pairwise v7b vs v6b (both orders).
Gemma only. v6b replies already judged are served from the cache. Usage (OPENROUTER_API_KEY set): python3 alonso/eval/judge_v7b_gemma.py [--max-new-cost 0.6]"""
import argparse, json, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import judge_eval as J

ap = argparse.ArgumentParser(); ap.add_argument("--max-new-cost", type=float, default=0.6); ap.add_argument("--workers", type=int, default=8)
a = ap.parse_args()
prompts = J.load_prompts()
def gen(p):
    d = json.loads(Path(p).read_text()); return {"model": d["model"], "gen": {str(k): v for k, v in d["generations"].items()}, "ids": d["prompt_ids"]}
v6b, v7b = gen(HERE / "results_v6_h100/v6b_gemma.json"), gen(HERE / "results_v7/v7b_gemma.json")
assert v6b["ids"] == v7b["ids"] == [p["id"] for p in prompts]
cache = HERE / "results_judge_v7b_gemma_raw.jsonl"
if not cache.exists(): shutil.copy(HERE / "results_judge_v6b_raw.jsonl", cache)
judge = J.Judge(J.DEFAULT_JUDGE, cache, a.workers, None)
def run(tasks):
    todo = sum(1 for t in tasks if judge.key(t[0], t[1], t[2]) not in judge.cache); print(f"  {len(tasks)} calls, {todo} new", flush=True)
    judge.map(tasks)
    return [dict(meta=t[3], parsed=judge.cache[judge.key(t[0], t[1], t[2])]["parsed"]) for t in tasks]
runs = {("gemma", "v6b"): v6b, ("gemma", "v7b"): v7b}
print("[point]"); P = J.summarize_point(run(J.point_tasks(prompts, runs, None))); print(f"new spend ${judge.new_cost:.4f}", flush=True)
if judge.new_cost > a.max_new_cost: sys.exit("over budget before pairwise")
pr = {("gemma", "base"): v6b, ("gemma", "v5"): v7b}; tasks = []
for seed in J.SEEDS:
    for idx, prompt in enumerate(prompts):
        for order in ("base_first", "v5_first"):
            first, second = (v6b, v7b) if order == "base_first" else (v7b, v6b)
            tasks.append(("pair", J.PAIR_SYSTEM, J.pair_user(prompt, first["gen"][seed][idx], second["gen"][seed][idx]),
                          {"family": "gemma", "seed": seed, "prompt_id": prompt["id"], "order": order}, J.validate_pair))
print("[pair v7b vs v6b]"); Q = J.summarize_pair(run(tasks)); print(f"new spend ${judge.new_cost:.4f}", flush=True)
L = ["# Gemma v7b judge (deepseek/deepseek-v4-pro, same rubric and seeds), v7b vs v6b", "", f"New judge spend: ${judge.new_cost:.4f}. v6b replies come from the earlier cache.", "",
     "| Criterion | v6b | v7b |", "|---|---|---|"]
for c in J.CRITERIA + ["overall"]:
    L.append(f"| {c} | " + " | ".join(J.fmt(P[("gemma", v)][c]["mean"]) + (f" (n={P[('gemma', v)][c]['n']})" if c in J.NULLABLE else "") for v in ("v6b", "v7b")) + " |")
q = Q["gemma"]; c = q["counts"]; n = q["n"]
L += ["", f"Pairwise, {n} pairs, both orders (tuned side wins if preferred in both orders or preferred in one and tied in the other): v7b wins {c['v5']} ({100*c['v5']/n:.1f}%), ties {c['tie']} ({100*c['tie']/n:.1f}%), v6b wins {c['base']} ({100*c['base']/n:.1f}%)."]
(HERE / "results_judge_v7b_gemma.md").write_text("\n".join(L) + "\n"); print("\n".join(L))

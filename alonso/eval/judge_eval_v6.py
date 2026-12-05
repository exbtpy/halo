"""LLM-judge eval of Alonso v6 (SFT v5 + DPO) with the UNCHANGED machinery of alonso/eval/judge_eval.py: same rubric, same judge
(deepseek/deepseek-v4-pro), same prompts, temperature 0, same seed. No GPU, no Modal. Calls are cached by content, so any reply that was
already judged for v5 (base and v5 replies) costs nothing, and only the new v6 replies are paid.

judge_eval.py has the variant names base / v4b / v5 built in. This wrapper does not edit it: it stages the saved generations in a temp folder
under those names and points judge_eval.RESULTS_DIR at it:
  comparison A (v6 vs base):  base = real base, v4b = real v5, v5 = real v6      -> pointwise for all three, pairwise base vs v6
  comparison B (v6 vs v5):    base = real v5,   v4b = real v5, v5 = real v6      -> pairwise v5 vs v6 only
Rows are summarized from each task's own metadata (not from the cached row's), so stage names never leak into the report, which uses
real names (base, v5, v6).

Inputs:  alonso/eval/results_v5_h100/{base,v5}_{gemma,qwen}.json  and  alonso/eval/results_v6_h100/v6_{gemma,qwen}.json (from eval_modal_v6.py).
Usage (OPENROUTER_API_KEY in env; from the repo root):
  python3 alonso/eval/judge_eval_v6.py --stage point      # pointwise, base / v5 / v6
  python3 alonso/eval/judge_eval_v6.py --stage pair       # base vs v6, both orders
  python3 alonso/eval/judge_eval_v6.py --stage pair_v5    # v5 vs v6, both orders
  python3 alonso/eval/judge_eval_v6.py --stage report     # writes results_judge_v6.md
  python3 alonso/eval/judge_eval_v6.py --stage all
  add --v6-dir DIR to judge another folder (e.g. a smoke test), --limit N for the first N prompts.
Rough cost with the v5-sized setup: point 480 new calls ~$0.25, pair 960 ~$0.45, pair_v5 960 ~$0.45.
"""
import argparse, json, shutil, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import judge_eval as J  # noqa: E402

V5_DIR = HERE / "results_v5_h100"
OLD_CACHE = HERE / "results_judge_v5_raw.jsonl"


def stage_dir(mapping, v6_dir):
    """mapping: staged variant name -> real source ('base'|'v5' from the v5 folder, 'v6' from v6_dir)."""
    tmp = Path(tempfile.mkdtemp(prefix="judge_v6_stage_"))
    for family in J.FAMILIES:
        for staged, real in mapping.items():
            src = (v6_dir if real == "v6" else V5_DIR) / f"{real}_{family}.json"
            shutil.copy(src, tmp / f"{staged}_{family}.json")
    return tmp


def load(mapping, v6_dir, prompts):
    J.RESULTS_DIR = stage_dir(mapping, v6_dir)
    runs = J.load_generations()
    for run in runs.values():
        if run["ids"] != [p["id"] for p in prompts]:
            sys.exit("prompt ids of a results file do not match the prompt files")
    return runs


def seeded_judge(cache_path, args):
    cache_path = Path(cache_path)
    if not cache_path.exists() and OLD_CACHE.exists():
        shutil.copy(OLD_CACHE, cache_path)  # content-keyed rows: identical replies are never paid twice
    return J.Judge(args.judge, cache_path, args.workers, None)


def run_tasks(judge, tasks):
    todo = sum(1 for t in tasks if judge.key(t[0], t[1], t[2]) not in judge.cache)
    print(f"  {len(tasks)} calls, {todo} not cached", flush=True)
    judge.map(tasks)
    return [dict(meta=t[3], parsed=judge.cache[judge.key(t[0], t[1], t[2])]["parsed"]) for t in tasks]


def real_label(staged, mapping):
    return mapping[staged]


def pct(a, n): return 100 * a / n if n else float("nan")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--stage", choices=["point", "pair", "pair_v5", "report", "all"], default="all")
    ap.add_argument("--v6-dir", default=str(HERE / "results_v6_h100"))
    ap.add_argument("--judge", default=J.DEFAULT_JUDGE)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--max-new-cost", type=float, default=2.0, help="stop if new judge spend in this run exceeds this (USD)")
    ap.add_argument("--cache-a", default=str(HERE / "results_judge_v6_raw.jsonl"))
    ap.add_argument("--cache-b", default=str(HERE / "results_judge_v6_vs_v5_raw.jsonl"))
    ap.add_argument("--report", default=str(HERE / "results_judge_v6.md"))
    args = ap.parse_args()
    v6_dir = Path(args.v6_dir)
    prompts = J.load_prompts()
    n_prompts = args.limit or len(prompts)
    A_MAP = {"base": "base", "v4b": "v5", "v5": "v6"}
    B_MAP = {"base": "v5", "v4b": "v5", "v5": "v6"}
    state = {}

    def stage_A():
        runs = load(A_MAP, v6_dir, prompts); judge = seeded_judge(args.cache_a, args)
        return runs, judge
    stages = ["point", "pair", "pair_v5", "report"] if args.stage == "all" else [args.stage]
    out = {}
    if "point" in stages or "pair" in stages or "report" in stages:
        runs, judgeA = stage_A()
        if "point" in stages or "report" in stages:
            print("[point]", flush=True)
            rows = run_tasks(judgeA, J.point_tasks(prompts, runs, args.limit))
            out["point"] = J.summarize_point(rows)
        if "pair" in stages or "report" in stages:
            print("[pair base vs v6]", flush=True)
            rows = run_tasks(judgeA, J.pair_tasks(prompts, runs, args.limit))
            out["pair"] = J.summarize_pair(rows)
        print(f"new judge spend so far: ${judgeA.new_cost:.4f} ({judgeA.new_calls} calls)", flush=True)
        spend = judgeA.new_cost
    else:
        spend = 0.0
    if "pair_v5" in stages or "report" in stages:
        runsB = load(B_MAP, v6_dir, prompts); judgeB = seeded_judge(args.cache_b, args)
        print("[pair v5 vs v6]", flush=True)
        rows = run_tasks(judgeB, J.pair_tasks(prompts, runsB, args.limit))
        out["pair_v5"] = J.summarize_pair(rows)
        spend += judgeB.new_cost
        print(f"new judge spend (pair v5 vs v6): ${judgeB.new_cost:.4f}", flush=True)
    if spend > args.max_new_cost:
        print(f"WARNING: new spend ${spend:.2f} above --max-new-cost {args.max_new_cost}")
    if "report" in stages:
        write_report(args, out, n_prompts, spend)


def write_report(args, out, n_prompts, spend):
    P, Q, Z = out["point"], out["pair"], out["pair_v5"]
    name = {"base": "base", "v4b": "v5", "v5": "v6"}  # staged -> real, for comparison A
    L = ["# Alonso LLM-judge eval: base vs v5 vs v6 (v6 = SFT v5 adapter + DPO)", "",
         f"Judge `{args.judge}` via OpenRouter, rubric and prompts exactly as in `alonso/eval/judge_eval.py` (run through `judge_eval_v6.py`, which does not edit it). {n_prompts} prompts (first 50 held-out eval prompts, then 30 academic probes), sampling seeds 0, 1, 2, temperature 0.7. New judge spend of this run: ${spend:.4f}. Replies already judged for v5 come from the cache, at no cost.", ""]
    for family in J.FAMILIES:
        L += [f"### Pointwise, {family.title()} (`{J.FAMILIES[family]}`), mean 1-5", "", "| Criterion | base | v5 | v6 |", "|---|---|---|---|"]
        for crit in J.CRITERIA + ["overall"]:
            cells = [J.fmt(P[(family, s)][crit]["mean"]) + (f" (n={P[(family, s)][crit]['n']})" if crit in J.NULLABLE else "") for s in ("base", "v4b", "v5")]
            L.append(f"| {crit} | " + " | ".join(cells) + " |")
        L.append("")
    def pair_table(title, rows, left, right):
        L.extend([f"### {title}", "", "Each pair is the same prompt and seed judged in both orders; the tuned side wins if preferred in both orders or preferred in one and tied in the other (same rule as v5). Same-slot picks count as ties.", "",
                  f"| Model | pairs | {right} wins | ties | {left} wins |", "|---|---|---|---|---|"])
        for family in J.FAMILIES:
            p = rows[family]; c = p["counts"]; n = p["n"]
            L.append(f"| {family.title()} | {n} | {c['v5']} ({pct(c['v5'], n):.1f}%) | {c['tie']} ({pct(c['tie'], n):.1f}%) | {c['base']} ({pct(c['base'], n):.1f}%) |")
        L.append("")
    pair_table("Pairwise: base vs v6", Q, "base", "v6")
    pair_table("Pairwise: v5 vs v6", Z, "v5", "v6")
    L += ["Caveat: the pairwise judge runs with reasoning off, where it can favor the first reply (see `position_flips` in the v5 report); read pair counts together with the pointwise table.", ""]
    Path(args.report).write_text("\n".join(L) + "\n", encoding="utf-8")
    print("wrote", args.report)


if __name__ == "__main__":
    main()

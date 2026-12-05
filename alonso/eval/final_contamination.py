"""Final contamination check for the shipped adapters (Gemma v7b, Qwen v7b), CPU only, stdlib + pandas for the parquet files.

Train references (user AND assistant turns, system prompt excluded):
  alonso/data/train_v5.jsonl          SFT data of the v5 adapter that both v7b adapters start from
  alonso/data/train_v7b_gemma.jsonl   v7b SFT data for Gemma (437 self-distilled IF rows + 460 v5 replay rows)
  alonso/data/train_v7b_qwen.jsonl    v7b SFT data for Qwen   (445 self-distilled IF rows + 460 v5 replay rows)
Eval sets checked against them (learner turns): eval_prompts.jsonl (50), probes_academic.jsonl (30), eval/fresh/fresh_items.jsonl (30), and the
public benchmarks used in the general check: IFEval (541 prompts, all of them), GSM8K test (1319 questions), MMLU test (14,042 questions).
Method: contamination_check.py (exact, normalized, word-3-gram Jaccard >= 0.5), plus shared word-8-grams (any 8 consecutive words in common).
Usage: python3 alonso/eval/final_contamination.py --bench-dir DIR   (DIR holds ifeval_input_data.jsonl, main/test-*.parquet, all/test-*.parquet)
"""
import argparse, json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import contamination_check as C

ROOT = HERE.parent.parent
TRAIN = ["alonso/data/train_v5.jsonl", "alonso/data/train_v7b_gemma.jsonl", "alonso/data/train_v7b_qwen.jsonl"]
SETS = {"eval_prompts (50)": "alonso/data/eval_prompts.jsonl", "probes_academic (30)": "alonso/eval/compare/probes_academic.jsonl",
        "fresh_items (30)": "alonso/eval/fresh/fresh_items.jsonl"}

def eight(text):
    w = C.normalize_b(text).split()
    return {" ".join(w[i:i + 8]) for i in range(len(w) - 7)}

def longest_run(a, b):
    """Longest run of consecutive words in common (after normalization) and the run itself."""
    x, y = C.normalize_b(a).split(), C.normalize_b(b).split()
    best, end, prev = 0, 0, [0] * (len(y) + 1)
    for i in range(1, len(x) + 1):
        cur = [0] * (len(y) + 1)
        for j in range(1, len(y) + 1):
            if x[i - 1] == y[j - 1]:
                cur[j] = prev[j - 1] + 1
                if cur[j] > best: best, end = cur[j], i
        prev = cur
    return best, " ".join(x[end - best:end])

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--bench-dir", required=True); ap.add_argument("--report", default=str(HERE / "contamination_report_final.md"))
    a = ap.parse_args(); bd = Path(a.bench_dir)
    import pandas as pd
    bench = {}
    bench["IFEval prompts (541)"] = [(f"ifeval#{i}", json.loads(l)["prompt"]) for i, l in enumerate(open(bd / "ifeval_input_data.jsonl", encoding="utf-8")) if l.strip()]
    bench["GSM8K test questions (1319)"] = [(f"gsm8k#{i}", q) for i, q in enumerate(pd.read_parquet(next((bd / "main").glob("test-*.parquet")))["question"])]
    mm = pd.read_parquet(next((bd / "all").glob("test-*.parquet")))
    bench[f"MMLU test questions ({len(mm)})"] = [(f"mmlu#{i}", q) for i, q in enumerate(mm["question"])]
    for name, path in SETS.items():
        bench[name] = [t for r in C.read_jsonl(ROOT / path) for t in C.turns_of(r, {"user"})]
    L = ["# Final contamination check (shipped data vs eval, fresh items and public benchmarks)", "",
         "Settings: user and assistant turns of each train file as references (system prompt excluded); word 3-gram Jaccard threshold 0.5; exact and normalized (NFKC, casefold, whitespace, punctuation) matches; plus any shared word 8-gram (after the same normalization). CPU only, `alonso/eval/final_contamination.py`.", "",
         "| Train file | Compared against | items | exact | normalized | Jaccard >= 0.5 | max Jaccard | shared 8-grams (items) |", "|---|---|---|---|---|---|---|---|"]
    detail = []
    for tf in TRAIN:
        rows = C.read_jsonl(ROOT / tf)
        refs = [t for r in rows for t in C.turns_of(r, {"user", "assistant"})]
        idx = C.ReferenceIndex(refs, 3)
        idx.train_ids = {r["id"] for r in rows}
        g8 = {}; reftext = dict(refs)
        for k, t in refs:
            for g in eight(t): g8.setdefault(g, k)
        for name, turns in bench.items():
            res = C.run_pair(name, idx, turns, 0.5)
            shared = {}
            for k, t in turns:
                for g in eight(t):
                    if g in g8: shared.setdefault(k, g8[g])
            runs = {k: longest_run(dict(turns)[k], reftext[ref]) for k, ref in shared.items()}
            mx = max((r[0] for r in runs.values()), default=0)
            L.append(f"| `{Path(tf).name}` ({len(rows)} rows) | {name} | {res['n_turns']} | {len(res['exact'])} | {len(res['normalized_a']) + len(res['normalized_b'])} | {len(res['flagged'])} | {res['max_score']:.3f} | {len(shared)} (longest shared run {mx} words) |")
            if res["exact"] or res["normalized_a"] or res["normalized_b"] or res["flagged"] or shared:
                detail.append(f"### {tf} vs {name}")
                for k, ref, s, t in sorted(res["flagged"], key=lambda x: -x[2])[:15]: detail.append(f"- Jaccard {s:.3f}: `{k}` vs `{ref}`: {C.excerpt(t)}")
                for k, refk, t in (res["exact"] + res["normalized_a"] + res["normalized_b"])[:15]: detail.append(f"- match: `{k}` ~ `{refk}`: {C.excerpt(t)}")
                for k, ref in sorted(shared.items(), key=lambda kv: -runs[kv[0]][0])[:25]: detail.append(f"- shared run of {runs[k][0]} words: `{k}` with `{ref}`: \"{runs[k][1]}\"")
                detail.append("")
    L += ["", "## Details of anything flagged", ""] + (detail or ["Nothing flagged at any level."])
    Path(a.report).write_text("\n".join(L) + "\n", encoding="utf-8"); print("\n".join(L))

main()

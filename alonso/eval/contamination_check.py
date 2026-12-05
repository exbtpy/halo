#!/usr/bin/env python3
"""Contamination check: Alonso training set (train_v4b.jsonl) vs the eval sets.

Compares train turns against eval prompts and academic probes on three levels:

1. Exact: identical raw full-string matches of turn text, plus exact `id`
   collisions.
2. Normalized: after NFKC, casefolding and whitespace collapse (stage A), and
   again after also stripping punctuation (stage B). A match is reported at
   the first level that catches it, so normalized counts exclude what exact
   already caught for the same pair.
3. Word 3-gram Jaccard similarity, threshold --ngram-threshold (default 0.5).
   Lists every eval/probe turn whose best Jaccard against any train turn is at
   or above the threshold, and summarizes the score distribution.

The shared Alonso system prompt appears in all three files by design and is
excluded everywhere: only user (learner) and assistant turns are compared.
Train user AND train assistant turns are used as references, so a train
assistant reply copied into an eval user turn (or the reverse) is caught.

Stdlib only, CPU, no network, no tokens. Writes a Markdown report and prints
the same summary to stdout.

Usage:
    python3 alonso/eval/contamination_check.py
    python3 alonso/eval/contamination_check.py --report out.md --ngram-n 3 --ngram-threshold 0.5
"""

import argparse
import json
import re
import string
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

DEFAULT_TRAIN = "alonso/data/train_v4b.jsonl"
DEFAULT_EVAL = "alonso/data/eval_prompts.jsonl"
DEFAULT_PROBES = "alonso/eval/compare/probes_academic.jsonl"
DEFAULT_REPORT = "alonso/eval/contamination_report.md"

EXCERPT_CHARS = 140


def read_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def as_messages(row):
    """DPO rows ({prompt, chosen, rejected}) are flattened to one message list: prompt + chosen + rejected, so the
    rejected replies are checked as well. Rows that already have `messages` are returned unchanged."""
    if "messages" not in row and "prompt" in row:
        return dict(row, messages=list(row["prompt"]) + list(row.get("chosen", [])) + list(row.get("rejected", [])))
    return row


def turns_of(row, roles):
    """Turn texts of a row whose role is in `roles`, with an index suffix."""
    out = []
    seen = Counter()
    for msg in row.get("messages", []):
        role = msg.get("role")
        if role in roles and msg.get("content"):
            i = seen[role]
            seen[role] += 1
            out.append((f"{row['id']}#{role}{i}", msg["content"]))
    return out


def normalize_a(text):
    """NFKC + casefold + collapse all whitespace runs to single spaces."""
    text = unicodedata.normalize("NFKC", text)
    text = text.casefold()
    return re.sub(r"\s+", " ", text).strip()


_PUNCT_TABLE = str.maketrans("", "", string.punctuation)


def normalize_b(text):
    """Stage A + strip punctuation and re-collapse whitespace."""
    text = normalize_a(text)
    return re.sub(r"\s+", " ", text.translate(_PUNCT_TABLE)).strip()


def word_ngrams(text, n):
    words = text.split()
    if len(words) < n:
        return frozenset((" ".join(words),)) if words else frozenset()
    return frozenset(tuple(words[i:i + n]) for i in range(len(words) - n + 1))


def jaccard(a, b):
    if not a or not b:
        return 0.0
    inter = len(a & b)
    if inter == 0:
        return 0.0
    return inter / len(a | b)


def excerpt(text, limit=EXCERPT_CHARS):
    text = " ".join(text.split())
    return text if len(text) <= limit else text[:limit - 1] + "…"


class ReferenceIndex:
    """Train turns, indexed once for all queries."""

    def __init__(self, train_turns, ngram_n):
        self.items = []  # (ref_key, raw_text, normalized_a_text, ngram_set)
        self.exact_raw = {}
        self.exact_a = {}
        self.exact_b = {}
        self.by_ngram = defaultdict(list)
        self.ngram_n = ngram_n
        for key, text in train_turns:
            na = normalize_a(text)
            nb = normalize_b(text)
            grams = word_ngrams(na, ngram_n)
            self.items.append((key, text, na, grams))
            self.exact_raw.setdefault(text, []).append(key)
            self.exact_a.setdefault(na, []).append(key)
            self.exact_b.setdefault(nb, []).append(key)
            for g in grams:
                self.by_ngram[g].append(len(self.items) - 1)

    def raw_hits(self, text):
        return self.exact_raw.get(text, [])

    def exact_hits(self, text):
        return self.exact_a.get(normalize_a(text), [])

    def normalized_hits(self, text):
        return self.exact_b.get(normalize_b(text), [])

    def best_jaccard(self, text):
        grams = word_ngrams(normalize_a(text), self.ngram_n)
        if not grams:
            return 0.0, None
        candidates = set()
        for g in grams:
            candidates.update(self.by_ngram.get(g, ()))
        best_score, best_key = 0.0, None
        for idx in candidates:
            key, _, _, ref_grams = self.items[idx]
            score = jaccard(grams, ref_grams)
            if score > best_score:
                best_score, best_key = score, key
        return best_score, best_key


def run_pair(name, index, eval_turns, threshold):
    """Compare one eval set against the train index; return the result dict."""
    res = {
        "name": name,
        "n_turns": len(eval_turns),
        "exact": [],
        "normalized_a": [],
        "normalized_b": [],
        "flagged": [],
        "scores": [],
        "id_collisions": [],
    }
    id_collisions = {}
    for key, text in eval_turns:
        item_id = key.split("#")[0]
        id_collisions.setdefault(item_id, []).append(key)

        # Report each train ref once per eval turn, at the first level matched.
        seen_refs = set()
        raw_keys = index.raw_hits(text)
        if raw_keys:
            res["exact"].append((key, raw_keys, text))
            seen_refs.update(raw_keys)

        a_keys = [k for k in index.exact_hits(text) if k not in seen_refs]
        if a_keys:
            res["normalized_a"].append((key, a_keys, text))
            seen_refs.update(a_keys)

        b_keys = [k for k in index.normalized_hits(text) if k not in seen_refs]
        if b_keys:
            res["normalized_b"].append((key, b_keys, text))
            seen_refs.update(b_keys)

        score, ref_key = index.best_jaccard(text)
        res["scores"].append((key, score))
        if score >= threshold:
            res["flagged"].append((key, ref_key, score, text))

    res["id_collisions"] = {
        i: ks for i, ks in id_collisions.items()
        if i in getattr(index, "train_ids", set())
    }
    scores = [s for _, s in res["scores"]]
    res["max_score"] = max(scores) if scores else 0.0
    res["buckets"] = {
        "0.0": sum(1 for s in scores if s == 0.0),
        "0.0–0.3": sum(1 for s in scores if 0.0 < s < 0.3),
        "0.3–0.5": sum(1 for s in scores if 0.3 <= s < 0.5),
        "0.5–0.7": sum(1 for s in scores if 0.5 <= s < 0.7),
        "≥0.7": sum(1 for s in scores if s >= 0.7),
    }
    return res


def fmt_pair(res, index, threshold):
    lines = []
    lines.append(f"### Train vs {res['name']}\n")
    lines.append(f"- Eval turns compared: {res['n_turns']}")
    lines.append(f"- Exact full-string matches: {len(res['exact'])}")
    lines.append(f"- Normalized-only matches, stage A (not already exact): {len(res['normalized_a'])}")
    lines.append(f"- Normalized-only matches, stage B (not caught earlier): {len(res['normalized_b'])}")
    lines.append(f"- Jaccard ≥ {threshold} flags: {len(res['flagged'])}")
    lines.append(f"- Max best-Jaccard: {res['max_score']:.3f}")
    lines.append("- Score distribution (best Jaccard per eval turn): " +
                 ", ".join(f"{k}: {v}" for k, v in res["buckets"].items()))
    lines.append(f"- Exact `id` collisions with train ids: {len(res['id_collisions'])}")
    lines.append("")

    if res["exact"]:
        lines.append("**Exact matches**\n")
        for key, ref_keys, text in res["exact"]:
            lines.append(f"- `{key}` == `{', '.join(ref_keys)}`: “{excerpt(text)}”")
        lines.append("")
    if res["normalized_a"] or res["normalized_b"]:
        lines.append("**Normalized-only matches**\n")
        for key, ref_keys, text in res["normalized_a"]:
            lines.append(f"- `{key}` ~ `{', '.join(ref_keys)}` (after NFKC/case/whitespace): “{excerpt(text)}”")
        for key, ref_keys, text in res["normalized_b"]:
            lines.append(f"- `{key}` ~ `{', '.join(ref_keys)}` (after punctuation stripping too): “{excerpt(text)}”")
        lines.append("")
    if res["flagged"]:
        lines.append(f"**Jaccard ≥ {threshold} flags**\n")
        for key, ref_key, score, text in sorted(res["flagged"], key=lambda x: -x[2]):
            lines.append(f"- `{key}` vs `{ref_key}`: Jaccard {score:.3f}: “{excerpt(text)}”")
        lines.append("")
    if not (res["exact"] or res["normalized_a"] or res["normalized_b"]
            or res["flagged"] or res["id_collisions"]):
        lines.append("No overlap found at any check level.\n")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--train", default=DEFAULT_TRAIN)
    ap.add_argument("--eval", default=DEFAULT_EVAL)
    ap.add_argument("--probes", default=DEFAULT_PROBES)
    ap.add_argument("--report", default=DEFAULT_REPORT)
    ap.add_argument("--ngram-n", type=int, default=3, help="word n-gram size (default 3)")
    ap.add_argument("--ngram-threshold", type=float, default=0.5,
                    help="Jaccard flag threshold (default 0.5)")
    args = ap.parse_args()

    train_rows = [as_messages(r) for r in read_jsonl(args.train)]
    eval_rows = read_jsonl(args.eval)
    probe_rows = read_jsonl(args.probes)

    train_user = [t for r in train_rows for t in turns_of(r, {"user"})]
    train_asst = [t for r in train_rows for t in turns_of(r, {"assistant"})]
    eval_user = [t for r in eval_rows for t in turns_of(r, {"user"})]
    probe_user = [t for r in probe_rows for t in turns_of(r, {"user"})]

    # System prompts are excluded by design; report what was compared instead.
    train_sys = sum(len(turns_of(r, {"system"})) for r in train_rows)
    eval_sys = sum(len(turns_of(r, {"system"})) for r in eval_rows)
    probe_sys = sum(len(turns_of(r, {"system"})) for r in probe_rows)

    index = ReferenceIndex(train_user + train_asst, args.ngram_n)
    index.train_ids = {r["id"] for r in train_rows}

    results = [
        run_pair("eval_prompts.jsonl", index, eval_user, args.ngram_threshold),
        run_pair("probes_academic.jsonl", index, probe_user, args.ngram_threshold),
        run_pair("eval + probes combined", index, eval_user + probe_user, args.ngram_threshold),
    ]

    summary = {
        "train_rows": len(train_rows),
        "train_user_turns": len(train_user),
        "train_assistant_turns": len(train_asst),
        "eval_rows": len(eval_rows),
        "eval_user_turns": len(eval_user),
        "probe_rows": len(probe_rows),
        "probe_user_turns": len(probe_user),
        "system_turns_excluded": {"train": train_sys, "eval": eval_sys, "probes": probe_sys},
        "ngram_n": args.ngram_n,
        "ngram_threshold": args.ngram_threshold,
    }

    # The combined run's bucket counts contain the two subsets twice; report
    # the combined exact/normalized flags as the union of unique pairs instead.
    combined = results[2]

    lines = []
    lines.append(f"# Contamination check: {Path(args.train).stem} vs eval sets")
    lines.append("")
    lines.append(f"Command: `python3 {sys.argv[0].split('/')[-1]}`"
                 f" (settings: train `{args.train}`, eval `{args.eval}`,"
                 f" probes `{args.probes}`, word n-gram n={args.ngram_n},"
                 f" Jaccard threshold {args.ngram_threshold})")
    lines.append("")
    lines.append("## Method")
    lines.append("")
    lines.append("- **Exact**: identical raw full-string turn text. Also checks"
                 " exact `id` collisions between eval/probe row ids and train row ids.")
    lines.append("- **Normalized stage A**: Unicode NFKC, casefolding, whitespace runs"
                 " collapsed to one space. Reported only where exact found nothing for"
                 " the same pair.")
    lines.append("- **Normalized stage B**: stage A plus punctuation stripped"
                 " (`string.punctuation`) and whitespace re-collapsed. Reported only"
                 " where exact and stage A found nothing for the same pair.")
    lines.append(f"- **n-gram Jaccard**: word {args.ngram_n}-grams, Jaccard ="
                 f" |A∩B| / |A∪B|; every eval/probe turn whose best Jaccard against"
                 f" any train turn is ≥ {args.ngram_threshold} is listed, with the"
                 f" train turn, the score and an excerpt. Distribution buckets are"
                 f" reported even when nothing flags.")
    lines.append("- **Excluded by design**: the shared Alonso system prompt appears"
                 " in all three files and is not counted as contamination. Only user"
                 " (learner) and assistant turns are compared. Train user AND train"
                 " assistant turns serve as references, so a train assistant reply"
                 " copied into an eval user turn (or the reverse) is caught.")
    lines.append("- Script: stdlib-only, CPU, no network, no tokens.")
    lines.append("")
    lines.append("## Data compared")
    lines.append("")
    lines.append(f"- Train: `{args.train}` — {summary['train_rows']} rows,"
                 f" {summary['train_user_turns']} user turns +"
                 f" {summary['train_assistant_turns']} assistant turns used as references")
    lines.append(f"- Eval: `{args.eval}` — {summary['eval_rows']} rows,"
                 f" {summary['eval_user_turns']} user turns compared")
    lines.append(f"- Probes: `{args.probes}` — {summary['probe_rows']} rows,"
                 f" {summary['probe_user_turns']} user turns compared")
    lines.append(f"- System turns excluded: train {train_sys}, eval {eval_sys}, probes {probe_sys}")
    lines.append("")
    lines.append("## Results")
    lines.append("")
    for res in results:
        lines.append(fmt_pair(res, index, args.ngram_threshold))
    lines.append("## Conclusion")
    lines.append("")
    total_exact = sum(len(r["exact"]) for r in results[:2])
    total_norm = sum(len(r["normalized_a"]) + len(r["normalized_b"]) for r in results[:2])
    total_flags = sum(len(r["flagged"]) for r in results[:2])
    max_score = max(r["max_score"] for r in results[:2])
    if total_exact == 0 and total_norm == 0 and total_flags == 0:
        lines.append(
            f"No overlap between the training set and either eval set: 0 exact"
            f" matches, 0 normalized-only matches, 0 turns at or above the"
            f" Jaccard threshold {args.ngram_threshold} (max best-Jaccard"
            f" {max_score:.3f}). The score distributions above show how close the"
            f" nearest train turn gets for every eval and probe turn.")
    else:
        lines.append(
            f"Overlap found against the training set: {total_exact} exact match(es),"
            f" {total_norm} normalized-only match(es), {total_flags} turn(s) at or"
            f" above Jaccard {args.ngram_threshold} (max best-Jaccard {max_score:.3f})."
            f" Every flagged pair is listed above with its train id and score; the"
            f" training rows involved must be reviewed before this dataset is used"
            f" for the submission.")
    lines.append("")

    report = "\n".join(lines)
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report, encoding="utf-8")

    print(report)
    print(f"[written] {report_path}", file=sys.stderr)
    return summary


if __name__ == "__main__":
    main()

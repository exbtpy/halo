"""Score replies to the Alonso tutoring benchmark with the unchanged rule checks of eval/eval_submit.py.

Generate replies with any stack (system prompt + first learner turn of each item, as in `messages[:2]`), write one
JSONL row per reply, then score them. Rows: {"id": "<item id>", "seed": <int>, "reply": "<text>"}.

  python3 alonso/benchmark/score.py --split main  --replies replies.jsonl --out main_scores.json
  python3 alonso/benchmark/score.py --split fresh --replies replies.jsonl --out fresh_scores.json
"""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))
import eval_submit  # noqa: E402
from compare_models import PROBE_KINDS  # noqa: E402

SPLITS = {
    "main": [ROOT / "data" / "eval_prompts.jsonl", ROOT / "eval" / "compare" / "probes_academic.jsonl"],
    "fresh": [ROOT / "eval" / "fresh" / "fresh_items.jsonl"],
}


def load_items(split):
    """Items of a split in file order; probe kinds form the `probes` group, everything else `eval`."""
    items = []
    for path in SPLITS[split]:
        with path.open(encoding="utf-8") as stream:
            for line in stream:
                if line.strip():
                    item = json.loads(line)
                    item["set"] = "probes" if item["kind"] in PROBE_KINDS else "eval"
                    items.append(item)
    return items


def load_replies(path, items):
    """Return {seed: [reply per item, in item order]}; raises unless every seed has exactly one reply per item."""
    known = {item["id"] for item in items}
    by_seed = defaultdict(dict)
    with open(path, encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            item_id, seed = row["id"], str(int(row["seed"]))
            if item_id not in known:
                raise ValueError(f"line {number}: id {item_id!r} is not in this split; check --split")
            if item_id in by_seed[seed]:
                raise ValueError(f"line {number}: second reply for id {item_id!r}, seed {seed}")
            by_seed[seed][item_id] = row["reply"]
    if not by_seed:
        raise ValueError(f"{path}: no replies")
    for seed, replies in by_seed.items():
        missing = sorted(known - set(replies))
        if missing:
            raise ValueError(f"seed {seed}: {len(missing)} items have no reply, first {missing[0]!r}")
    return {seed: [by_seed[seed][item["id"]] for item in items] for seed in sorted(by_seed, key=int)}


def score_replies(split, replies_path, name="model"):
    items = load_items(split)
    generations = load_replies(replies_path, items)
    run = {
        "model": name,
        "seeds": [int(seed) for seed in generations],
        "prompt_ids": [item["id"] for item in items],
        "generations": generations,
    }
    return eval_submit.score(run, items)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--split", choices=sorted(SPLITS), required=True)
    parser.add_argument("--replies", required=True, help="JSONL with one {id, seed, reply} row per reply")
    parser.add_argument("--name", default="model", help="label for the report")
    parser.add_argument("--out", help="also write the scores as JSON")
    args = parser.parse_args(argv)
    result = score_replies(args.split, args.replies, args.name)
    eval_submit.report(result)
    if args.out:
        Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()

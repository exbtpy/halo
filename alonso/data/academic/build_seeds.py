"""Assemble seed_dialogues.py into seeds_academic.jsonl (train_v3 row format, v0.2 system prompt verbatim).

Usage: python3 data/academic/build_seeds.py && python3 data/academic/validate.py data/academic/seeds_academic.jsonl
"""
import json
from pathlib import Path
from seed_dialogues import D
from validate import base_system

HERE = Path(__file__).resolve().parent


def sysmsg(base, level, mode=None):
    s = base + f"\n\n\nLearner level: {level}"
    return s + f"\nMode: {mode}" if mode else s


def main():
    base = base_system()
    out = HERE / 'seeds_academic.jsonl'
    with open(out, 'w', encoding='utf-8') as f:
        for d in D:
            msgs = [{'role': 'system', 'content': sysmsg(base, d['level'], d['mode'] if d['mode_line'] else None)}]
            for u, a in d['turns']:
                msgs += [{'role': 'user', 'content': u.strip()}, {'role': 'assistant', 'content': a.strip()}]
            row = {'id': d['id'], 'source': 'seed_academic_v1', 'split': 'train', 'topic_n': d['topic_n'],
                   'level': d['level'], 'mode': d['mode'], 'kind': d['kind'], 'messages': msgs}
            f.write(json.dumps(row, ensure_ascii=False) + '\n')
    print(f"wrote {len(D)} rows to {out}")


if __name__ == '__main__':
    main()

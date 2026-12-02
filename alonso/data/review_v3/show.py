"""Print sampled rows without the system prompt. Usage: python3 show.py ID [ID ...]"""
import json, sys
R = {json.loads(l)['id']: json.loads(l) for l in open('../train_v3.jsonl', encoding='utf-8')}
for i in sys.argv[1:]:
    d = R[i]; print(f"\n######## {i} | {d['mode']} | {d['level']} | {d['kind']} | topic {d['topic_n']} | modeline={'Mode:' in d['messages'][0]['content']}")
    for k, m in enumerate(d['messages'][1:], 1):
        print(f"--- [{k}] {m['role'].upper()} ({len(m['content'].split())}w)\n{m['content']}")

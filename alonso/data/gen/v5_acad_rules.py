"""Filter generated academic candidates with Copy Lead's rules 20-25 (regex for 21/25, judge for 20/22/23/24), then rebuild train_v4.
stages: build -> (modal judge) -> assemble"""
import json, sys, re, random
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
ARGSTAGE = sys.argv[1]
exec(open(str(ROOT / 'data/gen/v5_data.py')).read().split("if STAGE == 'prep':")[0].replace("STAGE = sys.argv[1]", "STAGE = 'x'"))
STAGE = ARGSTAGE
R21 = re.compile(r"\bGoogle\b|\bBing\b|\bCopilot\b|\bMicrosoft\b|\bScholar\b|\"\s+(?:Y|O)\s+\"|\*\*(?:Y|O)\*\*")
R25 = re.compile(r"claude|gemini|\bgpt|openai|anthropic|google|qwen|alibaba", re.I)
JR = """You check one tutoring dialogue (tutor "Alonso" helping a Spanish-speaking learner) against four rules. Answer each with "yes" if the dialogue complies (or the rule does not apply), "no" only if you can quote a violation.
r20) gender_neutral: If the learner's gender is not clear from their own words, the tutor avoids gendered Spanish adjectives/participles about the learner (e.g. "suenas seguro", "estás lista"); if the learner used a gendered form, matching it is fine.
r22) measured_vs_generalized: Model sentences use show/found/increased (muestra/encontró/aumentó) for what the learner's own data measured, and suggest/may (sugiere/puede) only for generalizations beyond the data.
r23) stated_role: The tutor refers to people around the learner only according to the role the learner stated (e.g. a librarian serves "los estudiantes/usuarios", not "tus alumnos"); it never assigns a role, class, team or group the learner did not mention.
r24) translated_works: If the learner will quote a translated work, the tutor says it is a translation and to cite the edition actually read, and gives no page numbers.
Output ONLY JSON: {"r20": "yes|no", "r22": "yes|no", "r23": "yes|no", "r24": "yes|no", "problem": "<quote, or empty>"}"""
if STAGE == 'build':
    acad = json.load(open('v5_acad_filtered.json'))
    V = {json.loads(l)['sid']: verdict(json.loads(l)['text']) for l in open('judge_v5_raw.jsonl')}
    rep = Counter(); keep = []
    for a in acad:
        if not ok(V.get('acad:' + a['id'])): rep['failed_v5_judge'] += 1; continue
        if R21.search(A(a)): rep['rule21_regex'] += 1; continue
        if any(R25.search(json.dumps(v)) for k, v in a.items() if k != 'messages'): rep['rule25_metadata'] += 1; continue
        keep.append(a)
    json.dump(keep, open('v5_acad_r21.json', 'w'), ensure_ascii=False)
    with open('judge_r20_prompts.jsonl', 'w') as f:
        for a in keep:
            conv = "\n\n".join(f"[{'LEARNER' if m['role']=='user' else 'TUTOR'}]\n{m['content']}" for m in a['messages'][1:])
            f.write(json.dumps({"sid": "r:" + a['id'], "messages": [{"role": "system", "content": JR}, {"role": "user", "content": conv}]}, ensure_ascii=False) + '\n')
    print(dict(rep), 'to judge', len(keep), 'specs', len({a['spec'] for a in keep}))
    json.dump(dict(rep), open('v5_acad_rules_report.json', 'w'))
else:
    keep = json.load(open('v5_acad_r21.json')); rep = Counter(json.load(open('v5_acad_rules_report.json')))
    V = {json.loads(l)['sid']: verdict(json.loads(l)['text']) for l in open('judge_r20_raw.jsonl')}
    good = []; probs = []
    for a in keep:
        v = V.get('r:' + a['id'])
        bad = [q for q in ('r20', 'r22', 'r23', 'r24') if not v or v.get(q) != 'yes']
        for q in bad: rep['judge_' + q] += 1
        if bad: probs.append((a['id'], bad, (v or {}).get('problem', '')[:150])); continue
        good.append(a)
    chosen = {}
    for a in sorted(good, key=lambda a: a['id']): chosen.setdefault(a['spec'], a)
    core = [json.loads(l) for l in open(D + 'train_v4_core.jsonl')]
    seeds = [json.loads(l) for l in open(D + 'academic/seeds_academic.jsonl')]
    target = int(0.095 * (len(core) + len(seeds)) / 0.905) - len(seeds)
    random.seed(4); gen = list(chosen.values()); random.shuffle(gen); byk = {}
    for a in gen: byk.setdefault(a['kind'], []).append(a)
    pick = []
    while len(pick) < target and any(byk.values()):
        for k in sorted(byk):
            if byk[k] and len(pick) < target: pick.append(byk[k].pop())
    for a in pick: a['id'] = a['spec']; a.pop('spec', None)
    for r in core: r['academic'] = False
    for r in seeds + pick: r['academic'] = True
    acad = seeds + pick
    with open(D + 'train_v4_academic.jsonl', 'w') as f:
        for r in acad: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    with open(D + 'train_v4_core.jsonl', 'w') as f:
        for r in core: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    final = core + acad
    with open(D + 'train_v4.jsonl', 'w') as f:
        for r in final: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    R25s = sum(bool(R25.search(json.dumps({k: v for k, v in r.items() if k != 'messages'}))) for r in final)
    rpt = json.load(open(D + 'v4_report.json'))
    rpt.update({'total': len(final), 'core': len(core), 'academic_seeds': len(seeds), 'academic_generated_added': len(pick), 'academic_share': round(len(acad) / len(final), 3),
                'academic_kinds': dict(Counter(a['kind'] for a in acad)), 'academic_generated_passing_rules20_25_specs': len(chosen),
                'academic_rules20_25_filter': dict(rep), 'academic_rules20_25_rejects': probs[:20], 'metadata_provider_name_hits': R25s,
                'modes': dict(Counter(r['mode'] for r in final)), 'english_levels': dict(Counter(r['level'] for r in final if r['mode'] == 'ENGLISH')), 'kinds': dict(Counter(r['kind'] for r in final))})
    rpt.pop('academic_seeds_kept', None); rpt.pop('academic_seeds_failed_judge', None); rpt.pop('academic_generated_passing_specs', None)
    json.dump(rpt, open(D + 'v4_report.json', 'w'), ensure_ascii=False, indent=1)
    print(json.dumps({k: rpt[k] for k in ('total', 'core', 'academic_seeds', 'academic_generated_added', 'academic_share', 'academic_kinds', 'academic_generated_passing_rules20_25_specs', 'academic_rules20_25_filter', 'metadata_provider_name_hits')}, indent=1))

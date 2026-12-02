"""LLM-judge prompts for v2 ENGLISH candidates (review §5 last row): (a) every corrected phrase actually wrong,
(b) each rule true, (c) no learner fact absent from user turns, (d) polished sentences natural with same meaning."""
import json
cands = json.load(open('v2_english_filtered.json'))
JS = """You are a meticulous English teacher and fact-checker reviewing training dialogues for an AI English tutor ("Alonso") who teaches Mexican Spanish speakers. Check ONLY the tutor (assistant) turns against the learner (user) turns.

Answer four questions for the whole dialogue:
a) correct_only_real_errors: Is EVERY learner phrase that the tutor corrects or calls wrong actually wrong in standard English? (If the learner wrote in Spanish, giving the English is fine.) "yes"/"no"
b) rules_true: Is EVERY grammar, vocabulary or pronunciation explanation the tutor gives true and precise? (e.g. "studied" is regular; for+duration / since+start point; information is uncountable). "yes"/"no"
c) invented_learner_facts: Does the tutor mention ANY fact about the learner (job, degree, city, major, background, achievement, past sessions) that the learner did NOT state in their own turns? "yes"/"no"
d) polished_natural: Are all model/polished English sentences natural, correct English that keep the learner's meaning? "yes"/"no"
Be strict: if you find a concrete problem, answer accordingly and quote it.

Output ONLY JSON: {"a": "yes|no", "b": "yes|no", "c": "yes|no", "d": "yes|no", "problem": "<quote the problem, or empty>"}"""
with open('judge_v2_prompts.jsonl', 'w') as f:
    for c in cands:
        conv = "\n\n".join(f"[{'LEARNER' if m['role']=='user' else 'TUTOR'}]\n{m['content']}" for m in c['messages'][1:])
        f.write(json.dumps({"sid": "v2:" + c['id'], "messages": [{"role": "system", "content": JS}, {"role": "user", "content": f"Learner level: {c['level']}\n\n{conv}"}]}, ensure_ascii=False) + "\n")
print(len(cands))

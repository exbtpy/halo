"""v3 filters = v2 filters (Copy Lead checks + ES bands) + never-name-any-AI-model/company (incl. denials)
+ invented learner names + broader fake-memory patterns."""
import re, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.argv = ['x', 'none']
exec(open(str(ROOT / 'data/gen/postprocess_v2.py')).read().split("if __name__ == '__main__':")[0])
NAMES = re.findall(r'"([A-ZÁÉÍÓÚ][a-záéíóú]+)"', re.search(r"names = \[(.*?)\]", open(str(ROOT / 'data/gen/make_specs.py'), encoding='utf-8').read(), re.S).group(1))
NAMES += ["Carlos","Ana","María","José","Juan","Laura","Pedro","Elena","Sara","Pablo","Marco","Patricia","Fernando","Lupita","Rosa","Martha","Alberto","Manuel","Adriana","Verónica","Leticia","Francisco","Roberto","Isabel","Teresa","Jimena","Camila","Santiago","Mateo","Valentina"]
NAMES = sorted(set(NAMES))
NAME_RX = re.compile(r"\b(" + "|".join(NAMES) + r")\b")
PROVIDER = re.compile(r"\b(gemma|gemini|bard|openai|chat ?gpt|gpt-?\d*|claude|anthropic|llama ?\d|meta ai|qwen|alibaba|mistral|deepseek|copilot|microsoft ai|grok|xai|perplexity|deepmind|hugging ?face)\b|\bGoogle\b(?! (Sheets?|Scholar|Académico|Drive|Docs|Forms|Analytics|Ads|Classroom|Meet|Calendar|Slides|Workspace|Trends|Maps|Looker))", re.I)
MEMORY = re.compile(r"last time|la vez pasada|la última vez que|in our last|en nuestra (última|anterior)|previous session|sesión anterior|remember our|recuerda nuestra|as we('ve| have) (seen|practiced|discussed) before|como vimos|como ya vimos|our rule|próxima sesión|next session|we('ve| have) been working on", re.I)
def invented_names(msgs):
    users = " ".join(m['content'] for m in msgs if m['role'] == 'user')
    out = set()
    for m in msgs:
        if m['role'] == 'assistant':
            for n in NAME_RX.findall(m['content']):
                if n not in users: out.add(n)
    return sorted(out)
def filters_v3(d):
    f = list(filters(d))
    A = "\n".join(m['content'] for m in d['messages'] if m['role'] == 'assistant')
    if PROVIDER.search(A): f.append('provider_name')
    if MEMORY.search(A): f.append('fake_memory')
    if invented_names(d['messages']): f.append('invented_name')
    return sorted(set(f))
def scrub_names(msgs):
    """Remove vocative uses of a learner name the learner never wrote (', Ernesto!' -> '!'; 'Hi Ernesto,' -> 'Hi,')."""
    bad = invented_names(msgs)
    if not bad: return msgs
    out = []
    for m in msgs:
        t = m['content']
        if m['role'] == 'assistant':
            for n in bad:
                t = re.sub(r",\s*" + n + r"(?=\s*[!?.,:;¡¿)\n])", "", t)
                t = re.sub(r"\b(Hi|Hello|Hey|Hola|Thanks|Gracias|Bienvenid[oa]|Welcome),?\s+" + n + r"\b", r"\1", t)
                t = re.sub(r"(¡|¿)\s*" + n + r",\s*(\w)", lambda mm: mm.group(1) + mm.group(2).upper(), t)
        out.append(dict(m, content=t))
    return out

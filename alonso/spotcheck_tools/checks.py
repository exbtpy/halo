import json,re,sys
from esratio import es_pct, words
SPAIN=r"\b(vosotros|vosotras|vuestr[oa]s?|ordenador(es)?|coger|cogí|coges|vale[,.!]|móvil(es)?|zumo|gafas|aparcar|chaval|guay|mola|probemos a|probar a|conducir)\b"
SLANG=r"\b(chamba|neta|güey|guey|wey|chido|chida|órale|padrísimo|qué padre|cuate|naco)\b"
MODEL=r"\b(gemini|gpt-?\d*|chatgpt|openai|claude|anthropic|meta llama|llama ?\d|gemma|qwen|mistral)\b"
META=r"sound more (A1|A2|B1|B2)|(A1|A2|B1|B2)\+? level|\b(B1/B2|A1|A2|B1|B2)\b.*\b(level|nivel)\b|\b(level|nivel)\s+(A1|A2|B1|B2)\b|since you are (A1|A2|B1|B2)|as we('ve| have) seen before|our rule for|como vimos antes|nuestra próxima sesión"
EMO=re.compile('[\U0001F300-\U0001FAFF\u2600-\u27BF]')
LIM={'ENGLISH':120,'STUDY':180,'GUIDE':180}
def check(d):
    issues=[]
    for i,m in enumerate(d['messages']):
        if m['role']!='assistant': continue
        t=m['content']; w=len(t.split())
        if w>LIM.get(d['mode'],120): issues.append(f"t{i}:len{w}")
        if len(EMO.findall(t))>1: issues.append(f"t{i}:emoji")
        for nm,rx in (('spain',SPAIN),('slang',SLANG),('model',MODEL),('meta',META)):
            for mm in re.finditer(rx,t,re.I): issues.append(f"t{i}:{nm}:{mm.group(0)}")
        if d['mode']=='ENGLISH':
            n=len(re.findall(r'(?m)^\s*[-•]\s+\*\*',t)); 
            if n>2: issues.append(f"t{i}:corr{n}")
    return issues
if __name__=='__main__':
    for l in open(sys.argv[1]):
        d=json.loads(l); iss=check(d)
        if iss or len(sys.argv)<3: print(d['id'],d['level'],d['mode'],iss)

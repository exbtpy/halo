import json,re,sys
ES=set("""el la los las un una unos unas de del al y o que en es son por para con sin se su sus tu tus te ti mi mis me lo le les como más muy pero si sí no ya también aquí eso esto esta este estas estos esa ese porque cuando donde qué cómo cuál quién hay ser estar está están tiene tienes puedes puede quieres hacer dice decir va vas usa usar algo bien otra otro otras otros cada todo todos toda nos ahora antes después mejor bueno buena hola gracias claro dime cuéntame escribe intenta fíjate recuerda ejemplo significa palabra palabras frase oración inglés español tienes hoy vamos muy entonces así pregunta respuesta también sobre entre hasta desde mucho poco""".split())
EN=set("""the a an and or of to in on at for with without is are was were be been am i you he she it we they my your his her our their this that these those what how why when where which who do does did can could would should will have has had not no yes very but if so just also here there there's it's i'm you're let's try write tell me about more good great nice say said like from as by up out into than then now today next one two first time sentence word words example""".split())
def words(t): return re.findall(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ']+",t)
def seg_lang(seg):
    ws=[w.lower() for w in words(seg)]
    if not ws: return None,0
    es=sum(w in ES for w in ws)+2*sum(bool(re.search('[áéíóúñ¿¡]',w)) for w in ws)+ (2 if re.search('[¿¡]',seg) else 0)
    en=sum(w in EN for w in ws)
    if es==en==0: return None,len(ws)
    return ('es' if es>en else 'en'),len(ws)
def es_pct(text):
    # split into segments on newlines, sentence ends, bold markers, quotes, parentheses, colons, dashes
    segs=re.split(r"\n|(?<=[.!?])\s+|\*\*|\"|“|”|\(|\)|:\s|—| = | - ",text)
    es=en=0
    for s in segs:
        l,n=seg_lang(s)
        if l=='es': es+=n
        elif l=='en': en+=n
    return round(100*es/max(1,es+en))
if __name__=="__main__":
    for l in open(sys.argv[1]):
        d=json.loads(l)
        a=[m['content'] for m in d['messages'] if m['role']=='assistant']
        per=[es_pct(x) for x in a]
        allw=sum(len(words(x)) for x in a)
        w=sum(es_pct(x)*len(words(x)) for x in a)/max(1,allw)
        print(d['id'],d['level'],d['mode'],d['kind'],'ES%',round(w),'per-turn',per,'maxwords',max(len(x.split()) for x in a))

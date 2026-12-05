"""OpenRouter chat wrapper for the DPO v6 data job: on-disk cache, per-call cost log, hard spend cap.

Cache: cache.jsonl (key = sha1 of model + messages + params). Cost log: cost_log.jsonl (cache hits cost nothing and are not logged).
Cap: CAP_USD (default 3.00). Once the logged total reaches the cap, every new call raises SpendCap.
"""
import hashlib, json, os, threading, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
LOG, CACHE = os.path.join(HERE, 'cost_log.jsonl'), os.path.join(HERE, 'cache.jsonl')
CAP_USD = float(os.environ.get('DPO_V6_CAP_USD', '3.00'))
_lock = threading.Lock()
_cache = {}
if os.path.exists(CACHE):
    for line in open(CACHE, encoding='utf-8'):
        try:
            r = json.loads(line); _cache[r['key']] = r['text']
        except Exception:
            pass


class SpendCap(RuntimeError):
    pass


def spent():
    if not os.path.exists(LOG):
        return 0.0
    return sum((json.loads(l).get('cost') or 0.0) for l in open(LOG) if l.strip())


def chat(model, messages, max_tokens=2000, temperature=0.7, tag='', effort='low'):
    key = hashlib.sha1(json.dumps([model, messages, max_tokens, temperature, effort], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    with _lock:
        if key in _cache:
            return _cache[key]
        if spent() >= CAP_USD:
            raise SpendCap(f'spend cap ${CAP_USD:.2f} reached')
    body = {'model': model, 'messages': messages, 'max_tokens': max_tokens, 'temperature': temperature, 'usage': {'include': True}}
    if effort:
        body['reasoning'] = {'effort': effort}
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request('https://openrouter.ai/api/v1/chat/completions', data=json.dumps(body).encode(),
                                         headers={'Authorization': 'Bearer ' + os.environ['OPENROUTER_API_KEY'], 'Content-Type': 'application/json'})
            r = json.load(urllib.request.urlopen(req, timeout=240))
            u = r.get('usage', {})
            text = r['choices'][0]['message']['content']
            with _lock:
                with open(LOG, 'a') as f:
                    f.write(json.dumps({'tag': tag, 'model': model, 'cost': u.get('cost'), 'in': u.get('prompt_tokens'), 'out': u.get('completion_tokens')}) + '\n')
                if text:
                    with open(CACHE, 'a', encoding='utf-8') as f:
                        f.write(json.dumps({'key': key, 'text': text}, ensure_ascii=False) + '\n')
                    _cache[key] = text
            return text
        except Exception as e:
            last = e.read().decode()[:300] if hasattr(e, 'read') else str(e)
            time.sleep(4 * (attempt + 1))
    print('call failed:', model, tag, last)
    return None

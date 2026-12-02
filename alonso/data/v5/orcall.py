import os, json, time, urllib.request
KEY = os.environ['OPENROUTER_API_KEY']
LOG = os.path.join(os.path.dirname(__file__), 'cost_log.jsonl')
def chat(model, messages, max_tokens=6000, temperature=0.8, tag=''):
    body = {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": temperature,
            "usage": {"include": True}, "reasoning": {"effort": "low"}}
    for a in range(3):
        try:
            req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", data=json.dumps(body).encode(),
                headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
            r = json.load(urllib.request.urlopen(req, timeout=300))
            u = r.get('usage', {})
            with open(LOG, 'a') as f: f.write(json.dumps({"tag": tag, "model": model, "cost": u.get('cost'), "in": u.get('prompt_tokens'), "out": u.get('completion_tokens')}) + "\n")
            return r['choices'][0]['message']['content']
        except Exception as e:
            err = e.read().decode()[:300] if hasattr(e, 'read') else str(e)
            print('retry', a, err); time.sleep(5 * (a + 1))
    return None
if __name__ == '__main__':
    import sys
    print(chat(sys.argv[1], [{"role": "user", "content": "Say hi in 3 words."}], max_tokens=20, tag='test'))

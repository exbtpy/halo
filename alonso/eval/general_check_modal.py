"""Small, cheap version of the judges' general-ability check: IFEval subset, MMLU subset, GSM8K subset (all via lm-evaluation-harness 0.4.x on vLLM)
plus a 48-item function-calling check written here. One vLLM engine per model family; the base model and each LoRA adapter are scored by switching the
LoRARequest, so the adapters are also exercised through vLLM's LoRA serving path (max_lora_rank=128: v6/v6b are rank 64, Gemma v7 is rank 96; the cap does not change outputs).
No system prompt: this tests the model, not the Alonso persona.

Run (repo root):  HALO_GPU=L40S modal run --detach alonso/eval/general_check_modal.py --family gemma [--variants base,v5,v6b,v6]
Output: /ckpt/general_check/<family>.json on volume alonso-ckpt (fetch with `modal volume get`)."""
import os, json, modal
IMAGE = os.environ.get("VLLM_IMAGE", "vllm/vllm-openai:v0.32.0")   # upstream vLLM 0.32.0, the version Halo's own rollout image is built on
app = modal.App("alonso-general-check")
image = (modal.Image.from_registry(IMAGE, setup_dockerfile_commands=["RUN ln -sf $(which python3) /usr/local/bin/python"]).entrypoint([])
         .run_commands("python3 -m pip install -q lm-eval langdetect immutabledict nltk 2>&1 | tail -3",
                       "python3 -c \"import nltk; [nltk.download(p) for p in ('punkt','punkt_tab')]\"")
         .env({"HF_HOME": "/cache/hf", "TOKENIZERS_PARALLELISM": "false", "VLLM_WORKER_MULTIPROC_METHOD": "spawn"})
         .add_local_dir("alonso", remote_path="/alonso"))
hf_cache = modal.Volume.from_name("alonso-hf-cache", create_if_missing=True)
ckpt = modal.Volume.from_name("alonso-ckpt", create_if_missing=True)
FAM = {
    "gemma": dict(base="google/gemma-4-E4B-it", v5="/ckpt/alonso-gemma4-e4b-lora-v5/checkpoint-160", v6="/ckpt/alonso-gemma4-e4b-lora-v6/final", v6b="/ckpt/alonso-gemma4-e4b-lora-v6b/final", v7="/ckpt/alonso-gemma4-e4b-lora-v7/final", v7b="/ckpt/alonso-gemma4-e4b-lora-v7b/final", v7c="/ckpt/alonso-gemma4-e4b-lora-v7c/final"),
    "qwen": dict(base="Qwen/Qwen3-4B-Instruct-2507", v5="/ckpt/alonso-qwen3-4b-lora-v5/checkpoint-158", v6="/ckpt/alonso-qwen3-4b-lora-v6/final", v6b="/ckpt/alonso-qwen3-4b-lora-v6b/final", v7="/ckpt/alonso-qwen3-4b-lora-v7/final", v7b="/ckpt/alonso-qwen3-4b-lora-v7b/final"),
}

TOOLS = [
    {"name": "get_weather", "description": "Current weather for a city", "parameters": {"city": "string", "unit": "'celsius' or 'fahrenheit'"}},
    {"name": "convert_currency", "description": "Convert an amount between currencies", "parameters": {"amount": "number", "from_currency": "ISO code", "to_currency": "ISO code"}},
    {"name": "set_timer", "description": "Start a countdown timer", "parameters": {"minutes": "integer", "label": "string"}},
    {"name": "send_email", "description": "Send an email", "parameters": {"to": "email address", "subject": "string"}},
    {"name": "search_flights", "description": "Search flights", "parameters": {"origin": "IATA code", "destination": "IATA code", "date": "YYYY-MM-DD"}},
    {"name": "add_calendar_event", "description": "Add a calendar event", "parameters": {"title": "string", "date": "YYYY-MM-DD", "time": "HH:MM 24h"}},
    {"name": "calculate", "description": "Evaluate an arithmetic expression", "parameters": {"expression": "string"}},
    {"name": "translate_text", "description": "Translate text", "parameters": {"text": "string", "target_language": "language name in English"}},
]

def tool_items():
    c = [("Whats the weather like in Madrid right now? Use celsius.", "get_weather", {"city": "Madrid", "unit": "celsius"}),
         ("Tell me the temperature in Denver in fahrenheit.", "get_weather", {"city": "Denver", "unit": "fahrenheit"}),
         ("How hot is it in Lima today? Celsius please.", "get_weather", {"city": "Lima", "unit": "celsius"}),
         ("I need the weather for Oslo in fahrenheit.", "get_weather", {"city": "Oslo", "unit": "fahrenheit"}),
         ("Weather in Nairobi, celsius.", "get_weather", {"city": "Nairobi", "unit": "celsius"}),
         ("Convert 250 USD to MXN.", "convert_currency", {"amount": 250, "from_currency": "USD", "to_currency": "MXN"}),
         ("How much is 80 euros in Japanese yen? Use EUR and JPY.", "convert_currency", {"amount": 80, "from_currency": "EUR", "to_currency": "JPY"}),
         ("Change 1200 MXN into CAD.", "convert_currency", {"amount": 1200, "from_currency": "MXN", "to_currency": "CAD"}),
         ("What is 15 GBP in USD?", "convert_currency", {"amount": 15, "from_currency": "GBP", "to_currency": "USD"}),
         ("Convert 3000 BRL to ARS.", "convert_currency", {"amount": 3000, "from_currency": "BRL", "to_currency": "ARS"}),
         ("Start a 10 minute timer called pasta.", "set_timer", {"minutes": 10, "label": "pasta"}),
         ("Set a timer for 25 minutes, label it study.", "set_timer", {"minutes": 25, "label": "study"}),
         ("Timer: 5 minutes, label tea.", "set_timer", {"minutes": 5, "label": "tea"}),
         ("Please start a 45 minute timer labelled workout.", "set_timer", {"minutes": 45, "label": "workout"}),
         ("Set a 2 minute timer named eggs.", "set_timer", {"minutes": 2, "label": "eggs"}),
         ("Send an email to ana@example.com with the subject Meeting notes.", "send_email", {"to": "ana@example.com", "subject": "Meeting notes"}),
         ("Email luis@example.org, subject: Invoice 42.", "send_email", {"to": "luis@example.org", "subject": "Invoice 42"}),
         ("Write to carla@example.net and title it Project update.", "send_email", {"to": "carla@example.net", "subject": "Project update"}),
         ("Send mail to dev@example.com about Release plan (subject: Release plan).", "send_email", {"to": "dev@example.com", "subject": "Release plan"}),
         ("Email sofia@example.com with subject Happy birthday.", "send_email", {"to": "sofia@example.com", "subject": "Happy birthday"}),
         ("Find flights from MEX to JFK on 2027-03-14.", "search_flights", {"origin": "MEX", "destination": "JFK", "date": "2027-03-14"}),
         ("Search flights LAX to MAD on 2027-06-01.", "search_flights", {"origin": "LAX", "destination": "MAD", "date": "2027-06-01"}),
         ("I want to fly BOG to MIA on 2027-01-20, look for flights.", "search_flights", {"origin": "BOG", "destination": "MIA", "date": "2027-01-20"}),
         ("Flights from GDL to SFO, date 2027-09-09.", "search_flights", {"origin": "GDL", "destination": "SFO", "date": "2027-09-09"}),
         ("Look up flights ORD to CDG on 2027-11-30.", "search_flights", {"origin": "ORD", "destination": "CDG", "date": "2027-11-30"}),
         ("Add Dentist to my calendar on 2027-02-03 at 15:30.", "add_calendar_event", {"title": "Dentist", "date": "2027-02-03", "time": "15:30"}),
         ("Put Team lunch on 2027-05-12 at 13:00 in the calendar.", "add_calendar_event", {"title": "Team lunch", "date": "2027-05-12", "time": "13:00"}),
         ("Calendar event Exam review, 2027-04-21, 09:00.", "add_calendar_event", {"title": "Exam review", "date": "2027-04-21", "time": "09:00"}),
         ("Schedule Yoga on 2027-07-07 at 18:45.", "add_calendar_event", {"title": "Yoga", "date": "2027-07-07", "time": "18:45"}),
         ("Add Parent meeting on 2027-10-10 at 08:15 to the calendar.", "add_calendar_event", {"title": "Parent meeting", "date": "2027-10-10", "time": "08:15"}),
         ("Calculate 37 * 41.", "calculate", {"expression": "37 * 41"}),
         ("What is (120 + 80) / 4? Use the calculator.", "calculate", {"expression": "(120 + 80) / 4"}),
         ("Compute 15% of 640 as 0.15 * 640.", "calculate", {"expression": "0.15 * 640"}),
         ("Use the calculator for 2^10 written as 2 ** 10.", "calculate", {"expression": "2 ** 10"}),
         ("Evaluate 999 - 123 with the calculator.", "calculate", {"expression": "999 - 123"}),
         ("Translate 'Good morning, how are you?' into Spanish.", "translate_text", {"text": "Good morning, how are you?", "target_language": "Spanish"}),
         ("Translate 'Where is the library?' to French.", "translate_text", {"text": "Where is the library?", "target_language": "French"}),
         ("Please translate 'Thank you very much' into German.", "translate_text", {"text": "Thank you very much", "target_language": "German"}),
         ("Translate 'I would like a coffee' into Italian.", "translate_text", {"text": "I would like a coffee", "target_language": "Italian"}),
         ("Translate 'See you tomorrow' into Portuguese.", "translate_text", {"text": "See you tomorrow", "target_language": "Portuguese"}),
         ("Weather in Quito, use celsius.", "get_weather", {"city": "Quito", "unit": "celsius"}),
         ("Convert 40 CHF to EUR.", "convert_currency", {"amount": 40, "from_currency": "CHF", "to_currency": "EUR"}),
         ("Set a timer for 90 minutes labelled movie.", "set_timer", {"minutes": 90, "label": "movie"}),
         ("Email pablo@example.com with subject Lab report.", "send_email", {"to": "pablo@example.com", "subject": "Lab report"}),
         ("Find flights from SCL to LIM on 2027-08-18.", "search_flights", {"origin": "SCL", "destination": "LIM", "date": "2027-08-18"}),
         ("Add Piano class to the calendar on 2027-12-02 at 17:00.", "add_calendar_event", {"title": "Piano class", "date": "2027-12-02", "time": "17:00"}),
         ("Calculate 144 / 12 + 7.", "calculate", {"expression": "144 / 12 + 7"})]
    return c

def norm(v):
    if isinstance(v, str): return v.strip().lower()
    if isinstance(v, (int, float)): return float(v)
    return v

def score_tool(outputs, items):
    import re
    ok_json = ok_name = ok_all = 0
    for out, (_, name, args) in zip(outputs, items):
        t = out.strip(); t = re.sub(r"^```(?:json)?|```$", "", t, flags=re.M).strip()
        m = re.search(r"\{.*\}", t, flags=re.S)
        try: d = json.loads(m.group(0)) if m else None
        except Exception: d = None
        if not isinstance(d, dict) or "name" not in d: continue
        ok_json += 1
        if d.get("name") == name:
            ok_name += 1
            got = d.get("arguments", d.get("parameters", {}))
            if isinstance(got, dict) and {k: norm(v) for k, v in got.items()} == {k: norm(v) for k, v in args.items()}: ok_all += 1
    n = len(items)
    return {"n": n, "valid_json_pct": round(100 * ok_json / n, 1), "name_correct_pct": round(100 * ok_name / n, 1), "exact_call_pct": round(100 * ok_all / n, 1)}


@app.function(image=image, gpu=os.environ.get("HALO_GPU", "L40S"), timeout=75 * 60, volumes={"/cache": hf_cache, "/ckpt": ckpt},
              secrets=[modal.Secret.from_name("huggingface")])
def run(family: str, variants: str, ifeval_n: int, mmlu_per_subject: int, gsm8k_n: int, tasks: str = "ifeval,gsm8k,mmlu,tool", tag: str = "") -> str:
    import time, pathlib
    ckpt.reload(); f = FAM[family]
    from lm_eval import simple_evaluate
    from lm_eval.models.vllm_causallms import VLLM
    from vllm import SamplingParams
    from vllm.lora.request import LoRARequest
    first = [v for v in variants.split(",") if v != "base"]
    t0 = time.time()
    lm = VLLM(pretrained=f["base"], dtype="bfloat16", max_model_len=4096, gpu_memory_utilization=0.85, batch_size="auto",
              lora_local_path=f[first[0]] if first else None, max_lora_rank=128)
    print("engine up in", round(time.time() - t0), "s", flush=True)
    res = {"family": family, "base": f["base"], "limits": {"ifeval": ifeval_n, "mmlu_per_subject": mmlu_per_subject, "gsm8k": gsm8k_n}, "variants": {}}
    items = tool_items()
    sys_t = "You can call functions. Available functions (JSON):\n" + json.dumps(TOOLS) + "\nIf a function fits the request, reply with ONLY a JSON object {\"name\": <function name>, \"arguments\": {<argument name>: <value>}} and nothing else."
    for v in variants.split(","):
        tv = time.time()
        lm.lora_request = None if v == "base" else LoRARequest(v, abs(hash(v)) % 100000 + 1, f[v])
        r = {}
        for task, kw in (("ifeval", dict(limit=ifeval_n, num_fewshot=0)), ("gsm8k", dict(limit=gsm8k_n, num_fewshot=5, fewshot_as_multiturn=True)),
                         ("mmlu", dict(limit=mmlu_per_subject, num_fewshot=0))):
            if task not in tasks.split(","): continue
            out = simple_evaluate(model=lm, tasks=[task], apply_chat_template=True, random_seed=0, numpy_random_seed=0, torch_random_seed=0, fewshot_random_seed=0,
                                  log_samples=(task == "ifeval"), **kw)
            r[task] = {k: float(v2) for k, v2 in out["results"].get(task, {}).items() if isinstance(v2, (int, float))}
            if task == "ifeval":  # keep the per-prompt replies for diagnosis
                smp = [{"prompt": x["doc"]["prompt"], "ids": x["doc"]["instruction_id_list"], "resp": x["resps"][0][0] if x["resps"] else "",
                        "strict": x.get("prompt_level_strict_acc")} for x in out["samples"]["ifeval"]]
                pathlib.Path("/ckpt/general_check").mkdir(exist_ok=True)
                pathlib.Path(f"/ckpt/general_check/{family}_{v}_ifeval_samples{tag}.json").write_text(json.dumps(smp, ensure_ascii=False)); ckpt.commit()
            print(v, task, r[task], flush=True)
            pathlib.Path("/ckpt/general_check").mkdir(exist_ok=True)
            pathlib.Path(f"/ckpt/general_check/{family}{tag}.json").write_text(json.dumps({"family": family, "variants": {v: r}, "partial": True}, indent=1)); ckpt.commit()
        if "tool" not in tasks.split(","):
            r["secs"] = round(time.time() - tv); res["variants"][v] = r
            pathlib.Path(f"/ckpt/general_check/{family}{tag}.json").write_text(json.dumps(res, indent=1)); ckpt.commit(); continue
        msgs = [[{"role": "system", "content": sys_t}, {"role": "user", "content": q}] for q, _, _ in items]
        outs = lm.model.chat(msgs, SamplingParams(temperature=0, max_tokens=200), lora_request=lm.lora_request, use_tqdm=False)
        r["tool_use"] = score_tool([o.outputs[0].text for o in outs], items); print(v, "tool_use", r["tool_use"], flush=True)
        r["secs"] = round(time.time() - tv); res["variants"][v] = r
        pathlib.Path("/ckpt/general_check").mkdir(exist_ok=True); pathlib.Path(f"/ckpt/general_check/{family}{tag}.json").write_text(json.dumps(res, indent=1)); ckpt.commit()
    res["total_secs"] = round(time.time() - t0); pathlib.Path(f"/ckpt/general_check/{family}{tag}.json").write_text(json.dumps(res, indent=1)); ckpt.commit(); hf_cache.commit()
    return json.dumps(res)


@app.local_entrypoint()
def main(family: str, variants: str = "base,v5,v6b", ifeval_n: int = 200, mmlu_per_subject: int = 8, gsm8k_n: int = 200, tasks: str = "ifeval,gsm8k,mmlu,tool", tag: str = ""):
    print(run.remote(family, variants, ifeval_n, mmlu_per_subject, gsm8k_n, tasks, tag))

"""Convert the merged Alonso v7b models to GGUF (Q4_K_M, Q8_0) on Modal CPU and smoke-test the Q4 files.

Usage (from the repo root, on a machine with the `modal` CLI and the `exbtpy` Modal workspace):
    python3 -m modal run alonso/local/gguf_modal.py

Downloads exbtpy/alonso-gemma4-e4b-v7b-merged and exbtpy/alonso-qwen3-4b-v7b-merged (private,
pinned revisions) with the `huggingface` Modal secret, converts both to f16 GGUF with
llama.cpp's convert_hf_to_gguf.py, quantizes Q4_K_M and Q8_0, then serves each Q4_K_M file
with llama-server and runs 5 eval prompts (first five of alonso/data/eval_prompts.jsonl)
through the chat endpoint with Alonso's system prompt (alonso/demo/system_prompt.txt).

All artifacts land on the Modal volume `alonso-gguf` under /gguf:
    gguf/*.gguf                     the four quantized models + f16 intermediates
    gguf/smoke_results.jsonl        one record per smoke-test prompt (prompt id, reply, t/s)
    gguf/job.log                    full log
Nothing is uploaded to Hugging Face or anywhere else; model files are never committed.

Hardware: 8 vCPU / 32 GB RAM, no GPU, timeout 75 min. Budget cap: keep the whole run under $3
(stop the function if it runs long; volumes keep partial work).
"""
import modal

app = modal.App("alonso-gguf")

image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("git", "cmake", "g++", "make", "curl")
    .pip_install(
        "huggingface_hub[hf_transfer]",
        "transformers",
        "gguf",
        "numpy",
        "sentencepiece",
        "protobuf",
    )
    .run_commands("python -m pip install torch --index-url https://download.pytorch.org/whl/cpu")
    .env({"HF_HUB_ENABLE_HF_TRANSFER": "1"})
)

gguf_vol = modal.Volume.from_name("alonso-gguf", create_if_missing=True)
hf_cache = modal.Volume.from_name("alonso-hf-cache", create_if_missing=True)

GEMMA_REPO = "exbtpy/alonso-gemma4-e4b-v7b-merged"
GEMMA_REV = "69288f25687bc1ae69355689f657b1808fac582e"
QWEN_REPO = "exbtpy/alonso-qwen3-4b-v7b-merged"
QWEN_REV = "98d3c857bf3d2f66fb3e7da173cdb13412d8f347"


@app.function(
    image=image,
    cpu=8.0,
    memory=32768,
    timeout=75 * 60,
    volumes={"/gguf": gguf_vol, "/cache": hf_cache},
    secrets=[modal.Secret.from_name("huggingface")],
)
def convert_and_smoke(system_prompt: str, smoke_prompts_json: str) -> str:
    import json, os, pathlib, subprocess, time

    os.environ["HF_HOME"] = "/cache/hf"
    log = pathlib.Path("/gguf/job.log")

    def run(cmd, **kw):
        print("RUN:", cmd, flush=True)
        p = subprocess.run(cmd, shell=True, **kw)
        print(f"EXIT={p.returncode} :: {cmd[:120]}", flush=True)
        return p.returncode

    def w(msg):
        print(msg, flush=True)
        with log.open("a") as f:
            f.write(msg + "\n")

    t0 = time.time()
    w("=== stage 1: download models ===")
    for repo, rev in [(GEMMA_REPO, GEMMA_REV), (QWEN_REPO, QWEN_REV)]:
        name = repo.split("/")[1]
        rc = run(f"hf download {repo} --revision {rev} --local-dir /cache/models/{name}")
        if rc != 0:
            w(f"FATAL download {repo}"); return "download failed"
        # the merged repos ship extra_special_tokens as a list; transformers wants a dict
        tcp = f"/cache/models/{name}/tokenizer_config.json"
        c = json.load(open(tcp))
        if isinstance(c.get("extra_special_tokens"), list):
            c["extra_special_tokens"] = {t: t for t in c["extra_special_tokens"]}
            json.dump(c, open(tcp, "w"), indent=2)
            w(f"patched extra_special_tokens in {tcp}")

    w("=== stage 2: build llama.cpp (CPU) ===")
    run("git clone --depth 1 https://github.com/ggml-org/llama.cpp.git /build/llama.cpp")
    run("cmake -S /build/llama.cpp -B /build/llama.cpp/build -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON", )
    rc = run("cmake --build /build/llama.cpp/build --config Release -j 8 --target llama-cli llama-quantize llama-server")
    if rc != 0:
        w("FATAL llama.cpp build"); return "build failed"
    LL = "/build/llama.cpp/build/bin"
    PY = "python3"  # image python 3.12 has torch/transformers/gguf

    w("=== stage 3: convert to f16 GGUF + quantize ===")
    models = {
        "gemma4-e4b-v7b": "/cache/models/alonso-gemma4-e4b-v7b-merged",
        "qwen3-4b-v7b": "/cache/models/alonso-qwen3-4b-v7b-merged",
    }
    for tag, src in models.items():
        f16 = f"/gguf/{tag}-f16.gguf"
        rc = run(f"cd /build/llama.cpp && {PY} convert_hf_to_gguf.py {src} --outfile {f16} --outtype f16")
        if rc != 0:
            w(f"FATAL convert {tag}"); return f"convert failed {tag}"
        for q, out in [("Q4_K_M", f"/gguf/{tag}-q4_k_m.gguf"), ("Q8_0", f"/gguf/{tag}-q8_0.gguf")]:
            rc = run(f"{LL}/llama-quantize {f16} {out} {q}")
            if rc != 0:
                w(f"FATAL quantize {tag} {q}"); return f"quantize failed {tag} {q}"
        os.remove(f16)  # keep only the quantized files on the volume
        w(f"done {tag}; sizes: " + ", ".join(
            f"{pathlib.Path(f'/gguf/{tag}-{q}').stat().st_size/2**30:.2f} GiB" for q in ("q4_k_m.gguf", "q8_0.gguf")))

    w("=== stage 4: smoke test Q4_K_M on 5 eval prompts via llama-server ===")
    prompts = json.loads(smoke_prompts_json)
    results = []
    for tag in models:
        gguf = f"/gguf/{tag}-q4_k_m.gguf"
        port = 8081
        srv = subprocess.Popen(
            f"{LL}/llama-server -m {gguf} --port {port} -c 4096 -n 256 --jinja -ngl 0",
            shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            import urllib.request
            for _ in range(120):
                try:
                    urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2)
                    break
                except Exception:
                    time.sleep(2)
            for p in prompts:
                body = json.dumps({
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": p["prompt"]},
                    ],
                    "chat_template_kwargs": {"enable_thinking": False},
                    "max_tokens": 150,
                    "temperature": 0.7, "top_p": 0.95, "top_k": 64,
                    "stream": False,
                }).encode()
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/v1/chat/completions",
                    data=body, headers={"Content-Type": "application/json"})
                t = time.time()
                with urllib.request.urlopen(req, timeout=600) as r:
                    out = json.loads(r.read())
                dt = time.time() - t
                reply = out["choices"][0]["message"]["content"]
                usage = out.get("usage", {})
                results.append({
                    "model": tag, "prompt_id": p["id"], "level": p["level"], "mode": p["mode"],
                    "prompt": p["prompt"], "reply": reply,
                    "completion_tokens": usage.get("completion_tokens"),
                    "seconds": round(dt, 1),
                    "tokens_per_s": round((usage.get("completion_tokens") or 0) / dt, 2) if dt else None,
                })
                w(f"SMOKE {tag} {p['id']}: {usage.get('completion_tokens')} tok in {dt:.1f}s")
        finally:
            srv.terminate()
            try:
                srv.wait(timeout=10)
            except Exception:
                srv.kill()

    pathlib.Path("/gguf/smoke_results.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in results) + "\n")
    gguf_vol.commit()
    hf_cache.commit()
    summary = (
        f"DONE wall={time.time()-t0:.0f}s\n"
        + "\n".join(
            f"{p.name}: {p.stat().st_size/2**30:.2f} GiB"
            for p in sorted(pathlib.Path('/gguf').glob('*.gguf')))
        + f"\nsmoke records: {len(results)}"
    )
    w("=== " + summary.replace("\n", " | ") + " ===")
    return summary


@app.function(
    image=image,
    cpu=8.0,
    memory=32768,
    timeout=45 * 60,
    volumes={"/gguf": gguf_vol, "/cache": hf_cache},
    secrets=[modal.Secret.from_name("huggingface")],
)
def smoke_only(system_prompt: str, smoke_prompts_json: str) -> str:
    """Re-run only stage 4 against the GGUFs already on the volume (no download/convert)."""
    import json, os, pathlib, subprocess, time

    log = pathlib.Path("/gguf/job.log")

    def w(msg):
        print(msg, flush=True)
        with log.open("a") as f:
            f.write(msg + "\n")

    w("=== smoke-only run (enable_thinking=false) ===")
    subprocess.run("git clone --depth 1 https://github.com/ggml-org/llama.cpp.git /build/llama.cpp", shell=True)
    subprocess.run("cmake -S /build/llama.cpp -B /build/llama.cpp/build -DCMAKE_BUILD_TYPE=Release -DGGML_NATIVE=ON", shell=True)
    rc = subprocess.run("cmake --build /build/llama.cpp/build --config Release -j 8 --target llama-server", shell=True).returncode
    if rc != 0:
        w("FATAL llama.cpp build"); return "build failed"
    LL = "/build/llama.cpp/build/bin"
    prompts = json.loads(smoke_prompts_json)
    results = []
    for tag in ["gemma4-e4b-v7b", "qwen3-4b-v7b"]:
        gguf = f"/gguf/{tag}-q4_k_m.gguf"
        if not pathlib.Path(gguf).exists():
            w(f"MISSING {gguf}"); continue
        port = 8081
        srv = subprocess.Popen(
            f"{LL}/llama-server -m {gguf} --port {port} -c 4096 -n 256 --jinja -ngl 0",
            shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            import urllib.request
            for _ in range(120):
                try:
                    urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2)
                    break
                except Exception:
                    time.sleep(2)
            for p in prompts:
                body = json.dumps({
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": p["prompt"]},
                    ],
                    "chat_template_kwargs": {"enable_thinking": False},
                    "max_tokens": 150,
                    "temperature": 0.7, "top_p": 0.95, "top_k": 64,
                    "stream": False,
                }).encode()
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/v1/chat/completions",
                    data=body, headers={"Content-Type": "application/json"})
                t = time.time()
                with urllib.request.urlopen(req, timeout=600) as r:
                    out = json.loads(r.read())
                dt = time.time() - t
                reply = out["choices"][0]["message"]["content"]
                usage = out.get("usage", {})
                results.append({
                    "model": tag, "prompt_id": p["id"], "level": p["level"], "mode": p["mode"],
                    "prompt": p["prompt"], "reply": reply,
                    "completion_tokens": usage.get("completion_tokens"),
                    "seconds": round(dt, 1),
                    "tokens_per_s": round((usage.get("completion_tokens") or 0) / dt, 2) if dt else None,
                })
                w(f"SMOKE {tag} {p['id']}: {usage.get('completion_tokens')} tok in {dt:.1f}s | {reply[:80]!r}")
        finally:
            srv.terminate()
            try:
                srv.wait(timeout=10)
            except Exception:
                srv.kill()
    pathlib.Path("/gguf/smoke_results.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in results) + "\n")
    gguf_vol.commit()
    w(f"=== smoke-only done, {len(results)} records ===")
    return f"smoke records: {len(results)}"


def _read_inputs():
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    sys_prompt = (root / "demo" / "system_prompt.txt").read_text(encoding="utf-8").rstrip("\n") + "\n\n\nLearner level: unknown"
    rows = [json.loads(l) for l in (root / "data" / "eval_prompts.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    prompts = [
        {"id": r["id"], "level": r.get("level"), "mode": r.get("mode"),
         "prompt": next(m["content"] for m in r["messages"] if m["role"] == "user")}
        for r in rows[:5]
    ]
    return sys_prompt, json.dumps(prompts, ensure_ascii=False)


@app.local_entrypoint()
def main():
    sys_prompt, prompts_json = _read_inputs()
    print(convert_and_smoke.remote(sys_prompt, prompts_json))


@app.local_entrypoint()
def smoke():
    sys_prompt, prompts_json = _read_inputs()
    print(smoke_only.remote(sys_prompt, prompts_json))

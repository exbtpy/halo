"""Usage: python3 alonso/train/upload_v6.py alonso-gemma4-e4b-lora-v6/final exbtpy/alonso-gemma4-e4b-lora-v6 /workspace/alonso-h100-v6/ckpts/gemma-v6
(volume path is relative to the alonso-ckpt volume; repo is created PRIVATE and the script aborts if it is not).
Upload a v6 (SFT v5 + DPO) LoRA adapter (adapter + tokenizer files only) to a PRIVATE HF repo. Token from the HF CLI cache; never printed."""
import sys, subprocess
from pathlib import Path
from huggingface_hub import HfApi
vol, repo, local = sys.argv[1], sys.argv[2], Path(sys.argv[3])
local.mkdir(parents=True, exist_ok=True)
subprocess.run(["/workspace/alonso/.venv-modal/bin/modal", "volume", "get", "--force", "alonso-ckpt", vol, str(local)], check=True)
src = next(p for p in local.rglob("adapter_config.json")).parent
api = HfApi()
print("HF user:", api.whoami().get("name"))
api.create_repo(repo_id=repo, repo_type="model", private=True, exist_ok=True)
assert api.repo_info(repo).private is True, "repo is not private; aborting"
c = api.upload_folder(repo_id=repo, folder_path=str(src), repo_type="model",
                      commit_message="Add Alonso v6 LoRA adapter (private; v5 SFT adapter + DPO via Halo 1.3.0 on dpo_v6.jsonl, folded into one rank-64 LoRA on the original base)",
                      allow_patterns=["adapter_config.json", "adapter_model.safetensors", "tokenizer*", "chat_template.jinja",
                                      "special_tokens_map.json", "trainer_state.json", "README.md", "*.json"],
                      ignore_patterns=["optimizer.pt", "scheduler.pt", "rng_state*", "training_args.bin"])
print("commit:", c.oid)
print("private after upload:", api.repo_info(repo).private)
print("files:", sorted(api.list_repo_files(repo)))

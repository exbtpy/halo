#!/usr/bin/env python3
"""Create/update the PRIVATE Space exbtpy/alonso-demo from this folder (needs a PRO plan or a GPU grant).

Uses the box's own HF login; the token is sent as the Space secret HF_TOKEN and never printed.
Usage: python3 deploy_space.py [--hardware zero-a10g|l4x1|t4-small|...]
"""
import argparse
from pathlib import Path

from huggingface_hub import HfApi, get_token

REPO = "exbtpy/alonso-demo"
parser = argparse.ArgumentParser()
parser.add_argument("--hardware", default="zero-a10g")
args = parser.parse_args()
token = get_token()
api = HfApi(token=token)
api.create_repo(REPO, repo_type="space", space_sdk="gradio", private=True, exist_ok=True)
api.add_space_secret(REPO, "HF_TOKEN", token)
api.upload_folder(repo_id=REPO, repo_type="space", folder_path=str(Path(__file__).parent), ignore_patterns=["deploy_space.py", "__pycache__"])
api.request_space_hardware(REPO, args.hardware)
if args.hardware not in ("zero-a10g", "cpu-basic"):
    api.set_space_sleep_time(REPO, 300)  # sleep after 5 minutes idle (paid GPUs only)
print("done:", f"https://huggingface.co/spaces/{REPO}")

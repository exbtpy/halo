#!/usr/bin/env python3
"""Create or update the PRIVATE ZeroGPU Space exbtpy/alonso-demo from this folder and alonso/demo/system_prompt.txt.

Sets no secret: the owner adds a read-only HF_TOKEN in the Space settings.
Usage: python3 deploy_space.py
"""
from pathlib import Path

from huggingface_hub import HfApi

REPO = "exbtpy/alonso-demo"
HERE = Path(__file__).resolve().parent
api = HfApi()
api.create_repo(REPO, repo_type="space", space_sdk="gradio", space_hardware="zero-a10g", private=True, exist_ok=True)
api.upload_folder(repo_id=REPO, repo_type="space", folder_path=str(HERE), ignore_patterns=["deploy_space.py", "__pycache__/*"])
api.upload_file(repo_id=REPO, repo_type="space", path_or_fileobj=str(HERE.parent / "system_prompt.txt"), path_in_repo="system_prompt.txt")
print("done:", f"https://huggingface.co/spaces/{REPO}")  # noqa: T201

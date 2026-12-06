"""Send authenticated chat completions to the deployed vLLM endpoints."""

import argparse

import modal


APP_NAME = "alonso-demo-vllm"
MODELS = {
    "gemma": ("exbtpy/alonso-gemma4-e4b-v7b-merged", "serve_gemma_v7b"),
    "qwen": ("exbtpy/alonso-qwen3-4b-v7b-merged", "serve_qwen_v7b"),
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", choices=("all", *MODELS), default="all")
    args = parser.parse_args()

    test = modal.Function.from_name(APP_NAME, "test_vllm_endpoint")
    selected = MODELS if args.model == "all" else {args.model: MODELS[args.model]}
    for model_id, function_name in selected.values():
        endpoint = modal.Function.from_name(APP_NAME, function_name).get_web_url()
        print(test.remote(model_id, endpoint))


if __name__ == "__main__":
    main()

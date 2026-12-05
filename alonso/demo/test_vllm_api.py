"""Send one authenticated chat completion to each deployed vLLM endpoint."""

import modal


APP_NAME = "alonso-demo-vllm"


def main() -> None:
    gemma = modal.Function.from_name(APP_NAME, "serve_gemma_v7b").get_web_url()
    qwen = modal.Function.from_name(APP_NAME, "serve_qwen_v7b").get_web_url()
    test = modal.Function.from_name(APP_NAME, "test_vllm_endpoints")
    for result in test.remote(gemma, qwen):
        print(result)


if __name__ == "__main__":
    main()
